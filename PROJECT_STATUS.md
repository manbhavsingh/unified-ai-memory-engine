# Project Status

**Status:** Week 1 implementation in progress on `feat/document-ingestion`; draft PR #1 is open.

## Goal
Build a hybrid AI memory engine and evaluate RAG, CAG-style context reuse, and hybrid routing under stable, dynamic, mixed, and distractor-heavy workloads.

## Constraints
- Development machine: MacBook Air 2017, Intel CPU, 8 GB RAM, no discrete GPU.
- Use hosted LLM inference where available; do not require local LLM inference.
- Use Google Colab only for optional heavier embedding or learning experiments.
- Keep the core pipeline runnable on CPU with a small corpus.
- Gemini consumer subscription does not imply API access or API quota; verify API availability separately.

## Milestones
- Week 1: corpus ingestion and RAG baseline.
- Week 2: stable-context baseline and cache measurements.
- Week 3: hybrid router.
- Week 4: versioning and invalidation.
- Week 5: benchmark harness.
- Week 6: basic dashboard.
- Week 7: ablations and optional learned-memory experiment.
- Week 8: final report, demo, and reproducibility pass.

## Completed implementation
- [x] Document, chunk, and retrieval-result data structures.
- [x] PDF, TXT, and Markdown parsing.
- [x] Deterministic character chunking with source offsets and PDF page metadata.
- [x] SQLite document/chunk persistence with content hashes and document versioning.
- [x] Idempotent re-ingestion and chunk-configuration rebuild behaviour.
- [x] SQLite FTS5 indexing and BM25-ranked keyword retrieval implementation.
- [x] Unit and integration tests authored for ingestion, persistence, and FTS5 retrieval.
- [x] GitHub Actions workflow added.
- [x] Initial ingestion-only CI run passed on Python 3.11.
- [ ] Expanded CI run covering FTS5 retrieval passed.
- [ ] Answer-generation adapter, mock provider, and source-grounded RAG query pipeline.

## Current limitations
- PDF text extraction only; scanned PDFs require OCR and are not supported yet.
- Chunking is character-based, not token-aware or semantic.
- Keyword search only; vector retrieval is not implemented.
- No answer generation or complete RAG pipeline yet.

## Decision log
See [ARCHITECTURE.md](ARCHITECTURE.md), [docs/ingestion.md](docs/ingestion.md), and [docs/retrieval.md](docs/retrieval.md). Do not mark work complete without evidence.
