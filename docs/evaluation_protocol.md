# VeriDiff-RAG Evaluation Protocol

## Stage 1: zero-GPU retrieval smoke test

### Corpus

Use 10 public versioned documentation pages with 3–4 revisions each. Record canonical source URI, repository/project, release or version label, valid-from timestamp, retrieval timestamp, content hash, and source attribution. Keep pages from the same repository within the same dataset partition.

### Questions

Prepare 30 manually verified questions:

- 10 current-version questions.
- 10 historical/as-of questions.
- 10 implicit-change questions requiring evidence from a transition between versions.

Each question must include the expected answer, target valid time or version, gold document/version identifiers, and gold evidence chunk or delta identifiers. Do not use an LLM judge as the sole source of gold labels.

### Baselines

- **B1 — Flat lexical baseline:** inherited UAME v0.1 FTS5/BM25 retrieval, without temporal filtering or materialized change retrieval.
- **B2 — Bitemporal lexical retrieval:** VeriDiff version-scoped FTS5 retrieval with the appropriate valid-time and recorded-time filters.
- **B3 — B2 plus materialized deltas:** retrieve both version-valid chunks and transition records for implicit-change queries.

Keep top-k, question text, corpus snapshots, and tokenization as consistent as possible. Document any differences in the legacy and VeriDiff chunk representations.

### Metrics

- Recall@5 against gold chunk/delta evidence.
- Strict version accuracy for explicit version queries.
- Interval-correct temporal accuracy for as-of queries.
- Implicit-change evidence hit rate and answer accuracy.
- Stale-version retrieval rate.
- Indexing wall-clock time, SQLite database size, and query p50/p95 latency.

The stage 1 system has no generator, so do not report end-to-end answer accuracy or citation verification as if they were measured.

## Stage 2: conflict handling

Create a curated set of contemporaneous cross-source disagreements. Separate these from temporal supersession within one document lineage. Measure conflict-type macro F1, evidence coverage, and abstention quality.

## Stage 3: citation verification

Annotate claim/evidence pairs as supported, unsupported, or stale-version. Partition by repository/document into development, conformal calibration, and held-out test sets. Never place revisions of the same document lineage across calibration and test.

Report empirical unsupported/stale citation catch rate, false-flag rate on genuinely supported claims, pointer-repair success, and coverage by negative type. State the assumptions behind any conformal coverage claim, particularly exchangeability.

## Reproducibility controls

Record code commit, dataset snapshot, query IDs, expected evidence, configuration, model ID, prompt, seed, thresholds, and timestamps. Retain raw per-query JSONL traces. Use paired bootstrap confidence intervals for comparative retrieval metrics. Report failures and missing data; never represent unavailable metrics as zero.
