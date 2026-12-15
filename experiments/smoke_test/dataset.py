"""Manifest and gold-question loading/validation for the zero-GPU smoke test."""

from __future__ import annotations

import hashlib
import json
from collections import Counter
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


QUESTION_CATEGORIES = ("current", "historical", "implicit_change")
EXPECTED_CATEGORY_COUNTS = {"current": 10, "historical": 10, "implicit_change": 10}


@dataclass(frozen=True)
class DatasetBundle:
    manifest_path: Path
    questions_path: Path
    repo_root: Path
    manifest: dict[str, Any]
    questions: tuple[dict[str, Any], ...]


def _timestamp(value: str, field: str) -> datetime:
    if not isinstance(value, str):
        raise ValueError(f"{field} must be an ISO-8601 string")
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError as exc:
        raise ValueError(f"{field} must be an ISO-8601 timestamp") from exc
    if parsed.tzinfo is None or parsed.utcoffset() is None:
        raise ValueError(f"{field} must include an explicit timezone")
    return parsed.astimezone(timezone.utc)


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def _normalise_quote(value: str) -> str:
    return " ".join(value.casefold().split())


def load_bundle(
    manifest_path: str | Path,
    questions_path: str | Path,
    *,
    repo_root: str | Path | None = None,
) -> DatasetBundle:
    manifest_file = Path(manifest_path).expanduser().resolve()
    questions_file = Path(questions_path).expanduser().resolve()
    root = Path(repo_root).expanduser().resolve() if repo_root else Path.cwd().resolve()
    manifest = json.loads(manifest_file.read_text(encoding="utf-8"))
    questions: list[dict[str, Any]] = []
    if questions_file.exists():
        with questions_file.open(encoding="utf-8") as stream:
            for line_number, line in enumerate(stream, start=1):
                if not line.strip():
                    continue
                try:
                    questions.append(json.loads(line))
                except json.JSONDecodeError as exc:
                    raise ValueError(
                        f"Invalid JSONL at {questions_file}:{line_number}: {exc.msg}"
                    ) from exc
    return DatasetBundle(
        manifest_path=manifest_file,
        questions_path=questions_file,
        repo_root=root,
        manifest=manifest,
        questions=tuple(questions),
    )


