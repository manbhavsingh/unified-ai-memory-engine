"""Tests for file-based ingestion through the VeriDiff engine."""

from __future__ import annotations

import hashlib
import sqlite3
from pathlib import Path
from typing import Any

import pytest

from app.db.sqlite_store import SQLiteStore
from app.ingestion.service import ingest_file as legacy_ingest_file
from app.models import PageSpan, ParsedDocument
from app.veridiff.engine import VeriDiffEngine
from app.veridiff.pages import page_range
from app.veridiff.store import VeriDiffStore

JAN = "2025-01-01T00:00:00Z"
FEB = "2025-02-01T00:00:00Z"
MAR = "2025-03-01T00:00:00Z"

# The vd_ schema exactly as it existed before page_start/page_end were added
# (copied verbatim from the previous VeriDiffStore._initialize).
LEGACY_VD_SCHEMA = """
CREATE TABLE IF NOT EXISTS vd_documents (
    doc_id TEXT PRIMARY KEY,
    canonical_uri TEXT NOT NULL UNIQUE,
    source_id TEXT NOT NULL,
    source_authority REAL NOT NULL DEFAULT 0.5,
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS vd_doc_versions (
    version_id TEXT PRIMARY KEY,
    doc_id TEXT NOT NULL,
    version_label TEXT,
    version_seq INTEGER NOT NULL,
    content_hash TEXT NOT NULL,
    raw_content TEXT NOT NULL,
    valid_from TEXT NOT NULL,
    valid_to TEXT,
    recorded_at TEXT NOT NULL,
    superseded_by TEXT,
    FOREIGN KEY(doc_id) REFERENCES vd_documents(doc_id),
    FOREIGN KEY(superseded_by) REFERENCES vd_doc_versions(version_id),
    UNIQUE(doc_id, version_seq)
);

CREATE INDEX IF NOT EXISTS vd_versions_validity
    ON vd_doc_versions(doc_id, valid_from, valid_to);

CREATE TABLE IF NOT EXISTS vd_version_intervals (
    interval_id TEXT PRIMARY KEY,
    version_id TEXT NOT NULL,
    valid_from TEXT NOT NULL,
    valid_to TEXT,
    recorded_from TEXT NOT NULL,
    recorded_to TEXT,
    FOREIGN KEY(version_id) REFERENCES vd_doc_versions(version_id)
);

CREATE INDEX IF NOT EXISTS vd_version_intervals_lookup
    ON vd_version_intervals(version_id, valid_from, valid_to,
                            recorded_from, recorded_to);

CREATE TABLE IF NOT EXISTS vd_chunks (
    chunk_id TEXT PRIMARY KEY,
    version_id TEXT NOT NULL,
    doc_id TEXT NOT NULL,
    section_path TEXT NOT NULL,
    chunk_index INTEGER NOT NULL,
    char_start INTEGER NOT NULL,
    char_end INTEGER NOT NULL,
    text TEXT NOT NULL,
    chunk_hash TEXT NOT NULL,
    FOREIGN KEY(version_id) REFERENCES vd_doc_versions(version_id),
    FOREIGN KEY(doc_id) REFERENCES vd_documents(doc_id),
    UNIQUE(version_id, chunk_index)
);

CREATE INDEX IF NOT EXISTS vd_chunks_doc_version
    ON vd_chunks(doc_id, version_id, chunk_index);

CREATE VIRTUAL TABLE IF NOT EXISTS vd_chunks_fts
    USING fts5(chunk_id UNINDEXED, doc_id UNINDEXED,
               version_id UNINDEXED, section_path, text);

CREATE TABLE IF NOT EXISTS vd_delta_units (
    delta_id TEXT PRIMARY KEY,
    doc_id TEXT NOT NULL,
    from_version_id TEXT NOT NULL,
    to_version_id TEXT NOT NULL,
    section_path TEXT NOT NULL,
    change_type TEXT NOT NULL CHECK(
        change_type IN ('ADDED', 'REMOVED', 'MODIFIED')
    ),
    old_chunk_id TEXT,
    new_chunk_id TEXT,
    old_text TEXT NOT NULL,
    new_text TEXT NOT NULL,
    diff_text TEXT NOT NULL,
    effective_at TEXT NOT NULL,
    FOREIGN KEY(doc_id) REFERENCES vd_documents(doc_id),
    FOREIGN KEY(from_version_id) REFERENCES vd_doc_versions(version_id),
    FOREIGN KEY(to_version_id) REFERENCES vd_doc_versions(version_id),
    FOREIGN KEY(old_chunk_id) REFERENCES vd_chunks(chunk_id),
    FOREIGN KEY(new_chunk_id) REFERENCES vd_chunks(chunk_id)
);

CREATE VIRTUAL TABLE IF NOT EXISTS vd_deltas_fts
    USING fts5(delta_id UNINDEXED, doc_id UNINDEXED,
               from_version_id UNINDEXED, to_version_id UNINDEXED,
               section_path, change_type UNINDEXED, diff_text);
"""


