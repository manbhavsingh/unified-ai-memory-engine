"""Deterministic provider used for offline development and tests."""

from __future__ import annotations

import re

from app.llm.base import GenerationResult


class MockLLMProvider:
    """Return an explicit mock response without calling an external model.

    This provider verifies pipeline wiring and citation availability. It does
    not attempt to answer the user's question or simulate model quality.
    """

    def generate(self, prompt: str) -> GenerationResult:
        context = prompt.partition("DOCUMENT CONTEXT:\n")[2].partition(
            "\n\nANSWER:"
        )[0]
        citations = re.findall(r"\[S\d+\]", context)
        unique_citations = list(dict.fromkeys(citations))
        if unique_citations:
            evidence = ", ".join(unique_citations)
            message = (
                "MOCK RESPONSE (no language model was called). "
                f"Retrieved evidence is available in {evidence}."
            )
        else:
            message = "MOCK RESPONSE (no language model was called). No evidence supplied."
        return GenerationResult(text=message)
