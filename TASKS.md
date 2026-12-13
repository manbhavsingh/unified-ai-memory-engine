# Task Backlog

## Week 1 — Ingestion and RAG baseline
- [x] Define document and chunk schemas.
- [x] Implement PDF, TXT, and Markdown parsing.
- [x] Implement deterministic chunking with source offsets/metadata.
- [x] Persist documents and chunks in SQLite.
- [x] Implement SQLite FTS5/BM25 keyword retrieval (expanded CI validation pending).
- [ ] Add optional small-model vector retrieval behind an interface.
- [ ] Implement answer generation adapter and mock provider.
- [ ] Return source-grounded answers with document/chunk references.
- [x] Add unit and integration tests; ingestion-only Python 3.11 CI run passed.

## Week 2 — Stable context
- [ ] Add stable/dynamic document classification metadata.
- [ ] Build deterministic stable-context snapshots.
- [ ] Store context version and included document hashes.
- [ ] Implement application-level context reuse.
- [ ] Investigate provider-side prompt caching support and limits for the chosen Gemini API model.
- [ ] Measure cold and warm requests separately.

## Week 3 — Hybrid routing
- [ ] Implement transparent rules-based router.
- [ ] Support stable-only, dynamic-only, and mixed questions.
- [ ] Add manual strategy override for controlled experiments.
- [ ] Log route and routing rationale.
- [ ] Add safe fallback behaviour.

## Week 4 — Versioning and invalidation
- [ ] Detect changed documents using content hashes.
- [ ] Rebuild affected chunks/index entries.
- [ ] Invalidate snapshots containing old document versions.
- [ ] Handle document deletion.
- [ ] Add stale-answer regression tests.

## Week 5 — Evaluation
- [ ] Create manually verified question/answer dataset.
- [ ] Run identical questions through applicable strategies.
- [ ] Measure answer correctness, faithfulness, Recall@k, MRR, latency, tokens, and estimated cost.
- [ ] Export raw runs and aggregate results.
- [ ] Record model, prompt, corpus, and configuration versions.

## Week 6 — Dashboard
- [ ] Document upload and management.
- [ ] Query interface with citations.
- [ ] Display route, route rationale, retrieved evidence, and timings.
- [ ] Show benchmark comparison charts.

## Week 7 — Ablations
- [ ] Compare keyword, vector, and hybrid retrieval.
- [ ] Test chunk sizes and top-k.
- [ ] Evaluate distractor and mixed questions.
- [ ] Optional lightweight MeMo-inspired experiment; clearly label scope.

## Week 8 — Finalisation
- [ ] Re-run experiments from a clean environment.
- [ ] Document failure cases and limitations.
- [ ] Generate plots and final report.
- [ ] Record demo instructions and screenshots.
- [ ] Verify no secrets or private data are committed.
