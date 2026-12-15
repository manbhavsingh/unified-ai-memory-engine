# Shared AI Agent Instructions

## Project goal

Build VeriDiff-RAG: a reproducible, deterministic-first retrieval system for evolving documents. The research focus is structural change indexing, bitemporal version lineage, separation of temporal supersession from contemporaneous cross-source disagreement, and version-aware citation grounding.

## Non-negotiable rules

1. Never fabricate experiment results, citations, performance claims, or completed features.
2. Preserve verbatim source text, immutable version identity, content hashes, and exact character offsets.
3. Keep valid time separate from recorded/system time.
4. Resolve same-document lineage supersession before cross-source contradiction adjudication.
5. Keep deterministic indexing independent of LLM output.
6. Add or update tests for every behavioural change.
7. Preserve CPU-only compatibility for parsing, diffing, SQLite, FTS5, and the initial evaluation.
8. Use optional GPU/model dependencies only when a measured research need justifies them.
9. Keep secrets in environment variables. Never commit API keys, credentials, private documents, or raw sensitive data.
10. Record assumptions, trade-offs, and limitations.
11. Do not introduce graph databases, hosted vector stores, web agents, dashboards, or unrelated memory features without a revised research justification.
12. Before modifying files, inspect the existing implementation and avoid overwriting user work.

## Engineering conventions

- Python 3.11+ with type hints for public interfaces.
- Deterministic unit tests and temporary SQLite databases.
- Immutable version records; explicit transition records.
- Parameterized SQL and transactional writes.
- Half-open time intervals: start inclusive, end exclusive.
- Exact source offsets use Python string indices and exclusive end offsets.
- Keep legacy UAME tables separate from vd_-prefixed VeriDiff tables until a deliberate migration is tested.
- Persist stage-separated JSONL traces for experiments.
- Report median and spread for repeated performance measurements.

## Workflow

Inspect relevant files, summarise a narrow implementation plan, implement, add tests, run tests, and report exact commands and outcomes. If tests cannot be run, state that clearly.
