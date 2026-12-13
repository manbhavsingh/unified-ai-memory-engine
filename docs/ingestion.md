# Document ingestion: initial implementation

## Supported inputs

- PDF: text extraction with `pypdf`; scanned/image-only PDFs are not OCR'd.
- TXT: UTF-8 text, with optional UTF-8 BOM.
- Markdown: stored as plain text, preserving Markdown syntax.

## Pipeline

1. Parse the source file into normalized text.
2. Compute a SHA-256 hash of the extracted text.
3. Split text deterministically using character offsets and configurable overlap.
4. Persist document metadata and chunks in SQLite in one transaction.

## Versioning behaviour

- A document is identified by its resolved source path.
- Re-ingesting identical content with identical chunk settings is a no-op.
- Changed content increments the document version and replaces old chunks.
- Changed chunk settings rebuild chunks without incrementing the content version.

## Known limitations

- Character-based chunking is a simple baseline, not a semantic/token-aware splitter.
- PDF page numbers are retained where text extraction returns page content.
- OCR, tables, image extraction, document deletion, and FTS5 indexing are not part of this first slice.
