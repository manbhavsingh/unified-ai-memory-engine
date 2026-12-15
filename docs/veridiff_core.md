# VeriDiff-RAG: deterministic diff core

This first increment adds a deterministic Markdown section parser and a line-level Myers diff engine. It emits verbatim ADDED, REMOVED, and MODIFIED delta units with half-open character offsets into both source documents. The emitted text for each delta is the exact source slice identified by its corresponding offset pair.

## Current behaviour

- Markdown headings (# through ######) establish hierarchical section paths.
- Direct section content ends at the next heading, avoiding duplicate parent/child text.
- Exact section paths are aligned first. Unmatched headings are greedily paired using token-set Jaccard similarity (default threshold 0.6) with stable tie-breaking.
- Matched section bodies are diffed with Myers' shortest-edit script. Adjacent insertions/deletions are combined into MODIFIED units; one-sided edits remain ADDED or REMOVED.
- Plain text without Markdown headings is treated as one Document section.
- No LLM, GPU, vector database, or network service is used.

## Deliberate scope boundary

This increment does not yet persist doc_versions or delta_units, perform bitemporal interval closure, or retrieve materialized deltas through FTS5. Those are the next storage increment. The parser currently targets Markdown ATX heading syntax and does not yet mask fenced code blocks. PDF/TXT extraction and the existing ingestion path remain untouched.

## Test

Run:

    pytest -q tests/test_veridiff_sections.py tests/test_veridiff_diff.py
