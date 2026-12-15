# VeriDiff-RAG Research Questions

## Primary research question

Does combining deterministic structural change indexing and bitemporal document lineage improve retrieval over evolving documents, especially for historical and implicit-change questions, compared with flat lexical retrieval?

## Research questions

- **RQ1 — Version conflation:** Does bitemporal filtering reduce retrieval of superseded versions for current and point-in-time queries?
- **RQ2 — Implicit changes:** Do materialized verbatim ADDED, REMOVED, and MODIFIED units improve Recall@5 for questions whose answer is expressed by a change between revisions rather than a single current passage?
- **RQ3 — Temporal truth versus disagreement:** Can lineage-first supersession keep older revisions separate from contemporaneous cross-source contradictions?
- **RQ4 — Citation reliability:** Does adding a temporal validity predicate to semantic claim verification improve stale-citation detection when calibrated on on-topic stale-version hard negatives?

## Hypotheses to test, not assume

- **H1:** Bitemporal-scoped retrieval reduces stale-version evidence compared with flat FTS5/BM25.
- **H2:** Materialized deterministic delta units improve retrieval of evidence for implicit-change questions.
- **H3:** Same-document supersession should be resolved through lineage metadata before cross-source contradiction detection.
- **H4:** Calibrating citation verification on stale-version hard negatives should be more robust to version-confusion errors than calibration on easy off-topic distractors.

The first zero-GPU smoke test addresses RQ1 and RQ2 only; RQ3 and RQ4 require later components and datasets.