def validate_bundle(
    bundle: DatasetBundle,
    *,
    expected_documents: int | None = 10,
    expected_questions: int | None = 30,
    require_verified: bool = False,
    verify_hashes: bool = True,
    verify_quotes: bool = True,
) -> list[str]:
    """Return validation errors; an empty list means structurally valid data.

    The default official shape is ten logical documents and thirty questions.
    Tests and synthetic fixtures may pass smaller expected counts explicitly.
    """
    errors: list[str] = []
    manifest = bundle.manifest
    if manifest.get("schema_version") != 1:
        errors.append("manifest.schema_version must equal 1")
    if not manifest.get("dataset_id"):
        errors.append("manifest.dataset_id is required")
    docs = manifest.get("documents")
    if not isinstance(docs, list):
        errors.append("manifest.documents must be an array")
        docs = []
    if expected_documents is not None and len(docs) != expected_documents:
        errors.append(
            f"expected exactly {expected_documents} logical documents; found {len(docs)}"
        )

    document_by_id: dict[str, dict[str, Any]] = {}
    version_text: dict[tuple[str, str], str] = {}
    snapshot_paths: set[str] = set()
    for doc_index, doc in enumerate(docs):
        prefix = f"documents[{doc_index}]"
        doc_id = doc.get("doc_id")
        if not isinstance(doc_id, str) or not doc_id.strip():
            errors.append(f"{prefix}.doc_id is required")
            continue
        if doc_id in document_by_id:
            errors.append(f"duplicate doc_id: {doc_id}")
        document_by_id[doc_id] = doc
        for field in ("canonical_uri", "source_id", "project", "title", "license", "attribution"):
            if not isinstance(doc.get(field), str) or not doc[field].strip():
                errors.append(f"{prefix}.{field} is required")
        versions = doc.get("versions")
        if not isinstance(versions, list) or not 3 <= len(versions) <= 4:
            errors.append(f"{prefix}.versions must contain 3 or 4 revisions")
            continue
        labels: set[str] = set()
        timestamps: list[datetime] = []
        for version_index, version in enumerate(versions):
            vp = f"{prefix}.versions[{version_index}]"
            label = version.get("version_label")
            if not isinstance(label, str) or not label.strip():
                errors.append(f"{vp}.version_label is required")
                continue
            if label in labels:
                errors.append(f"{prefix} has duplicate version_label {label}")
            labels.add(label)
            try:
                timestamps.append(_timestamp(version.get("valid_from"), f"{vp}.valid_from"))
            except ValueError as exc:
                errors.append(str(exc))
            for field in ("source_url", "retrieved_at", "snapshot_path", "sha256"):
                if not isinstance(version.get(field), str) or not version[field].strip():
                    errors.append(f"{vp}.{field} is required")
            source_url = version.get("source_url", "")
            if source_url and not source_url.startswith(("https://", "http://")):
                errors.append(f"{vp}.source_url must be an http(s) URL")
            try:
                _timestamp(version.get("retrieved_at"), f"{vp}.retrieved_at")
            except ValueError as exc:
                errors.append(str(exc))
            relative_path = version.get("snapshot_path")
            if not isinstance(relative_path, str) or not relative_path:
                continue
            if relative_path in snapshot_paths:
                errors.append(f"snapshot_path is reused: {relative_path}")
            snapshot_paths.add(relative_path)
            path = (bundle.repo_root / relative_path).resolve()
            if not path.is_relative_to(bundle.repo_root):
                errors.append(f"{vp}.snapshot_path escapes the repository root")
                continue
            if not path.is_file():
                errors.append(f"snapshot does not exist: {relative_path}")
                continue
            try:
                text = path.read_text(encoding="utf-8-sig")
            except UnicodeDecodeError:
                errors.append(f"snapshot is not UTF-8 text: {relative_path}")
                continue
            version_text[(doc_id, label)] = text
            expected_hash = version.get("sha256", "").lower()
            if verify_hashes and expected_hash and sha256_file(path) != expected_hash:
                errors.append(f"SHA-256 mismatch for {relative_path}")
        if len(timestamps) == len(versions):
            if any(later <= earlier for earlier, later in zip(timestamps, timestamps[1:])):
                errors.append(f"{prefix}.versions must be in strictly increasing valid_from order")

    question_ids: set[str] = set()
    counts: Counter[str] = Counter()
    for index, question in enumerate(bundle.questions):
        prefix = f"questions[{index}]"
        qid = question.get("query_id")
        if not isinstance(qid, str) or not qid.strip():
            errors.append(f"{prefix}.query_id is required")
        elif qid in question_ids:
            errors.append(f"duplicate query_id: {qid}")
        else:
            question_ids.add(qid)
        category = question.get("category")
        if category not in QUESTION_CATEGORIES:
            errors.append(f"{prefix}.category must be one of {QUESTION_CATEGORIES}")
        else:
            counts[category] += 1
        for field in ("question", "expected_answer", "document_id", "target_valid_time", "status"):
            if not isinstance(question.get(field), str) or not question[field].strip():
                errors.append(f"{prefix}.{field} is required")
        if question.get("document_id") not in document_by_id:
            errors.append(f"{prefix} references unknown document_id {question.get('document_id')}")
        try:
            _timestamp(question.get("target_valid_time"), f"{prefix}.target_valid_time")
            if question.get("recorded_as_of") is not None:
                _timestamp(question["recorded_as_of"], f"{prefix}.recorded_as_of")
        except ValueError as exc:
            errors.append(str(exc))
        gold = question.get("gold_evidence")
        if not isinstance(gold, list) or not gold:
            errors.append(f"{prefix}.gold_evidence must be a non-empty array")
            continue
        for gold_index, evidence in enumerate(gold):
            gp = f"{prefix}.gold_evidence[{gold_index}]"
            evidence_type = evidence.get("evidence_type")
            if evidence_type not in {"chunk", "delta"}:
                errors.append(f"{gp}.evidence_type must be 'chunk' or 'delta'")
                continue
            evidence_doc = evidence.get("document_id", question.get("document_id"))
            if evidence_doc not in document_by_id:
                errors.append(f"{gp} references unknown document_id {evidence_doc}")
                continue
            if evidence_type == "chunk":
                label = evidence.get("version_label")
                quote = evidence.get("quote")
                if not isinstance(label, str) or not isinstance(quote, str) or not quote.strip():
                    errors.append(f"{gp} requires version_label and exact quote")
                    continue
                source = version_text.get((evidence_doc, label))
                if source is None:
                    errors.append(f"{gp} references unknown version {evidence_doc}/{label}")
                elif verify_quotes and _normalise_quote(quote) not in _normalise_quote(source):
                    errors.append(f"{gp} quote does not occur in its cited snapshot")
            else:
                from_label, to_label = evidence.get("from_version_label"), evidence.get("to_version_label")
                old_quote, new_quote = evidence.get("old_quote"), evidence.get("new_quote")
                if not all(isinstance(x, str) and x.strip() for x in
                           (from_label, to_label, old_quote, new_quote)):
                    errors.append(f"{gp} requires from/to labels and old_quote/new_quote")
                    continue
                old_source = version_text.get((evidence_doc, from_label))
                new_source = version_text.get((evidence_doc, to_label))
                if old_source is None or new_source is None:
                    errors.append(f"{gp} references an unknown version pair")
                elif verify_quotes and (
                    _normalise_quote(old_quote) not in _normalise_quote(old_source)
                    or _normalise_quote(new_quote) not in _normalise_quote(new_source)
                ):
                    errors.append(f"{gp} old/new quote does not occur in its cited snapshots")
        if require_verified and question.get("status") != "manually_verified":
            errors.append(f"{prefix} is not manually_verified")

    if expected_questions is not None and len(bundle.questions) != expected_questions:
        errors.append(
            f"expected exactly {expected_questions} questions; found {len(bundle.questions)}"
        )
    if expected_questions == 30:
        for category, expected in (("current", 10), ("historical", 10), ("implicit_change", 10)):
            if counts[category] != expected:
                errors.append(f"expected {expected} '{category}' questions; found {counts[category]}")
    if require_verified:
        for index, question in enumerate(bundle.questions):
            if question.get("status") != "manually_verified":
                errors.append(f"questions[{index}] is not manually_verified")
    return errors


def manifest_fingerprint(bundle: DatasetBundle) -> str:
    digest = hashlib.sha256()
    digest.update(bundle.manifest_path.read_bytes())
    digest.update(bundle.questions_path.read_bytes() if bundle.questions_path.exists() else b"")
    for doc in bundle.manifest.get("documents", []):
        for version in doc.get("versions", []):
            path = bundle.repo_root / version.get("snapshot_path", "")
            if path.is_file():
                digest.update(sha256_file(path).encode("ascii"))
    return digest.hexdigest()


def question_is_verified(question: dict[str, Any]) -> bool:
    return question.get("status") == "manually_verified"
