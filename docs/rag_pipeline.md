# RAG query pipeline

## Flow

1. Validate and normalize the question.
2. Retrieve up to `top_k` chunks using the existing SQLite FTS5/BM25 retriever.
3. Assemble a bounded context. Each included chunk receives a stable answer-local label (`[S1]`, `[S2]`, ...).
4. Send a grounded prompt to an injected LLM provider.
5. Return the generated text, source metadata, strategy label, and retrieval/generation/total timings.

The response retains each source's document ID, document version, chunk ID, offsets, and page range when available. This allows later evaluation to verify which exact document version supported an answer.

## Provider boundary

`LLMProvider` is a small protocol with one `generate(prompt)` method. `MockLLMProvider` is deterministic and offline: it confirms that evidence reached the generation boundary and reports source labels, but it does not answer questions or simulate model quality.

A hosted provider (for example, Gemini) can implement the same protocol later. API access, quotas, model identity, and usage reporting must be verified before using it for experiments.

## Empty retrieval

If no chunks match, the service returns an explicit no-evidence answer and does not call the provider. This prevents an ungrounded generation call when the lexical retriever finds no evidence.

## Current limitations

- Retrieval is lexical FTS5/BM25, not semantic retrieval.
- The first pipeline has no hybrid router or reusable stable-context store.
- The mock provider is for wiring and deterministic tests only; it is not a quality baseline.
- Citation metadata is returned alongside the answer. The service does not yet parse and validate citation markers produced by a real model.
- Timing values are diagnostic single-request measurements, not benchmark results.
- Context is bounded by characters, not tokenizer tokens.
