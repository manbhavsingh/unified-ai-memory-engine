"""Deterministic character-based chunking with source offsets."""

from __future__ import annotations

from app.models import Chunk, PageSpan


def chunk_text(
    text: str,
    *,
    chunk_size: int = 1_000,
    chunk_overlap: int = 150,
    page_spans: tuple[PageSpan, ...] = (),
) -> list[Chunk]:
    """Split text into overlapping chunks and preserve exact source offsets.

    The splitter prefers whitespace near the end of a chunk, but falls back
    to a hard boundary for long tokens. Offsets use Python string indices.
    """
    if chunk_size <= 0:
        raise ValueError("chunk_size must be greater than zero")
    if chunk_overlap < 0:
        raise ValueError("chunk_overlap cannot be negative")
    if chunk_overlap >= chunk_size:
        raise ValueError("chunk_overlap must be smaller than chunk_size")

    if not text:
        return []

    chunks: list[Chunk] = []
    start = 0
    while start < len(text):
        end = min(start + chunk_size, len(text))
        if end < len(text):
            preferred_start = start + int(chunk_size * 0.7)
            boundary = text.rfind(" ", preferred_start, end)
            newline_boundary = text.rfind("\n", preferred_start, end)
            boundary = max(boundary, newline_boundary)
            if boundary > start:
                end = boundary

        content_start = start
        content_end = end
        while content_start < content_end and text[content_start].isspace():
            content_start += 1
        while content_end > content_start and text[content_end - 1].isspace():
            content_end -= 1

        if content_start < content_end:
            page_numbers = [
                span.page_number
                for span in page_spans
                if span.start_offset < content_end and span.end_offset > content_start
            ]
            chunks.append(
                Chunk(
                    chunk_index=len(chunks),
                    text=text[content_start:content_end],
                    start_offset=content_start,
                    end_offset=content_end,
                    page_start=min(page_numbers) if page_numbers else None,
                    page_end=max(page_numbers) if page_numbers else None,
                )
            )

        if end >= len(text):
            break
        next_start = max(start + 1, end - chunk_overlap)
        start = next_start

    return chunks
