from pathlib import Path

import pytest

from app.db.sqlite_store import SQLiteStore
from app.ingestion.service import ingest_file
from app.retrieval.fts import FTS5Retriever


def test_fts_retriever_returns_ranked_chunks_with_source_metadata(tmp_path: Path) -> None:
    stable = tmp_path / "stable.md"
    dynamic = tmp_path / "dynamic.txt"
    stable.write_text(
        "The unified memory engine stores stable project architecture and design notes. "
        * 8,
        encoding="utf-8",
    )
    dynamic.write_text(
        "The current weather report says rain is expected tomorrow. " * 8,
        encoding="utf-8",
    )
    store = SQLiteStore(tmp_path / "engine.db")
    ingest_file(stable, store, chunk_size=120, chunk_overlap=15)
    ingest_file(dynamic, store, chunk_size=120, chunk_overlap=15)

    results = FTS5Retriever(store).search("unified memory architecture", top_k=5)

    assert results
    assert all("unified" in result.text.lower() or "memory" in result.text.lower()
               or "architecture" in result.text.lower() for result in results)
    assert results[0].title == "stable"
    assert results[0].document_id
    assert results[0].chunk_id
    assert results[0].score <= results[-1].score


def test_fts_retriever_returns_empty_for_punctuation_only_query(tmp_path: Path) -> None:
    store = SQLiteStore(tmp_path / "engine.db")

    assert FTS5Retriever(store).search("?! -- ...") == []


def test_fts_retriever_validates_top_k(tmp_path: Path) -> None:
    store = SQLiteStore(tmp_path / "engine.db")

    with pytest.raises(ValueError, match="top_k"):
        FTS5Retriever(store).search("hello", top_k=0)
