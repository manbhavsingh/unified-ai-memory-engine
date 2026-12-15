# VeriDiff-RAG: deterministic diff and versioned storage core

The first increment adds deterministic Markdown section parsing and a line-level Myers diff engine. It emits verbatim ADDED, REMOVED, and MODIFIED delta units with half-open character offsets into both source documents.

The second increment persists document lineages, immutable versions, section chunks, and materialized deltas in SQLite. It keeps the pre-existing UAME v0.1 documents and chunks tables untouched by using vd_-prefixed tables in the same database file.

The third increment connects the inherited file parser to the versioned store: `VeriDiffEngine.ingest_file()` ingests PDF, TXT, and Markdown files as immutable revisions, and PDF page references are persisted on each versioned chunk.

## Public interface

~~~python
from app.veridiff import VeriDiffEngine

engine = VeriDiffEngine("data/memory_engine.db")

v1 = engine.ingest(
    "https://example.test/docs/guide.md",
    "# Guide\n\nInstall package 1.0.\n",
    valid_from="2025-01-01T00:00:00Z",
    version_label="v1",
    source_id="example-docs",
)

v2 = engine.ingest(
    "https://example.test/docs/guide.md",
    "# Guide\n\nInstall package 2.0.\n",
    valid_from="2025-02-01T00:00:00Z",
    version_label="v2",
    source_id="example-docs",
)

current = engine.version_at(
    "https://example.test/docs/guide.md",
    as_of="2025-02-10T00:00:00Z",
)
current_chunks = engine.search_chunks(
    "install package",
    canonical_uri="https://example.test/docs/guide.md",
    as_of="2025-02-10T00:00:00Z",
)
changes = engine.search_changes("package 2.0", doc_id=v2["doc_id"])
~~~

### File ingestion

~~~python
from app.veridiff import VeriDiffEngine

engine = VeriDiffEngine("data/memory_engine.db")

result = engine.ingest_file(
    file_path="documents/guide.pdf",
    valid_from="2025-01-01T00:00:00Z",
    version_label="v1",
    source_id="local-documents",
)
# result: doc_id, version_id, version_seq, version_label, changed, delta_count,
#         plus canonical_uri and file_type
~~~

Signature: `ingest_file(file_path, valid_from, version_label=None, source_id="default", source_authority=0.5, *, canonical_uri=None)`.

`ingest_file` is a thin orchestration layer. It validates `valid_from` (before any parsing, so a typo does not cost a large PDF parse), calls the existing `parse_document()`, chooses the canonical URI, and hands the normalized text and page spans to `VeriDiffStore.ingest_markdown()`. Everything else (hashing, immutable versions, bitemporal intervals, deltas, idempotency) is unchanged. `parse_document()` keeps owning file errors: a missing file raises `FileNotFoundError`; an unsupported extension, non-UTF-8 text, or a file with no extractable text raises `ValueError`.

Markdown example. Heading hierarchy is preserved as section paths (`Guide`, `Guide > Install`, `Guide > Install > Linux`, ...). Editing the file and ingesting again with a later `valid_from` creates version 2 and materializes deltas:

~~~python
r1 = engine.ingest_file("docs/guide.md", valid_from="2025-01-01T00:00:00Z", version_label="v1")
# ... edit docs/guide.md ...
r2 = engine.ingest_file("docs/guide.md", valid_from="2025-02-01T00:00:00Z", version_label="v2")
assert r2["version_seq"] == 2 and r2["delta_count"] > 0
engine.search_changes("apt-get", doc_id=r2["doc_id"])
~~~

PDF example. Page references come back on every chunk-level result:

~~~python
r = engine.ingest_file("documents/manual.pdf", valid_from="2025-01-01T00:00:00Z", source_id="local-documents")
for hit in engine.search_chunks("installation", canonical_uri=r["canonical_uri"]):
    print(hit["section_path"], hit["page_start"], hit["page_end"])
~~~

### Canonical URIs for local files

If `canonical_uri` is given it is used as-is (surrounding whitespace is stripped; a blank string is rejected rather than silently replaced). Otherwise the URI is `Path(resolved_absolute_path).as_uri()`, for example `file:///home/ana/my%20docs/guide%20v1.md`. Relative paths, `..` segments, `~`, and symlinks all resolve to the same URI for the same file, and special characters are percent-encoded. The URI is the lineage key, so moving or renaming a file without passing an explicit `canonical_uri` starts a new lineage. Pass a stable `canonical_uri` whenever the file's location may change.

### PDF page references

`vd_chunks` has nullable `page_start` and `page_end` columns. For each section chunk, the page range is the first and last page whose character span overlaps the chunk's content, using the half-open rule `span.start < content_end and span.end > content_start` (the same rule as the inherited chunker). Whitespace at the chunk's edges is ignored, so a chunk that ends exactly where the next page begins does not claim that page. Page numbers are the real PDF page numbers: pages without extractable text are skipped but do not renumber the rest. A chunk that overlaps no page span, and every chunk of a TXT or Markdown file, stores NULL.