# --------------------------------------------------------------------------
# helpers
# --------------------------------------------------------------------------


def build_pdf(pages: list[list[str]]) -> bytes:
    """Build a minimal valid PDF whose pages hold the given lines of text.

    An empty list produces a page without any text, like a scanned image page.
    """

    def esc(text: str) -> str:
        return text.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")

    count = len(pages)
    kids = " ".join(f"{4 + 2 * i} 0 R" for i in range(count))
    objects: dict[int, str] = {
        1: "<< /Type /Catalog /Pages 2 0 R >>",
        2: f"<< /Type /Pages /Kids [{kids}] /Count {count} >>",
        3: "<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>",
    }
    for i, lines in enumerate(pages):
        ops = ["BT", "/F1 12 Tf", "16 TL", "72 720 Td"]
        for j, line in enumerate(lines):
            if j:
                ops.append("T*")
            ops.append(f"({esc(line)}) Tj")
        ops.append("ET")
        stream = "\n".join(ops)
        objects[4 + 2 * i] = (
            "<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] "
            f"/Resources << /Font << /F1 3 0 R >> >> /Contents {5 + 2 * i} 0 R >>"
        )
        objects[5 + 2 * i] = f"<< /Length {len(stream)} >>\nstream\n{stream}\nendstream"

    out = bytearray(b"%PDF-1.4\n")
    offsets: dict[int, int] = {}
    for number in sorted(objects):
        offsets[number] = len(out)
        out += f"{number} 0 obj\n{objects[number]}\nendobj\n".encode("latin-1")
    xref_at = len(out)
    out += f"xref\n0 {len(objects) + 1}\n0000000000 65535 f \n".encode("latin-1")
    for number in sorted(objects):
        out += f"{offsets[number]:010d} 00000 n \n".encode("latin-1")
    out += (
        f"trailer\n<< /Size {len(objects) + 1} /Root 1 0 R >>\n"
        f"startxref\n{xref_at}\n%%EOF\n"
    ).encode("latin-1")
    return bytes(out)


def query(db: Path, sql: str, params: tuple[Any, ...] = ()) -> list[sqlite3.Row]:
    connection = sqlite3.connect(db)
    connection.row_factory = sqlite3.Row
    try:
        return connection.execute(sql, params).fetchall()
    finally:
        connection.close()


def write_text(path: Path, content: str) -> Path:
    path.write_bytes(content.encode("utf-8"))
    return path


def chunks_of(engine: VeriDiffEngine, version_id: str) -> list[dict[str, Any]]:
    return engine.store.get_chunks(version_id)


@pytest.fixture
def db(tmp_path: Path) -> Path:
    return tmp_path / "memory.db"


@pytest.fixture
def engine(db: Path) -> VeriDiffEngine:
    return VeriDiffEngine(db)


# --------------------------------------------------------------------------
# Markdown
# --------------------------------------------------------------------------

GUIDE_V1 = (
    "# Guide\n\nIntro text.\n\n"
    "## Install\n\nInstall steps.\n\n"
    "### Linux\n\nUse apt.\n\n"
    "## Usage\n\nRun it.\n"
)


