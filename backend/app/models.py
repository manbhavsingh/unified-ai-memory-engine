"""Typed data structures shared by ingestion, retrieval, and persistence."""

from dataclasses import dataclass


@dataclass(frozen=True)
class PageSpan:
    """Character range belonging to a page; end_offset is exclusive."""

    page_number: int
    start_offset: int
    end_offset: int


@dataclass(frozen=True)
class ParsedDocument:
    """A parsed source document before chunking or persistence."""

    title: str
    source_path: str
    file_type: str
    text: str
    content_hash: str
    page_spans: tuple[PageSpan, ...] = ()


@dataclass(frozen=True)
class DocumentRecord:
    """Persisted document metadata."""

    document_id: str
    title: str
    source_path: str
    file_type: str
    content_hash: str
    version: int
    chunk_size: int
    chunk_overlap: int


@dataclass(frozen=True)
class Chunk:
    """A text chunk with offsets into the parsed document."""

    chunk_index: int
    text: str
    start_offset: int
    end_offset: int
    page_start: int | None = None
    page_end: int | None = None


@dataclass(frozen=True)
class IngestResult:
    """Outcome of one ingestion attempt."""

    document: DocumentRecord
    chunks_written: int
    changed: bool


@dataclass(frozen=True)
class RetrievedChunk:
    """A ranked chunk with source metadata for citations."""

    chunk_id: str
    document_id: str
    document_version: int
    chunk_index: int
    text: str
    title: str
    source_path: str
    score: float
    start_offset: int
    end_offset: int
    page_start: int | None = None
    page_end: int | None = None
