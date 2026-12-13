# Project Status

**Status:** Repository initialised; implementation not started.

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
- [ ] Implementation started.

## Decision log
See [ARCHITECTURE.md](ARCHITECTURE.md). Update this file as milestones are completed; do not mark work complete without evidence.