def test_markdown_file_keeps_heading_hierarchy_and_exact_offsets(
    tmp_path: Path, engine: VeriDiffEngine
) -> None:
    source = write_text(tmp_path / "guide.md", GUIDE_V1)
    result = engine.ingest_file(source, JAN, "v1", "local-documents")

    assert result["changed"] is True
    assert result["version_seq"] == 1
    assert result["file_type"] == "md"
    chunks = chunks_of(engine, result["version_id"])
    assert [c["section_path"] for c in chunks] == [
        "Guide",
        "Guide > Install",
        "Guide > Install > Linux",
        "Guide > Usage",
    ]
    version = engine.version_at(result["canonical_uri"], JAN)
    assert version["raw_content"] == GUIDE_V1.strip()
    for chunk in chunks:
        # offsets index the stored (normalized) document text
        assert version["raw_content"][chunk["char_start"] : chunk["char_end"]] == chunk["text"]
        assert chunk["page_start"] is None and chunk["page_end"] is None


def test_markdown_revision_is_a_new_immutable_version_with_deltas(
    tmp_path: Path, db: Path, engine: VeriDiffEngine
) -> None:
    source = write_text(tmp_path / "guide.md", GUIDE_V1)
    first = engine.ingest_file(source, JAN, "v1")
    v1_hash = hashlib.sha256(GUIDE_V1.strip().encode("utf-8")).hexdigest()

    revised = GUIDE_V1.replace("Use apt.", "Use apt-get.") + "\n## FAQ\n\nAsk away.\n"
    write_text(source, revised)
    second = engine.ingest_file(source, FEB, "v2")

    assert second["changed"] is True
    assert second["version_seq"] == 2
    assert second["doc_id"] == first["doc_id"]
    assert second["version_id"] != first["version_id"]
    assert second["delta_count"] >= 2

    versions = engine.store.list_versions(first["canonical_uri"])
    assert [v["version_seq"] for v in versions] == [1, 2]
    # v1 is untouched apart from its validity interval being closed
    assert versions[0]["raw_content"] == GUIDE_V1.strip()
    assert versions[0]["content_hash"] == v1_hash
    assert versions[0]["valid_to"] == "2025-02-01T00:00:00.000000+00:00"
    assert versions[0]["superseded_by"] == second["version_id"]
    assert versions[1]["valid_to"] is None

    deltas = query(
        db,
        "SELECT change_type, section_path FROM vd_delta_units WHERE to_version_id = ?",
        (second["version_id"],),
    )
    assert len(deltas) == second["delta_count"]
    pairs = {(row["change_type"], row["section_path"]) for row in deltas}
    assert ("MODIFIED", "Guide > Install > Linux") in pairs
    assert ("ADDED", "Guide > FAQ") in pairs
    found = engine.search_changes("apt-get", doc_id=first["doc_id"])
    assert found and found[0]["change_type"] == "MODIFIED"


# --------------------------------------------------------------------------
# TXT
# --------------------------------------------------------------------------


def test_txt_revisions_keep_both_versions_accessible(
    tmp_path: Path, engine: VeriDiffEngine
) -> None:
    source = write_text(tmp_path / "notes.txt", "Release notes\nShip date is March.\n")
    first = engine.ingest_file(source, JAN)
    write_text(source, "Release notes\nShip date is April.\n")
    second = engine.ingest_file(source, MAR)
    uri = first["canonical_uri"]

    assert second["version_seq"] == 2 and second["delta_count"] == 1
    assert "March" in engine.version_at(uri, FEB)["raw_content"]
    assert "April" in engine.version_at(uri, "2025-03-01T00:00:00Z")["raw_content"]
    assert engine.version_at(uri, "2024-12-31T00:00:00Z") is None

    old = engine.search_chunks("ship date", canonical_uri=uri, as_of=FEB)
    new = engine.search_chunks("ship date", canonical_uri=uri, as_of="2025-03-15T00:00:00Z")
    assert len(old) == 1 and "March" in old[0]["text"]
    assert len(new) == 1 and "April" in new[0]["text"]
    assert old[0]["section_path"] == "Document"
    assert old[0]["page_start"] is None and old[0]["page_end"] is None


