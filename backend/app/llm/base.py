"""Provider-neutral interface for text generation."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol


@dataclass(frozen=True)
class GenerationResult:
    """Text returned by a provider and optional usage metadata."""

    text: str
    input_tokens: int | None = None
    output_tokens: int | None = None


class LLMProvider(Protocol):
    """Minimal interface implemented by hosted or mock LLM providers."""

    def generate(self, prompt: str) -> GenerationResult:
        """Generate a response from a fully constructed prompt."""
        ...
