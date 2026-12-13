# Keyword retrieval

## Implementation

`FTS5Retriever` provides a lexical retrieval baseline backed by SQLite FTS5. Chunks are indexed through insert/delete/update triggers, so the search index stays synchronized with the chunk table in the same SQLite transaction.

The query is tokenized into words and safely quoted as FTS5 terms. Terms are combined with OR, then ranked using SQLite's `bm25()` function. Lower BM25 scores are more relevant. Results include the document title, source path, document/version IDs, chunk ID, offsets, page range, and score so a later answer layer can cite its evidence.

## Usage

```python
from app.db.sqlite_store import SQLiteStore
from app.retrieval.fts import FTS5Retriever

store = SQLiteStore("data/memory_engine.db")
retriever = FTS5Retriever(store)

for result in retriever.search("stable memory architecture", top_k=5):
    print(result.title, result.chunk_id, result.score)
    print(result.text)
```

## Limitations

- This is lexical retrieval, not semantic search.
- Query terms are ORed; the first version does not implement phrase boosts, field filters, or query expansion.
- Search quality depends on the chunk size and the corpus vocabulary.
- SQLite must be compiled with FTS5 support.
