# VeriDiff-RAG

**Verifiable Diff-Indexed Bitemporal Retrieval-Augmented Generation**

VeriDiff-RAG is a research prototype for retrieval over evolving documents. It investigates whether deterministic, version-aware indexing can reduce stale-version retrieval and improve citation grounding without expensive LLM-driven indexing.

The repository began as Unified AI Memory Engine (UAME), a broad RAG/CAG-style memory prototype. That framing has been retired. The reusable document-ingestion and SQLite/FTS5 foundation is retained; the research contribution is now VeriDiff-RAG.

## Research question

Does combining deterministic structural diffs, bitemporal document lineage, lineage-first supersession, and version-aware citation verification improve retrieval and grounding on evolving, multi-source documents compared with flat hybrid RAG and version-scoped retrieval?

## Proposed contribution

1. **Deterministic change indexing:** section-aligned ADDED, REMOVED, and MODIFIED units are materialized from immutable document revisions without LLM calls.
2. **Bitemporal lineage:** the system distinguishes when a fact is valid in the source world from when the system recorded that fact.
3. **Lineage-first conflict handling:** older revisions of the same document are treated as temporal supersession; only contemporaneous, cross-source evidence should enter contradiction adjudication.
4. **Version-aware citation verification:** claims should be checked for both semantic support and temporal/version validity, with calibration on realistic stale-version hard negatives.

These are research objectives, not claims that all four components are complete.

## Current implementation

The veridiff-v1 branch currently contains:

- A deterministic Markdown ATX heading parser with section paths and source offsets.
- A line-level Myers diff engine with verbatim ADDED, REMOVED, and MODIFIED delta units.
- SQLite storage for document identities, immutable revisions, version-scoped chunks, and materialized deltas.
- Valid-time intervals plus recorded/system-time interval history.
- FTS5 indexes over versioned chunks and materialized changes.
- A small Python API for ingestion, as-of version lookup, temporal chunk search, and change search.

The existing UAME v0.1 implementation is retained as a baseline and ingestion foundation:

- PDF, TXT, and Markdown parsing.
- Deterministic character chunking with source offsets and PDF page spans.
- SHA-256 content hashing and idempotent ingestion.
- SQLite persistence and FTS5/BM25 retrieval.
- CPU-only tests and a mock-friendly development setup.

The legacy ingestion store replaces current chunks on update; the new VeriDiff store preserves revisions. The two paths are deliberately separate while the versioned pipeline is being developed.

## Research smoke test

The first experiment is a zero-GPU test:

- 10 versioned documentation pages, with 3–4 revisions per page.
- 30 manually verified questions: 10 current-version, 10 historical-version, and 10 implicit-change questions.
- Compare the existing flat FTS5/BM25 baseline against bitemporal-scoped FTS5 plus materialized delta retrieval.
- Report Recall@5, temporal correctness, implicit-change accuracy, indexing time, database size, and query latency.

No result should be reported until the corpus, questions, expected evidence, and runs are committed or otherwise reproducibly recorded.

## Architecture and constraints

- Python 3.11+ and SQLite; no external database server.
- Codespaces and CPU-only development are sufficient for the deterministic stages.
- Colab/Kaggle GPU sessions are reserved for later optional embedding, reranking, NLI, and frozen-generator experiments.
- No paid API is required for the deterministic ingestion, diffing, storage, or retrieval smoke test.
- The existing PDF/TXT/Markdown parser is not yet fully integrated into the versioned VeriDiff ingestion API.

## Deliberately out of scope

The project is not pursuing generic conversational/persona memory, stable-context caching or CAG comparisons, adaptive RAG routing, LLM-built knowledge graphs, hosted vector databases, multimodal ColPali indexing, web-scraping agents, or a frontend dashboard in the initial research phase.

## Run tests

From the repository root:

    python -m pip install -e ".[dev]"
    python -m pytest -q

The new VeriDiff tests have been added, but their results must be verified on the branch before claiming that the current branch passes.

## Research integrity

- Do not invent benchmark results, citations, or completion claims.
- Keep development, calibration, and held-out test documents disjoint.
- Record corpus versions, query IDs, model identifiers, thresholds, seeds, and run configurations.
- Treat temporal validity and semantic entailment as separate checks.
- Report failure cases and limitations, including parser and timestamp assumptions.

## Security

Never commit API keys, credentials, private documents, local SQLite databases, or sensitive experiment outputs. Use the environment template for local configuration.
