# Ingestion Foundations

This document records the inherited UAME v0.1 input pipeline. It remains useful as a parser baseline, but its persistence semantics differ from the version-preserving VeriDiff store.

## Supported inputs in the inherited pipeline

- PDF: text extraction with pypdf; scanned/image-only PDFs are not OCR'd.
- TXT: UTF-8 text, with optional UTF-8 BOM.
- Markdown: parsed as plain text while preserving Markdown syntax.

## Inherited pipeline

1. Parse the source file into normalized text.
2. Compute a SHA-256 hash of extracted text.
3. Split text deterministically using character offsets and configurable overlap.
4. Persist document metadata and chunks in SQLite in one transaction.
5. Keep chunk text searchable through an FTS5 index maintained by SQLite triggers.

## Important versioning distinction

The inherited ingestion store identifies documents by resolved source path. Re-ingesting unchanged content is a no-op; changed content increments a document version and replaces its old chunks. That behaviour is appropriate as a simple baseline, but it does not preserve immutable historical revisions for VeriDiff-RAG experiments.

The new versioned path is implemented in app/veridiff/store.py and exposed through app/veridiff/engine.py. It uses vd_-prefixed tables, immutable revisions, bitemporal intervals, version-scoped chunks, and materialized delta units. `VeriDiffEngine.ingest_file()` integrates the inherited PDF/TXT/Markdown parser with immutable version ingestion; PDF page spans are stored as nullable page_start/page_end metadata on versioned chunks. See [veridiff_core.md](veridiff_core.md) for the API and limitations.

## Limitations

- Character-based chunking is a baseline, not a semantic/token-aware splitter.
- PDF page numbers are retained in the inherited path where extraction returns page content.
- OCR, table structure, image extraction, and document deletion are not implemented.
- The VeriDiff parser currently recognises Markdown ATX headings and does not yet mask heading-like lines inside fenced code blocks.
