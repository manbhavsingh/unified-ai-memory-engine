# Unified AI Memory Engine

A research-oriented hybrid memory system combining retrieval-augmented generation (RAG), reusable context for stable knowledge, and adaptive routing for mixed document collections.

## Research question

Can a hybrid memory architecture balance answer quality, latency, token usage, and robustness better than standalone RAG or cached-context approaches when a knowledge base contains stable and frequently changing information?

## Planned strategies

- **RAG:** retrieve relevant evidence at query time using keyword and vector search.
- **CAG-style context reuse:** prepare and reuse stable document context. Provider-side prompt caching is an optional, separately measured capability.
- **Hybrid:** combine stable context with retrieval for dynamic or mixed questions.

## Current status

The first implementation slice is in progress on the `feat/document-ingestion` branch: PDF/TXT/Markdown parsing, deterministic chunking, and SQLite persistence. Tests and CI have been added; the first CI run will validate this slice. See [PROJECT_STATUS.md](PROJECT_STATUS.md), [TASKS.md](TASKS.md), and [docs/ingestion.md](docs/ingestion.md).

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