def test_identical_current_content_is_an_idempotent_noop(
    tmp_path: Path, db: Path, engine: VeriDiffEngine
) -> None:
    source = write_text(tmp_path / "notes.txt", "Release notes\nShip date is March.\n")
    first = engine.ingest_file(source, JAN, "v1")
    counts = _row_counts(db)

    again = engine.ingest_file(source, MAR, "v1-again")
    assert again["changed"] is False
    assert again["version_id"] == first["version_id"]
    assert again["delta_count"] == 0

    # same logical content saved with Windows line endings normalizes to the same hash
    source.write_bytes(b"Release notes\r\nShip date is March.\r\n")
    crlf = engine.ingest_file(source, MAR)
    assert crlf["changed"] is False

    assert _row_counts(db) == counts
    versions = engine.store.list_versions(first["canonical_uri"])
    assert len(versions) == 1
    assert versions[0]["valid_from"] == "2025-01-01T00:00:00.000000+00:00"
    assert versions[0]["version_label"] == "v1"


def _row_counts(db: Path) -> dict[str, int]:
    return {
        table: query(db, f"SELECT COUNT(*) AS n FROM {table}")[0]["n"]
        for table in (
            "vd_documents", "vd_doc_versions", "vd_version_intervals",
            "vd_chunks", "vd_chunks_fts", "vd_delta_units", "vd_deltas_fts",
        )
    }


# --------------------------------------------------------------------------
# PDF
# --------------------------------------------------------------------------


def test_pdf_page_ranges_reach_stored_and_searchable_chunks(
    tmp_path: Path, engine: VeriDiffEngine
) -> None:
    pdf = tmp_path / "manual.pdf"
    pdf.write_bytes(
        build_pdf(
            [
                ["# Overview", "Alpha on page one."],
                ["Beta on page two.", "## Details", "Gamma on page two."],
                ["Delta on page three.", "# Appendix", "Epsilon on page three."],
            ]
        )
    )
    result = engine.ingest_file(pdf, JAN, "v1", "local-documents")

    assert result["file_type"] == "pdf"
    stored = {
        c["section_path"]: (c["page_start"], c["page_end"])
        for c in chunks_of(engine, result["version_id"])
    }
    assert stored == {
        "Overview": (1, 2),            # heading+Alpha on p1, Beta on p2
        "Overview > Details": (2, 3),  # heading+Gamma on p2, Delta on p3
        "Appendix": (3, 3),
    }

    hits = engine.search_chunks("Gamma", canonical_uri=result["canonical_uri"])
    assert len(hits) == 1
    assert (hits[0]["page_start"], hits[0]["page_end"]) == (2, 3)
    assert hits[0]["section_path"] == "Overview > Details"


def test_pdf_revision_gets_fresh_page_metadata_and_old_version_keeps_its_own(
    tmp_path: Path, engine: VeriDiffEngine
) -> None:
    pdf = tmp_path / "manual.pdf"
    pdf.write_bytes(build_pdf([["# Intro", "Version one."], ["More on page two."]]))
    first = engine.ingest_file(pdf, JAN)
    pdf.write_bytes(build_pdf([["# Intro", "Version two."], ["More on page two."]]))
    second = engine.ingest_file(pdf, FEB)

    assert second["version_seq"] == 2 and second["delta_count"] >= 1
    for result in (first, second):
        (chunk,) = chunks_of(engine, result["version_id"])
        assert (chunk["page_start"], chunk["page_end"]) == (1, 2)


def test_blank_pdf_pages_are_skipped_but_real_page_numbers_are_kept(
    tmp_path: Path, engine: VeriDiffEngine
) -> None:
    pdf = tmp_path / "gappy.pdf"
    pdf.write_bytes(build_pdf([["# Intro", "First."], [], ["# Outro", "Third."]]))
    result = engine.ingest_file(pdf, JAN)
    stored = {
        c["section_path"]: (c["page_start"], c["page_end"])
        for c in chunks_of(engine, result["version_id"])
    }
    assert stored == {"Intro": (1, 1), "Outro": (3, 3)}


def test_scanned_pdf_without_text_fails_clearly_and_stores_nothing(
    tmp_path: Path, db: Path, engine: VeriDiffEngine
) -> None:
    pdf = tmp_path / "scan.pdf"
    pdf.write_bytes(build_pdf([[], []]))
    with pytest.raises(ValueError, match="No extractable text"):
        engine.ingest_file(pdf, JAN)
    assert _row_counts(db)["vd_documents"] == 0


