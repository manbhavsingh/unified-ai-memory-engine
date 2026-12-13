# Shared AI Agent Instructions

## Project goal
Build a reproducible research prototype comparing RAG, CAG-style stable-context reuse, and hybrid memory for corpora containing stable and dynamic information.

## Non-negotiable rules
1. Never fabricate experiment results, citations, performance claims, or completed features.
2. Keep application-level context reuse distinct from provider-side prompt caching and low-level KV-cache manipulation.
3. Do not claim to reproduce MeMo or CacheBlend unless the relevant method is actually implemented and evaluated faithfully.
4. Prefer small, testable modules and explicit interfaces over large generated code dumps.
5. Add or update tests for every behavioural change.
6. Preserve CPU-only compatibility; do not require a local GPU or local LLM.
7. Keep secrets in environment variables. Never commit API keys or private documents.
8. Record assumptions, trade-offs, and limitations in documentation.
9. Do not introduce dependencies or infrastructure without a concrete need.
10. Before modifying files, inspect the existing implementation and avoid overwriting user work.

## Engineering conventions
- Python type hints for public interfaces.
- Deterministic tests; mock external LLM/API calls.
- Separate retrieval, routing, generation, persistence, and evaluation.
- Log strategy choice and reason.
- Every answer should retain source document IDs and chunk references.
- Use document hashes and versions to invalidate stale derived context.
- Report median and spread for repeated performance measurements.

## Workflow
For each task: inspect relevant files → propose a concise plan → implement narrowly → run tests → report changed files, commands, results, limitations, and next steps.
