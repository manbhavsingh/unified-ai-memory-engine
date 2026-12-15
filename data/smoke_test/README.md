# Zero-GPU smoke-test data

The official corpus is intentionally not pre-populated with fabricated revisions or annotations.

Use the manifest schema in corpus/manifest.template.json to register ten logical documentation pages, each with three or four immutable Markdown snapshots. Every version must include an immutable source URL, source license/attribution, retrieved timestamp, timezone-aware valid_from, local snapshot path, and SHA-256 hash.

The VersionQA-Software dataset is a candidate source corpus because it publishes 882 Markdown document versions and per-file provenance/licensing. Its source corpus is mixed-license, so preserve the per-file license and original attribution; do not assume every file has the same license.

Dataset: https://huggingface.co/datasets/VersionRAG/VersionQA-Software

The benchmark's existing question set is not imported as VeriDiff gold questions. Draft questions for this experiment must be independently annotated against the selected snapshots.

Keep large or downloaded corpora outside Git where appropriate. Only commit a small, redistributable and license-cleared subset. Never commit restricted files or claim permission based only on a general dataset description.
