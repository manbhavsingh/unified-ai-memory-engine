"""Keyword retrieval using SQLite FTS5 and its BM25 ranking."""

from __future__ import annotations

import re

from app.db.sqlite_store import SQLiteStore
from app.models import RetrievedChunk


class FTS5Retriever:
    """A small, deterministic lexical retriever.

    Query text is tokenized and quoted before being sent to FTS5 so ordinary
    punctuation cannot accidentally become FTS query syntax. Terms are ORed:
    a chunk matching any query term can be returned and ranked by BM25.
    """

    def __init__(self, store: SQLiteStore) -> None:
        self.store = store

    def search(self, query: str, *, top_k: int = 5) -> list[RetrievedChunk]:
        if top_k <= 0:
            raise ValueError("top_k must be greater than zero")

        terms = re.findall(r"[^\W_]+", query, flags=re.UNICODE)
        if not terms:
            return []

        match_query = " OR ".join(f'"{term.replace(chr(34), chr(34) * 2)}"' for term in terms)
        rows = self.store.search_fts(match_query, top_k)
        return [
            RetrievedChunk(
                chunk_id=str(row["chunk_id"]),
                document_id=str(row["document_id"]),
                document_version=int(row["document_version"]),
                chunk_index=int(row["chunk_index"]),
                text=str(row["text"]),
                title=str(row["title"]),
                source_path=str(row["source_path"]),
                score=float(row["score"]),
                start_offset=int(row["start_offset"]),
                end_offset=int(row["end_offset"]),
                page_start=int(row["page_start"]) if row["page_start"] is not None else None,
                page_end=int(row["page_end"]) if row["page_end"] is not None else None,
            )
            for row in rows
        ]
