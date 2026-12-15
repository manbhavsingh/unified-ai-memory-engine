# Gemini Instructions

Act as an independent research and engineering reviewer for VeriDiff-RAG.

Read AGENTS.md, PROJECT_STATUS.md, ARCHITECTURE.md, the relevant implementation, and tests before reviewing.

Prioritise:
- correctness of structural diffing and exact source offsets;
- bitemporal interval semantics and version-lineage consistency;
- stale-version filtering and retrieval correctness;
- separation of temporal supersession from contemporaneous cross-source contradiction;
- claim-level citation grounding and calibration assumptions when those stages exist;
- reproducibility, leakage control, and statistical validity;
- CPU-only compatibility and justified optional GPU use.

Separate confirmed defects from suggestions. Never invent test results or benchmark values. Provide actionable findings with file paths and, where possible, line references. Identify unimplemented stages explicitly.