def test_pdf_page_offsets_survive_newline_normalization(
    tmp_path: Path, engine: VeriDiffEngine, monkeypatch: pytest.MonkeyPatch
) -> None:
    """CR/CRLF inside extracted page text must not shift later page spans."""
    from app.ingestion.parser import parse_document

    raw_pages = ["# One\r\nalpha\r\n", "beta\rgamma  ", "## Two\r\ndelta\r\n\r\n"]

    class FakePage:
        def __init__(self, text: str) -> None:
            self._text = text

        def extract_text(self) -> str:
            return self._text

    class FakeReader:
        def __init__(self, _path: str) -> None:
            self.pages = [FakePage(text) for text in raw_pages]

    monkeypatch.setattr("pypdf.PdfReader", FakeReader)
    pdf = tmp_path / "crlf.pdf"
    pdf.write_bytes(b"%PDF-placeholder")

    parsed = parse_document(pdf)
    expected_pages = ["# One\nalpha", "beta\ngamma", "## Two\ndelta"]
    assert parsed.text == "\n\n".join(expected_pages)
    assert [parsed.text[s.start_offset : s.end_offset] for s in parsed.page_spans] == expected_pages
    assert [s.page_number for s in parsed.page_spans] == [1, 2, 3]

    result = engine.ingest_file(pdf, JAN)
    stored = {
        c["section_path"]: (c["page_start"], c["page_end"])
        for c in chunks_of(engine, result["version_id"])
    }
    assert stored == {"One": (1, 2), "One > Two": (3, 3)}


def test_ingest_file_forwards_parsed_page_spans_to_chunks(
    tmp_path: Path, engine: VeriDiffEngine, monkeypatch: pytest.MonkeyPatch
) -> None:
    text = "# A\n\nalpha\n\n# B\n\nbeta\n\n## C\n\ngamma"
    spans = (
        PageSpan(1, 0, text.index("# B") - 2),                    # "# A\n\nalpha"
        PageSpan(2, text.index("# B"), text.index("## C") - 2),   # "# B\n\nbeta"
        PageSpan(3, text.index("## C"), len(text)),               # "## C\n\ngamma"
    )
    parsed = ParsedDocument(
        "fixture", str(tmp_path / "fixture.pdf"), "pdf", text,
        hashlib.sha256(text.encode()).hexdigest(), spans,
    )
    monkeypatch.setattr("app.veridiff.engine.parse_document", lambda _path: parsed)

    result = engine.ingest_file("ignored.pdf", JAN)
    stored = {
        c["section_path"]: (c["page_start"], c["page_end"])
        for c in chunks_of(engine, result["version_id"])
    }
    # B's verbatim range ends where page 3 starts: touching is not overlapping.
    assert stored == {"A": (1, 1), "B": (2, 2), "B > C": (3, 3)}


def test_section_straddling_a_page_break_and_uncovered_text(
    engine: VeriDiffEngine,
) -> None:
    text = "# A\n\nalpha\n\n# B\n\nbeta gamma\n\n# C\n\nomega"
    split = text.index("beta") + 5  # page break falls inside section B's body
    spans = (
        PageSpan(4, 0, text.index("# B") - 2),
        PageSpan(5, text.index("# B"), split),
        PageSpan(6, split, text.index("# C") - 2),
    )
    engine.store.ingest_markdown("urn:t:straddle", text, valid_from=JAN, page_spans=spans)
    version = engine.version_at("urn:t:straddle", JAN)
    stored = {
        c["section_path"]: (c["page_start"], c["page_end"])
        for c in engine.store.get_chunks(version["version_id"])
    }
    # C lies entirely outside every span, so it carries no page reference.
    assert stored == {"A": (4, 4), "B": (5, 6), "C": (None, None)}


def test_page_range_uses_half_open_overlap() -> None:
    spans = (PageSpan(1, 0, 10), PageSpan(2, 12, 20), PageSpan(7, 22, 30))
    assert page_range(spans, 0, 10) == (1, 1)
    assert page_range(spans, 9, 13) == (1, 2)
    assert page_range(spans, 10, 12) == (None, None)  # only the inter-page gap
    assert page_range(spans, 20, 22) == (None, None)
    assert page_range(spans, 5, 25) == (1, 7)
    assert page_range(spans, 29, 100) == (7, 7)
    assert page_range((), 0, 10) == (None, None)
    assert page_range(spans, 4, 4) == (None, None)


