# Lexical Retrieval Baselines

## Inherited UAME v0.1 baseline

FTS5Retriever provides lexical retrieval over the original documents/chunks tables. Query terms are safely quoted and combined with OR; SQLite bm25() ranks matches, with lower scores more relevant. Results retain document and chunk references and source offsets.

This path remains the flat lexical baseline for experiments. It should not be treated as version-safe: the inherited ingestion store replaces chunks after an update and does not preserve all historical versions.

## VeriDiff versioned retrieval

The versioned implementation uses vd_chunks_fts for verbatim section chunks and vd_deltas_fts for materialized transition records. VeriDiffStore.search_chunks supports optional valid-time and recorded/system-time filters. VeriDiffStore.search_deltas retrieves transition evidence.

The initial smoke test should compare flat UAME FTS5/BM25 with version-scoped VeriDiff FTS5 and with version-scoped retrieval plus materialized deltas.

## Limitations

- Both paths currently use lexical FTS5 retrieval, not dense semantic search.
- No cross-encoder reranker or query expansion is implemented.
- Retrieval quality depends on corpus parsing, section alignment, query wording, and gold evidence annotation.
- SQLite must be compiled with FTS5 support.