Offsets: `char_start`/`char_end` and all page spans index the same normalized `ParsedDocument.text`, which is also what is stored as the version's `raw_content`. To keep that true, `_parse_pdf` normalizes `\r\n` and `\r` inside each extracted page *before* measuring page offsets; otherwise a carriage return in page text would shift every later span by one character after the document-level normalization. Page spans are validated before writing (non-empty, inside the text, ordered, non-overlapping, strictly increasing page numbers) and an inconsistent set is rejected without writing anything.

`search_chunks` and `get_chunks` return `page_start` and `page_end`. Delta records link to chunk IDs and can reach page metadata through them; they do not duplicate it.

### PDF parser limitations

- Text comes from pypdf `extract_text()` only. There is no OCR: an image-only (scanned) PDF raises `ValueError: No extractable text`, and individual image-only pages inside an otherwise textual PDF are silently skipped.
- Reading order, columns, tables, headers/footers, page numbers, and hyphenation are whatever pypdf emits. Running headers and page numbers become part of chunk text and therefore of deltas.
- Page references are as precise as the section chunks. A PDF whose extracted text has no Markdown-style headings becomes a single `Document` chunk, so its range is the whole document (for example pages 1-40). Finer page citations need a finer chunker, which is not part of this increment.
- PDF and TXT text goes through the Markdown section parser, so an extracted line that starts with `#` followed by a space is treated as a heading.
- Identity is the SHA-256 of the extracted text. Upgrading pypdf can change extraction and therefore register a new version with deltas even though the file is unchanged. If the text is identical but pagination differs, or the same text was first stored without page metadata, re-ingesting is a no-op and existing page metadata is not rewritten.
- Encrypted or corrupt PDFs fail with whatever pypdf raises.

valid_from and as_of must be timezone-aware ISO-8601 timestamps. version_at supports both valid time (as_of) and transaction/system time (recorded_as_of). This allows the engine to answer what revision was valid at a point in time, using only information recorded by another point in time.

## Current behaviour

- Markdown ATX headings (# through ######) establish hierarchical section paths.
- Direct section content ends at the next heading, avoiding duplicate parent/child text.
- Exact section paths are aligned first. Remaining headings are greedily paired with token-set Jaccard similarity (default threshold 0.6) and stable tie-breaking.
- Matched section bodies are diffed with Myers' shortest-edit script. Adjacent insertions/deletions are combined into MODIFIED units; one-sided edits remain ADDED or REMOVED.
- Plain text without Markdown headings is treated as one Document section.
- Every revision receives a stable document ID, immutable version ID, SHA-256 content hash, sequence number, validity interval, and recorded timestamp.
- The immediately previous version is retained. New revisions close its valid-time interval and set superseded_by; prior interval metadata is copied into system-time history so earlier knowledge states remain queryable.
- Each parsed section is stored as a version-scoped verbatim chunk with exact source offsets, a content hash, and (for PDFs) the first and last page it overlaps.
- `ingest_file` stores the parser's normalized text, so a CRLF/LF-only difference between two saves of the same file is not a new revision.
- delta_units stores transition type, old/new text spans, linked old/new chunk IDs, and effective timestamp. vd_deltas_fts makes these changes searchable with SQLite FTS5.
- search_chunks performs FTS5 retrieval over verbatim chunks and can filter candidates by valid time and recorded/system time. search_changes retrieves materialized transition records.
- Re-ingesting current content is an idempotent no-op. Reverting to content used by an older version creates a new version in the lineage.
- Versions must arrive in increasing valid-time order. Retroactive corrections are rejected in this initial implementation.
- No LLM, GPU, vector database, or network service is used.

## SQLite tables

The additive schema uses vd_documents, vd_doc_versions, vd_version_intervals, vd_chunks, vd_chunks_fts, vd_delta_units, and vd_deltas_fts. `vd_chunks` carries nullable `page_start` and `page_end` columns.

Databases created before those columns existed are upgraded when `VeriDiffStore` (or `VeriDiffEngine`) opens them: it checks `PRAGMA table_info(vd_chunks)` and runs `ALTER TABLE ... ADD COLUMN` only for missing columns, so the upgrade is idempotent, preserves every existing row (with NULL page fields), leaves the FTS5 tables untouched (page columns are not indexed), and ignores a duplicate-column error if another process adds the column first. No table is dropped or rebuilt. The interval-history table stores both valid-time and recorded/system-time boundaries. Namespacing prevents accidental collision with the original UAME v0.1 tables while both tracks can share one portable SQLite file.

## Deliberate scope boundary

- The parser recognises Markdown ATX headings and does not yet mask heading-looking lines inside fenced code blocks.
- The versioned API ingests Markdown text (`ingest`) and PDF/TXT/Markdown files (`ingest_file`). The original UAME ingestion path is unchanged and still replaces content in place; it is not used by VeriDiff.
- No OCR is implemented; see "PDF parser limitations" above.
- Retroactive corrections, cross-source contradiction adjudication, dense retrieval, answer generation, claim-level citation verification, and pointer repair are not implemented yet.
- Source authority is stored as metadata but is not yet used to adjudicate disagreements.

## Tests

Run deterministic core tests from the repository root:

~~~bash
PYTHONPATH=backend pytest -q tests/test_veridiff_*.py
~~~

The file-ingestion tests are in `tests/test_veridiff_file_ingestion.py`. They build small real PDFs in memory and need no binary fixtures. From the repository root, `pytest -q` runs the whole suite.