@pytest.mark.parametrize(
    "spans, message",
    [
        ((PageSpan(1, 0, 99),), "inside the document text"),
        ((PageSpan(1, 5, 5),), "non-empty ranges"),
        ((PageSpan(1, 0, 6), PageSpan(2, 4, 9)), "must not overlap"),
        ((PageSpan(2, 0, 4), PageSpan(1, 5, 9)), "increasing page numbers"),
        ((PageSpan(0, 0, 4),), "increasing page numbers"),
    ],
)
def test_inconsistent_page_spans_are_rejected_before_anything_is_written(
    db: Path, spans: tuple[PageSpan, ...], message: str
) -> None:
    store = VeriDiffStore(db)
    with pytest.raises(ValueError, match=message):
        store.ingest_markdown("urn:t:bad", "# A\n\nalpha\n", valid_from=JAN, page_spans=spans)
    assert query(db, "SELECT COUNT(*) AS n FROM vd_documents")[0]["n"] == 0


# --------------------------------------------------------------------------
# Database
# --------------------------------------------------------------------------


def _seed_legacy_database(db: Path) -> str:
    """Create a database as the previous release would have, with one version."""
    uri = "https://example.test/legacy.md"
    content = "# Guide\n\nLegacy text about zebras.\n"
    chunk_text = content.rstrip("\n")
    ts = "2025-01-01T00:00:00.000000+00:00"
    connection = sqlite3.connect(db)
    try:
        connection.executescript(LEGACY_VD_SCHEMA)
        connection.execute(
            "INSERT INTO vd_documents VALUES ('legacydoc', ?, 'old-source', 0.5, ?)", (uri, ts)
        )
        connection.execute(
            "INSERT INTO vd_doc_versions VALUES "
            "('legacyver', 'legacydoc', 'v1', 1, ?, ?, ?, NULL, ?, NULL)",
            (hashlib.sha256(content.encode()).hexdigest(), content, ts, ts),
        )
        connection.execute(
            "INSERT INTO vd_version_intervals VALUES ('legacyint', 'legacyver', ?, NULL, ?, NULL)",
            (ts, ts),
        )
        connection.execute(
            "INSERT INTO vd_chunks VALUES "
            "('legacychunk', 'legacyver', 'legacydoc', 'Guide', 0, 0, ?, ?, ?)",
            (len(chunk_text), chunk_text, hashlib.sha256(chunk_text.encode()).hexdigest()),
        )
        connection.execute(
            "INSERT INTO vd_chunks_fts VALUES ('legacychunk', 'legacydoc', 'legacyver', 'Guide', ?)",
            (chunk_text,),
        )
        connection.commit()
    finally:
        connection.close()
    return uri


def _columns(db: Path, table: str) -> list[str]:
    return [row["name"] for row in query(db, f"PRAGMA table_info({table})")]


def test_existing_database_is_migrated_in_place_without_losing_data(
    tmp_path: Path, db: Path
) -> None:
    uri = _seed_legacy_database(db)
    assert "page_start" not in _columns(db, "vd_chunks")

    engine = VeriDiffEngine(db)  # opening the engine performs the migration

    columns = _columns(db, "vd_chunks")
    assert columns.count("page_start") == 1 and columns.count("page_end") == 1
    legacy_chunks = engine.store.get_chunks("legacyver")
    assert len(legacy_chunks) == 1
    assert legacy_chunks[0]["text"] == "# Guide\n\nLegacy text about zebras."
    assert legacy_chunks[0]["page_start"] is None and legacy_chunks[0]["page_end"] is None
    # FTS5 index over pre-existing rows still works and now exposes page fields
    hits = engine.search_chunks("zebras", canonical_uri=uri)
    assert len(hits) == 1 and hits[0]["chunk_id"] == "legacychunk"
    assert "page_start" in hits[0] and hits[0]["page_start"] is None

    # the lineage seeded by the old release can be extended through ingest_file
    source = write_text(tmp_path / "legacy.md", "# Guide\n\nUpdated text about lions.\n")
    result = engine.ingest_file(source, FEB, canonical_uri=uri)
    assert result["changed"] is True and result["version_seq"] == 2
    assert result["doc_id"] == "legacydoc" and result["delta_count"] >= 1
    assert engine.version_at(uri, "2025-01-15T00:00:00Z")["version_id"] == "legacyver"
    assert engine.version_at(uri, "2025-02-15T00:00:00Z")["version_id"] == result["version_id"]
    assert engine.store.list_versions(uri)[0]["valid_to"] == "2025-02-01T00:00:00.000000+00:00"


