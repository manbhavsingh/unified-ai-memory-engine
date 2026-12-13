# Unified AI Memory Engine

A research-oriented hybrid memory system combining retrieval-augmented generation (RAG), reusable context for stable knowledge, and adaptive routing for mixed document collections.

## Research question

Can a hybrid memory architecture balance answer quality, latency, token usage, and robustness better than standalone RAG or cached-context approaches when a knowledge base contains stable and frequently changing information?

## Planned strategies

- **RAG:** retrieve relevant evidence at query time using keyword and vector search.
- **CAG-style context reuse:** prepare and reuse stable document context. Provider-side prompt caching is an optional, separately measured capability.
- **Hybrid:** combine stable context with retrieval for dynamic or mixed questions.

## Current status

The `feat/document-ingestion` branch contains the first backend slice: PDF/TXT/Markdown parsing, deterministic chunking, SQLite persistence with content versioning, and SQLite FTS5/BM25 keyword retrieval. The ingestion-only test suite passed once on Python 3.11; the expanded FTS5 test suite is awaiting CI validation. See [PROJECT_STATUS.md](PROJECT_STATUS.md), [TASKS.md](TASKS.md), [docs/ingestion.md](docs/ingestion.md), and [docs/retrieval.md](docs/retrieval.md).

## Planned stack

Python, FastAPI, SQLite/FTS5, FAISS, Sentence Transformers, Gemini API (optional provider adapter), React + Vite, pytest, pandas.

The initial implementation is designed for CPU-only development on a low-memory laptop. Large local language models are not required.

## Research integrity

- Do not invent benchmark results.
- Keep datasets, prompts, model identifiers, settings, and run metadata versioned.
- Distinguish application-level context reuse from provider-side prompt caching and low-level KV-cache manipulation.
- Describe the optional learned-memory experiment as MeMo-inspired, not a reproduction, unless the paper's method is faithfully reproduced.
- Report limitations and failure cases, not only favourable results.

## Security

Never commit API keys, credentials, private documents, local databases, or raw experiment outputs containing sensitive information. Start from `.env.example`.

## Development

Implementation instructions and milestones are maintained in `AGENTS.md`, `CLAUDE.md`, `GEMINI.md`, `ARCHITECTURE.md`, and `TASKS.md`.
