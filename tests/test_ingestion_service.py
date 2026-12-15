from pathlib import Path

from app.db.sqlite_store import SQLiteStore
from app.ingestion.service import ingest_file


def test_ingest_file_persists_document_and_chunks(tmp_path: Path) -> None:
    source = tmp_path / "handbook.md"
    source.write_text("# Intro\n\nThis is a small handbook. " * 12, encoding="utf-8")
    store = SQLiteStore(tmp_path / "engine.db")

    result = ingest_file(source, store, chunk_size=80, chunk_overlap=10)

    assert result.changed is True
    assert result.document.version == 1
    assert result.document.file_type == "md"
    saved_chunks = store.list_chunks(result.document.document_id)
    assert len(saved_chunks) == result.chunks_written
    assert saved_chunks


def test_reingesting_unchanged_file_is_idempotent(tmp_path: Path) -> None:
    source = tmp_path / "notes.txt"
    source.write_text("unchanged content " * 20, encoding="utf-8")
    store = SQLiteStore(tmp_path / "engine.db")

    first = ingest_file(source, store, chunk_size=50, chunk_overlap=5)
    second = ingest_file(source, store, chunk_size=50, chunk_overlap=5)

    assert first.changed is True
    assert second.changed is False
    assert second.document.version == 1
    assert len(store.list_chunks(first.document.document_id)) == first.chunks_written


def test_changed_content_increments_version_and_replaces_chunks(tmp_path: Path) -> None:
    source = tmp_path / "notes.txt"
    source.write_text("old content " * 20, encoding="utf-8")
    store = SQLiteStore(tmp_path / "engine.db")

    first = ingest_file(source, store, chunk_size=50, chunk_overlap=5)
    source.write_text("new content " * 20, encoding="utf-8")
    second = ingest_file(source, store, chunk_size=50, chunk_overlap=5)

    assert second.changed is True
    assert second.document.document_id == first.document.document_id
    assert second.document.version == 2
    chunks = store.list_chunks(second.document.document_id)
    assert chunks
    assert all(chunk["document_version"] == 2 for chunk in chunks)


def test_chunk_config_change_rebuilds_without_version_bump(tmp_path: Path) -> None:
    source = tmp_path / "notes.txt"
    source.write_text("some repeated content " * 20, encoding="utf-8")
    store = SQLiteStore(tmp_path / "engine.db")

    first = ingest_file(source, store, chunk_size=80, chunk_overlap=10)
    second = ingest_file(source, store, chunk_size=40, chunk_overlap=5)

    assert second.changed is True
    assert second.document.version == first.document.version
    assert second.document.chunk_size == 40
    assert len(store.list_chunks(second.document.document_id)) > first.chunks_written
