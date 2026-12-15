# VeriDiff-RAG: deterministic diff and versioned storage core

The first increment adds deterministic Markdown section parsing and a line-level Myers diff engine. It emits verbatim ADDED, REMOVED, and MODIFIED delta units with half-open character offsets into both source documents.

The second increment persists document lineages, immutable versions, section chunks, and materialized deltas in SQLite. It keeps the pre-existing UAME v0.1 documents and chunks tables untouched by using vd_-prefixed tables in the same database file.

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

valid_from and as_of must be timezone-aware ISO-8601 timestamps. version_at supports both valid time (as_of) and transaction/system time (recorded_as_of). This allows the engine to answer what revision was valid at a point in time, using only information recorded by another point in time.

## Current behaviour

- Markdown ATX headings (# through ######) establish hierarchical section paths.
- Direct section content ends at the next heading, avoiding duplicate parent/child text.
- Exact section paths are aligned first. Remaining headings are greedily paired with token-set Jaccard similarity (default threshold 0.6) and stable tie-breaking.
- Matched section bodies are diffed with Myers' shortest-edit script. Adjacent insertions/deletions are combined into MODIFIED units; one-sided edits remain ADDED or REMOVED.
- Plain text without Markdown headings is treated as one Document section.
- Every revision receives a stable document ID, immutable version ID, SHA-256 content hash, sequence number, validity interval, and recorded timestamp.
- The immediately previous version is retained. New revisions close its valid-time interval and set superseded_by; prior interval metadata is copied into system-time history so earlier knowledge states remain queryable.
- Each parsed section is stored as a version-scoped verbatim chunk with exact source offsets and a content hash.
- delta_units stores transition type, old/new text spans, linked old/new chunk IDs, and effective timestamp. vd_deltas_fts makes these changes searchable with SQLite FTS5.
- search_chunks performs FTS5 retrieval over verbatim chunks and can filter candidates by valid time and recorded/system time. search_changes retrieves materialized transition records.
- Re-ingesting current content is an idempotent no-op. Reverting to content used by an older version creates a new version in the lineage.
- Versions must arrive in increasing valid-time order. Retroactive corrections are rejected in this initial implementation.
- No LLM, GPU, vector database, or network service is used.

## SQLite tables

The additive schema uses vd_documents, vd_doc_versions, vd_version_intervals, vd_chunks, vd_chunks_fts, vd_delta_units, and vd_deltas_fts. The interval-history table stores both valid-time and recorded/system-time boundaries. Namespacing prevents accidental collision with the original UAME v0.1 tables while both tracks can share one portable SQLite file.

## Deliberate scope boundary

- The parser recognises Markdown ATX headings and does not yet mask heading-looking lines inside fenced code blocks.
- The new versioned API currently ingests Markdown text. Existing PDF/TXT extraction remains available through the original UAME ingestion path, but is not yet wired into VeriDiff version ingestion.
- Retroactive corrections, cross-source contradiction adjudication, dense retrieval, answer generation, claim-level citation verification, and pointer repair are not implemented yet.
- Source authority is stored as metadata but is not yet used to adjudicate disagreements.

## Tests

Run deterministic core tests from the repository root:

~~~bash
PYTHONPATH=backend pytest -q tests/test_veridiff_*.py
~~~
