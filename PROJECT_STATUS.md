# Project Status

**Project:** VeriDiff-RAG  
**Active baseline:** veridiff-v1  
**File-ingestion work:** feat/file-ingestion-veridiff (PR #4)  
**Research phase:** deterministic core and zero-GPU smoke test

## Direction decision

The original Unified AI Memory Engine framing (RAG, CAG-style context reuse, and adaptive hybrid routing) has been retired as too broad for a focused research project. The useful UAME v0.1 ingestion and lexical retrieval implementation is retained as a baseline and parser/storage foundation. No wholesale deletion is warranted.

## Implemented on veridiff-v1

- [x] Deterministic Markdown ATX heading parser with hierarchical paths and source offsets.
- [x] Myers-based line diff producing verbatim ADDED, REMOVED, and MODIFIED delta units.
- [x] Section alignment by exact path followed by deterministic token-Jaccard matching.
- [x] Additive SQLite schema for document identity, immutable versions, chunks, and delta units.
- [x] Bitemporal valid-time and recorded/system-time interval history.
- [x] FTS5 indexes for versioned chunks and materialized deltas.
- [x] Ingestion, temporal version lookup, version-scoped chunk search, and delta search APIs.
- [x] Tests added for diffing, offsets, idempotency, version retention, temporal boundaries, historical knowledge reconstruction, and FTS5 search.
- [x] GitHub Actions branch filter includes veridiff-v1.

## Inherited baseline retained

- PDF, TXT, and Markdown parsing through the original ingestion path.
- Deterministic character chunking with offsets and PDF page metadata.
- SHA-256 content hashes and idempotent re-ingestion.
- SQLite persistence and FTS5/BM25 lexical retrieval.
- Existing Python 3.11 development and test setup.

The inherited document store replaces chunks when the same source changes; the VeriDiff store is the version-preserving path. The two are currently separate.

## Verification status

- GitHub Actions run [49518868300](https://github.com/manbhavsingh/veridiff-rag/actions/runs/49518868300) on `feat/file-ingestion-veridiff` completed successfully: **73 tests passed** on Python 3.11.18.
- The run includes the original 36 tests and 37 new file-ingestion tests.
- This feature branch and its passing run are awaiting PR review/merge; the default `main` branch has not yet received these changes.

## Immediate milestone: zero-GPU hypothesis smoke test

- [ ] Run the full test suite on veridiff-v1 and fix failures.
- [x] Integrate the inherited PDF/TXT/Markdown parsers with immutable version ingestion (`VeriDiffEngine.ingest_file`).
- [x] Persist nullable PDF `page_start` / `page_end` ranges on versioned chunks with an idempotent SQLite migration.
- [x] Normalize each extracted PDF page before computing offsets so page spans match normalized text.
- [ ] Build a small corpus of 10 versioned documentation pages, 3–4 versions each.
- [ ] Prepare 30 manually verified questions: 10 current, 10 historical, 10 implicit-change.
- [ ] Compare flat FTS5/BM25 against bitemporal-scoped FTS5 plus materialized delta retrieval.
- [ ] Record Recall@5, temporal accuracy, implicit-change accuracy, indexing time, DB size, and query latency.

## Not implemented yet

- Dense embeddings or vector retrieval in the VeriDiff store.
- Cross-encoder reranking.
- Cross-source contradiction adjudication / NLI.
- Answer generation.
- Claim-level citation verification and split-conformal calibration.
- Pointer repair and calibrated abstention.
- Retroactive correction workflow.

## Resource constraints

- Deterministic parsing, diffing, SQLite storage, and FTS5 retrieval run on CPU.
- Codespaces is the main development environment.
- Colab/Kaggle GPUs are reserved for later neural retrieval, reranking, NLI, and frozen-generator experiments.
- Do not require local LLM inference or paid APIs for the first milestone.
