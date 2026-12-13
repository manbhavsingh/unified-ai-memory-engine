# Project Status

**Status:** Week 1 implementation in progress on `feat/document-ingestion`.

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

## Completed
- [x] Public repository created by owner.
- [x] Initial collaboration and research instructions added.
- [x] Initial document, chunk, and ingestion-result data structures added.
- [x] PDF, TXT, and Markdown parsing implementation added.
- [x] Deterministic character chunking with source offsets added.
- [x] SQLite document/chunk persistence and content versioning added.
- [x] Unit and integration tests authored.
- [x] GitHub Actions test workflow added.
- [ ] First CI run passed.
- [ ] FTS5/BM25 retrieval and RAG baseline.

## Current limitations
- PDF text extraction only; scanned PDFs require OCR and are not supported yet.
- Chunking is character-based, not token-aware or semantic.
- No vector retrieval, answer generation, or RAG pipeline yet.
- Tests have been authored but are not yet verified by a successful CI run.

## Decision log
See [ARCHITECTURE.md](ARCHITECTURE.md) and [docs/ingestion.md](docs/ingestion.md). Do not mark work complete without evidence.