def test_migration_is_idempotent_and_new_databases_start_current(
    tmp_path: Path, db: Path
) -> None:
    fresh = tmp_path / "fresh.db"
    VeriDiffStore(fresh)
    assert _columns(fresh, "vd_chunks")[-2:] == ["page_start", "page_end"]

    _seed_legacy_database(db)
    for _ in range(3):
        VeriDiffStore(db)
    columns = _columns(db, "vd_chunks")
    assert columns == _columns(fresh, "vd_chunks")
    assert len(columns) == len(set(columns))


@pytest.mark.parametrize("legacy_first", [True, False])
def test_uame_and_veridiff_tables_coexist_in_one_database(
    tmp_path: Path, db: Path, legacy_first: bool
) -> None:
    source = write_text(tmp_path / "handbook.md", "# Handbook\n\nThe handbook explains rules.\n")
    if legacy_first:
        legacy = SQLiteStore(db)
        engine = VeriDiffEngine(db)
    else:
        engine = VeriDiffEngine(db)
        legacy = SQLiteStore(db)

    legacy_result = legacy_ingest_file(source, legacy, chunk_size=200, chunk_overlap=20)
    first = engine.ingest_file(source, JAN)
    write_text(source, "# Handbook\n\nThe handbook explains new rules.\n")
    second = engine.ingest_file(source, FEB)

    names = {row["name"] for row in query(db, "SELECT name FROM sqlite_master WHERE type='table'")}
    assert {"documents", "chunks", "chunks_fts"} <= names
    assert {"vd_documents", "vd_chunks", "vd_chunks_fts", "vd_delta_units"} <= names

    # the veridiff path kept both revisions...
    assert len(engine.store.list_versions(first["canonical_uri"])) == 2
    assert second["version_seq"] == 2
    # ...while the legacy path was not touched by it
    assert legacy.get_document(legacy_result.document.document_id).version == 1
    assert len(legacy.list_chunks(legacy_result.document.document_id)) == legacy_result.chunks_written
    assert legacy.search_fts('"rules"', 5)[0]["text"].startswith("# Handbook")
    assert "page_start" in _columns(db, "chunks")  # legacy table keeps its own columns


def test_existing_ingest_interfaces_are_unchanged(db: Path) -> None:
    engine = VeriDiffEngine(db)
    uri = "https://example.test/docs/guide.md"
    first = engine.ingest(uri, "# Guide\n\nOne.", JAN, "v1", "src", 0.7)
    second = engine.store.ingest_markdown(
        uri, "# Guide\n\nTwo.", valid_from=FEB, version_label="v2",
        source_id="src", source_authority=0.7,
    )
    assert set(first) == {"doc_id", "version_id", "version_seq", "version_label", "changed", "delta_count"}
    assert second["version_seq"] == 2 and second["delta_count"] == 1
    for result in (first, second):
        (chunk,) = chunks_of(engine, result["version_id"])
        assert chunk["page_start"] is None and chunk["page_end"] is None


# --------------------------------------------------------------------------
# Validation
# --------------------------------------------------------------------------


@pytest.mark.parametrize("name", ["picture.png", "report.docx", "noextension", "data.json"])
def test_unsupported_extensions_are_rejected_and_nothing_is_stored(
    tmp_path: Path, db: Path, engine: VeriDiffEngine, name: str
) -> None:
    source = tmp_path / name
    source.write_bytes(b"content")
    with pytest.raises(ValueError, match="Unsupported file type"):
        engine.ingest_file(source, JAN)
    assert _row_counts(db)["vd_documents"] == 0


def test_missing_file_and_empty_documents_keep_parser_errors(
    tmp_path: Path, db: Path, engine: VeriDiffEngine
) -> None:
    with pytest.raises(FileNotFoundError):
        engine.ingest_file(tmp_path / "absent.md", JAN)
    blank = write_text(tmp_path / "blank.txt", " \n\t\n ")
    with pytest.raises(ValueError, match="No extractable text"):
        engine.ingest_file(blank, JAN)
    assert _row_counts(db)["vd_documents"] == 0


