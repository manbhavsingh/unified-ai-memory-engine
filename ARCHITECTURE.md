# Architecture and Research Decisions

## Research question
Can hybrid memory combining reusable stable context and query-time retrieval improve the quality/latency/token-cost trade-off for document collections containing stable and dynamic knowledge?

## Strategies
1. **RAG:** query-time evidence retrieval.
2. **CAG-style:** prepared stable context reused across queries. Initially this is application-level reuse; provider prompt caching is an optional separate experiment.
3. **Hybrid:** stable context plus retrieval for dynamic or mixed questions.

## Initial design
- FastAPI backend with modular ingestion, retrieval, memory strategies, LLM adapters, persistence, and evaluation.
- SQLite for metadata and document/chunk persistence.
- SQLite FTS5/BM25 for lexical retrieval.
- FAISS as an optional vector index; keep the initial baseline runnable without it.
- Sentence Transformers with a small embedding model, CPU-capable.
- Gemini through a provider adapter only after API access and quota are verified.
- Mock LLM provider for deterministic tests and offline development.
- React + Vite dashboard after backend baselines work.

## Common strategy contract
All strategies must accept the same query representation and return a common result containing answer, sources, strategy, timing, token usage when available, and cache information.

## Document lifecycle
Each document has an ID, version, content hash, memory type, and timestamps. Any update must invalidate derived chunks/index entries and cached stable-context snapshots that include the old version.

## Evaluation controls
- Same corpus, questions, LLM model, generation settings, and prompt template wherever applicable.
- Separate stable, dynamic, mixed, and distractor question categories.
- Report CAG-style limitations on dynamic questions rather than treating it as universally applicable.
- Separate cold and warm runs; report median and variability.
- Keep raw run records and configuration metadata.
- No fabricated numbers.

## Scope exclusions
- No requirement to train or reproduce the full MeMo model.
- No requirement to implement CacheBlend or manipulate provider KV tensors.
- No local large language model inference.
- No distributed microservices or heavyweight infrastructure in the MVP.
