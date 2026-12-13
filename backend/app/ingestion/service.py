"""Orchestrate parsing, chunking, and persistence for one source file."""

from pathlib import Path

from app.db.sqlite_store import SQLiteStore
from app.ingestion.chunker import chunk_text
from app.ingestion.parser import parse_document
from app.models import IngestResult


def ingest_file(
    file_path: str | Path,
    store: SQLiteStore,
    *,
    chunk_size: int = 1_000,
    chunk_overlap: int = 150,
) -> IngestResult:
    parsed = parse_document(file_path)
    chunks = chunk_text(
        parsed.text,
        chunk_size=chunk_size,
        chunk_overlap=chunk_overlap,
        page_spans=parsed.page_spans,
    )
    document, changed = store.save_document(
        parsed,
        chunks,
        chunk_size=chunk_size,
        chunk_overlap=chunk_overlap,
    )
    return IngestResult(
        document=document,
        chunks_written=len(chunks),
        changed=changed,
    )
