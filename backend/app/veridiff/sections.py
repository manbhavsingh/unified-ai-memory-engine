"""Deterministic Markdown section extraction with source offsets."""

from __future__ import annotations

import re
from collections import defaultdict

from app.veridiff.models import SectionBlock

_HEADING = re.compile(
    r"^(?P<marks>#{1,6})[ \t]+(?P<title>.+?)[ \t]*#*[ \t]*$",
    re.MULTILINE,
)


def parse_markdown_sections(text: str) -> list[SectionBlock]:
    """Split Markdown into direct-content heading blocks.

    A block ends at the next heading, so child sections are represented
    independently rather than duplicated inside their parent's text. All
    offsets are Python string indices and end offsets are exclusive.

    This first parser recognises ATX heading lines. It does not yet exclude
    heading-looking lines inside fenced code blocks.
    """
    if not text:
        return []

    headings = list(_HEADING.finditer(text))
    if not headings:
        start, end = _trimmed_bounds(text, 0, len(text))
        if start == end:
            return []
        value = text[start:end]
        return [
            SectionBlock(
                "Document", None, None, None, None,
                value, start, end, value, start, end,
            )
        ]

    sections: list[SectionBlock] = []
    preamble_start, preamble_end = _trimmed_bounds(text, 0, headings[0].start())
    if preamble_start < preamble_end:
        value = text[preamble_start:preamble_end]
        sections.append(
            SectionBlock(
                "Document", None, None, None, None,
                value, preamble_start, preamble_end,
                value, preamble_start, preamble_end,
            )
        )

    # Each stack entry is (heading level, path label).
    stack: list[tuple[int, str]] = []
    sibling_counts: dict[tuple[tuple[str, ...], str], int] = defaultdict(int)

    for index, match in enumerate(headings):
        level = len(match.group("marks"))
        title = match.group("title").strip()
        while stack and stack[-1][0] >= level:
            stack.pop()

        parent_path = tuple(label for _, label in stack)
        key = (parent_path, title)
        sibling_counts[key] += 1
        occurrence = sibling_counts[key]
        label = title if occurrence == 1 else f"{title} [{occurrence}]"
        stack.append((level, label))
        section_path = " > ".join(item for _, item in stack)

        body_start = match.end()
        if text.startswith("\r\n", body_start):
            body_start += 2
        elif text.startswith("\n", body_start) or text.startswith("\r", body_start):
            body_start += 1
        body_end = headings[index + 1].start() if index + 1 < len(headings) else len(text)
        start, end = _trimmed_bounds(text, body_start, body_end)
        body = text[start:end]

        sections.append(
            SectionBlock(
                section_path=section_path,
                heading=title,
                heading_line=match.group(0),
                heading_start=match.start(),
                heading_end=match.end(),
                text=body,
                start_offset=start,
                end_offset=end,
                verbatim_text=text[match.start():body_end],
                verbatim_start=match.start(),
                verbatim_end=body_end,
            )
        )

    return sections


def _trimmed_bounds(text: str, start: int, end: int) -> tuple[int, int]:
    while start < end and text[start].isspace():
        start += 1
    while end > start and text[end - 1].isspace():
        end -= 1
    return start, end
