# Evaluation Protocol

## Question categories
- Stable: answer requires only stable documents.
- Dynamic: answer requires current/latest document state.
- Mixed: answer requires both stable and dynamic evidence.
- Distractor: similar, irrelevant, or superseded documents are present.

## Metrics
- Answer correctness: exact match/token F1 for objective questions; documented human rubric for open answers.
- Faithfulness: whether claims are supported by cited evidence.
- Retrieval: Recall@k, Precision@k, MRR where gold evidence IDs exist.
- Performance: retrieval latency, generation latency, end-to-end latency, input/output tokens, estimated cost.
- Reliability: stale-answer rate after updates, router accuracy, citation correctness.

## Controls
Use identical corpus, question set, model, generation settings, and prompt template where applicable. Record model identifier, prompt version, dataset version, strategy configuration, timestamp, and run ID. Separate cold and warm runs. Repeat performance measurements and report median plus spread.

Do not compare provider-cache token metrics against application-level reuse as if they were the same mechanism. Mark unavailable metrics as unavailable, not zero.
