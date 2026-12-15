"""High-level local-first VeriDiff ingestion facade."""

from pathlib import Path
from typing import Any

from app.veridiff.store import VeriDiffStore


class VeriDiffEngine:
    """Expose a small API for ingesting and querying versioned Markdown docs."""

    def __init__(self, database_path: str | Path = "data/memory_engine.db") -> None:
        self.store = VeriDiffStore(database_path)

    def ingest(
        self,
        doc_uri: str,
        content: str,
        valid_from: str,
        version_label: str | None = None,
        source_id: str = "default",
        source_authority: float = 0.5,
    ) -> dict[str, Any]:
        """Ingest a Markdown revision while preserving previous versions."""
        return self.store.ingest_markdown(
            doc_uri,
            content,
            valid_from=valid_from,
            version_label=version_label,
            source_id=source_id,
            source_authority=source_authority,
        )

    def version_at(
        self, doc_uri: str, as_of: str, recorded_as_of: str | None = None
    ) -> dict[str, Any] | None:
        return self.store.get_version_as_of(doc_uri, as_of, recorded_as_of)

    def search_chunks(
        self,
        query: str,
        *,
        canonical_uri: str | None = None,
        as_of: str | None = None,
        recorded_as_of: str | None = None,
        limit: int = 5,
    ) -> list[dict[str, Any]]:
        return self.store.search_chunks(
            query,
            canonical_uri=canonical_uri,
            as_of=as_of,
            recorded_as_of=recorded_as_of,
            limit=limit,
        )

    def search_changes(
        self, query: str, *, doc_id: str | None = None, limit: int = 5
    ) -> list[dict[str, Any]]:
        return self.store.search_deltas(query, doc_id=doc_id, limit=limit)
