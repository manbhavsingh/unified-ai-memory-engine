# VeriDiff-RAG Task Backlog

## Milestone 0 — Stabilise current branch

- [ ] Run the full Python test suite on veridiff-v1.
- [ ] Fix and document any test or type-check failures.
- [ ] Add tests for Myers diff edge cases, empty sections, duplicate headings, and offset exactness.
- [x] Add tests proving legacy UAME tables and VeriDiff vd_ tables can coexist in one SQLite file.
- [ ] Add a small CLI or script for reproducible version ingestion and query traces.

## Milestone 1 — Complete the deterministic ingestion path

- [x] Integrate inherited PDF/TXT/Markdown parsers with immutable VeriDiff revisions.
- [x] Preserve heading hierarchy for Markdown and record page spans for PDFs.
- [ ] Define canonical URI and source ID conventions.
- [ ] Support stable chunk IDs and content-hash reuse across revisions.
- [ ] Add an explicit and auditable retroactive-correction design before implementing backdated updates.
- [ ] Add parser regression fixtures for fenced code blocks and nested headings.

## Milestone 2 — Zero-GPU hypothesis smoke test

- [ ] Collect 10 public versioned documentation pages, 3–4 revisions per page.
- [ ] Store source URLs, release/version labels, valid-from dates, content hashes, and license/attribution information.
- [ ] Create 30 manually verified questions: 10 current-version, 10 historical-version, 10 implicit-change.
- [ ] Annotate gold document IDs, version IDs, chunk IDs, and delta IDs.
- [ ] Compare B1 flat UAME FTS5/BM25 with B2 bitemporal-scoped FTS5 plus materialized delta retrieval.
- [ ] Report Recall@5, strict temporal accuracy, implicit-change accuracy, indexing time, DB size, and query p50/p95 latency.
- [ ] Store raw per-query JSONL traces and aggregate results with a versioned run config.

## Milestone 3 — Conflict separation

- [ ] Add deterministic lineage-first pruning for superseded versions of the same document.
- [ ] Add temporal-overlap checks for cross-source evidence.
- [ ] Build a small curated set of contemporaneous disagreements.
- [ ] Add a local NLI adapter behind an interface; keep lexical/deterministic operation available without it.
- [ ] Measure conflict-type macro F1 and abstention behaviour.

## Milestone 4 — Neural retrieval and generation

- [ ] Add optional dense retrieval only after the lexical smoke test establishes the need.
- [ ] Evaluate a compact embedding model and a local reranker on Colab/Kaggle T4.
- [ ] Define one frozen generator and structured citation output format.
- [ ] Keep generator, prompt, decoding, and token budget fixed across comparisons.
- [ ] Measure model and GPU resource use separately from indexing costs.

## Milestone 5 — Citation verification and calibration

- [ ] Define a claim-to-evidence annotation format.
- [ ] Create unsupported, stale-version, and genuinely supported citation examples.
- [ ] Split by document/repository into development, calibration, and held-out test sets.
- [ ] Implement temporal validity checks before semantic entailment scoring.
- [ ] Implement split-conformal threshold selection with exact finite-sample quantile handling.
- [ ] Add deterministic pointer repair and unsupported-claim abstention.
- [ ] Report catch rate, false-flag rate, and empirical coverage by negative type.

## Milestone 6 — Reproducibility and release

- [ ] Add a one-command smoke-test workflow and a reproducible Colab notebook for optional GPU stages.
- [ ] Version datasets, questions, configs, prompts, seeds, and raw JSONL runs.
- [ ] Run paired bootstrap confidence intervals and appropriate significance tests for final comparisons.
- [ ] Document failure regimes and limitations.
- [ ] Publish the technical report only after all reported results are reproducible.

## Explicitly deferred

- Generic conversational/persona memory.
- CAG/stable-context caching and adaptive hybrid routing.
- Graph databases and LLM-built knowledge graphs.
- Multimodal VLM/ColPali indexing.
- Web-scraping agents and frontend dashboards.
- Weight training or fine-tuning as a prerequisite.