@pytest.mark.parametrize(
    "bad, message",
    [
        ("2025-01-01T00:00:00", "explicit timezone"),
        ("2025-01-01", "explicit timezone"),
        ("not-a-timestamp", "ISO-8601"),
        ("", "ISO-8601"),
    ],
)
def test_invalid_or_timezone_naive_valid_from_is_rejected(
    tmp_path: Path, db: Path, engine: VeriDiffEngine, bad: str, message: str
) -> None:
    source = write_text(tmp_path / "a.md", "# A\n\ntext\n")
    with pytest.raises(ValueError, match=message):
        engine.ingest_file(source, bad)
    assert _row_counts(db)["vd_documents"] == 0


def test_timestamp_is_validated_before_the_file_is_parsed(
    tmp_path: Path, engine: VeriDiffEngine
) -> None:
    with pytest.raises(ValueError, match="explicit timezone"):
        engine.ingest_file(tmp_path / "absent.pdf", "2025-01-01T00:00:00")


def test_backdated_file_revision_is_rejected_and_leaves_state_unchanged(
    tmp_path: Path, db: Path, engine: VeriDiffEngine
) -> None:
    source = write_text(tmp_path / "a.md", "# A\n\none\n")
    engine.ingest_file(source, FEB)
    counts = _row_counts(db)
    write_text(source, "# A\n\ntwo\n")
    with pytest.raises(ValueError, match="later than the current version"):
        engine.ingest_file(source, JAN)
    assert _row_counts(db) == counts


# --------------------------------------------------------------------------
# Canonical URI
# --------------------------------------------------------------------------


def test_derived_uri_is_the_resolved_absolute_file_uri(
    tmp_path: Path, engine: VeriDiffEngine, monkeypatch: pytest.MonkeyPatch
) -> None:
    folder = tmp_path / "my docs"
    folder.mkdir()
    source = write_text(folder / "guide v1.md", "# G\n\ntext\n")
    expected = source.resolve().as_uri()
    assert expected.startswith("file:///") and "my%20docs/guide%20v1.md" in expected

    by_absolute = engine.ingest_file(source, JAN)
    monkeypatch.chdir(folder)
    by_relative = engine.ingest_file("guide v1.md", JAN)
    by_dotted = engine.ingest_file(Path("..") / "my docs" / "guide v1.md", JAN)

    assert by_absolute["canonical_uri"] == expected
    assert by_relative["canonical_uri"] == by_dotted["canonical_uri"] == expected
    assert by_relative["changed"] is False and by_relative["doc_id"] == by_absolute["doc_id"]


def test_explicit_canonical_uri_keeps_one_lineage_across_file_moves(
    tmp_path: Path, engine: VeriDiffEngine
) -> None:
    uri = "https://example.test/docs/guide"
    old_place = write_text(tmp_path / "old.md", "# Guide\n\nVersion one.\n")
    new_place = write_text(tmp_path / "moved.md", "# Guide\n\nVersion two.\n")

    first = engine.ingest_file(old_place, JAN, canonical_uri=uri)
    second = engine.ingest_file(new_place, FEB, canonical_uri=f"  {uri}  ")

    assert first["canonical_uri"] == second["canonical_uri"] == uri
    assert second["doc_id"] == first["doc_id"] and second["version_seq"] == 2
    assert len(engine.store.list_versions(uri)) == 2


def test_moving_a_file_without_explicit_uri_starts_a_new_lineage(
    tmp_path: Path, engine: VeriDiffEngine
) -> None:
    first = engine.ingest_file(write_text(tmp_path / "a.md", "# G\n\nsame\n"), JAN)
    second = engine.ingest_file(write_text(tmp_path / "b.md", "# G\n\nsame\n"), JAN)
    assert first["doc_id"] != second["doc_id"]
    assert first["canonical_uri"] != second["canonical_uri"]


def test_blank_explicit_canonical_uri_is_rejected_not_replaced_by_the_derived_one(
    tmp_path: Path, db: Path, engine: VeriDiffEngine
) -> None:
    source = write_text(tmp_path / "a.md", "# A\n\ntext\n")
    with pytest.raises(ValueError, match="canonical_uri must not be empty"):
        engine.ingest_file(source, JAN, canonical_uri="   ")
    assert _row_counts(db)["vd_documents"] == 0
