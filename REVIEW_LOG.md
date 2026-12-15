# Review Log

Record reviews with date, commit, reviewer, files inspected, findings, severity, and resolution. Do not record approvals before inspecting code and test evidence.

## Research direction reset

- Scope: retired the broad UAME RAG/CAG/context-reuse and adaptive-routing framing in favour of VeriDiff-RAG.
- Retained: the inherited parsers, deterministic chunking, SHA-256 hashing, SQLite/FTS5 storage, and flat BM25 retrieval as implementation foundations and baselines.
- Added on veridiff-v1: deterministic section diffing, bitemporal version storage, version-scoped chunks, materialized delta units, and FTS5 delta retrieval.
- Verification: legacy ingestion tests previously passed on feat/document-ingestion. The newly added VeriDiff tests still require a fresh run on veridiff-v1. Do not infer their status from the legacy CI result.
