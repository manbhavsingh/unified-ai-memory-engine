# VeriDiff-RAG Architecture

## Research objective

Evaluate whether deterministic change materialization and bitemporal lineage improve retrieval and citation reliability over evolving documents, while keeping indexing auditable and inexpensive.

## Design principles

- Preserve verbatim evidence and exact source offsets.
- Keep document versions immutable; represent revision transitions explicitly.
- Separate valid time (when a revision is true/effective) from transaction time (when the system recorded that knowledge).
- Resolve same-document revision supersession before evaluating cross-source contradiction.
- Keep deterministic indexing independent of generator behaviour.
- Make every experimental component independently switchable for ablations.
- Maintain a CPU-only path for deterministic stages.

## Current deterministic pipeline

1. **Input:** canonical document URI, Markdown content, source ID, source authority, and timezone-aware valid_from timestamp.
2. **Section parser:** recognise Markdown ATX headings and create hierarchical section paths. Direct section bodies end at the next heading.
3. **Diff aligner:** align exact section paths first, then greedily pair unmatched headings by token-set Jaccard similarity (default 0.6).
4. **Diff engine:** run Myers shortest-edit diff over matched section lines. Emit verbatim ADDED, REMOVED, and MODIFIED records with half-open character offsets.
5. **Version store:** persist immutable content revisions and stable document identities in SQLite.
6. **Bitemporal intervals:** close the prior valid-time interval when a later revision arrives; retain recorded-time interval history so earlier knowledge states can be reconstructed.
7. **Chunk and delta indexes:** preserve per-version section chunks and index both chunks and materialized transition records in FTS5.
8. **Retrieval API:** query chunks under optional valid-time and recorded-time filters, or search materialized changes.

## Additive SQLite schema

The new implementation uses vd_-prefixed tables so it can share a database file with the inherited UAME v0.1 store without destructive migration:

- vd_documents: stable document identity, canonical URI, source ID, and source authority.
- vd_doc_versions: immutable content versions, content hash, sequence, valid_from, valid_to, recorded_at, and superseded_by.
- vd_version_intervals: bitemporal interval history with valid and recorded boundaries.
- vd_chunks: version-scoped verbatim section text, source offsets, and content hashes.
- vd_chunks_fts: FTS5 index for versioned chunk retrieval.
- vd_delta_units: materialized ADDED, REMOVED, and MODIFIED transitions linked to source versions and relevant chunks.
- vd_deltas_fts: FTS5 index for transition retrieval.

## Temporal semantics

A version is valid at time t when valid_from <= t and (valid_to is null or t < valid_to). Recorded-time filtering applies the same half-open interval rule to recorded_from and recorded_to. The as-of API accepts an optional recorded_as_of timestamp to reconstruct what the database knew at a previous system time.

The current ingestion method accepts revisions in strictly increasing valid-time order. Retroactive corrections are rejected until an explicit audit-preserving correction workflow is implemented.

## Research pipeline planned after the zero-GPU smoke test

- Version-aware dual-track retrieval over active/as-of chunks and materialized deltas.
- Dense retrieval and local reranking, only if lexical results show a measurable gap.
- Deterministic lineage supersession before cross-source conflict detection.
- Local NLI on temporally overlapping, cross-source evidence only.
- Frozen generator with structured chunk citations.
- Claim-level semantic and temporal citation checks, calibrated on a held-out set enriched with stale-version hard negatives.
- Deterministic pointer repair or explicit unsupported-claim abstention.

These stages are not yet implemented and must not be presented as current capabilities.

## Inherited UAME foundation

The previous branch supplies PDF/TXT/Markdown parsing, character chunking, SHA-256 hashes, SQLite persistence, and FTS5/BM25 retrieval. This code remains useful as an input and flat-retrieval baseline. Its document store replaces chunks on update, so it is not a substitute for the immutable VeriDiff version store.

## Explicit exclusions

No generic user-persona memory, CAG/stable-context cache experiment, adaptive routing, LLM-generated knowledge graph, Neo4j/Qdrant service, multimodal VLM index, web crawler, or frontend dashboard is required for the initial research.

## Known limitations

- Section parsing currently recognises ATX headings and does not mask heading-like lines inside fenced code blocks.
- The new versioned ingestion API currently accepts Markdown text. The inherited PDF/TXT parsing pipeline is not yet wired into it.
- The current heading-alignment heuristic is deterministic greedy Jaccard matching, not a globally optimal assignment.
- Source authority is stored but not yet used in conflict adjudication.
- Retroactive corrections and same-document branching lineages are not yet supported.
- FTS5 is lexical; dense retrieval and reranking are not implemented in the versioned pipeline.
