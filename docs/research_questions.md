# Research Questions and Hypotheses

RQ1: How do RAG, CAG-style stable-context reuse, and hybrid routing compare across stable, dynamic, and mixed questions?

RQ2: What quality, latency, and token-cost trade-offs emerge under repeated queries?

RQ3: How robust are the strategies to document updates, stale versions, and distractor documents?

Hypotheses to test, not assume:
- H1: Query-time retrieval can be more efficient than including the full corpus for questions requiring a small subset.
- H2: Reusable stable context may reduce repeated-context processing overhead when the provider actually reuses cached input.
- H3: Hybrid routing may offer a better trade-off on mixed stable/dynamic workloads.
- H4: Incorrect invalidation can cause stale answers even when retrieval itself is correct.
