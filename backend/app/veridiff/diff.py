"""Deterministic heading-aligned document diffing using Myers' algorithm."""

from __future__ import annotations

import re
from dataclasses import dataclass

from app.veridiff.models import ChangeType, DeltaUnit, SectionBlock
from app.veridiff.sections import parse_markdown_sections

_WORD = re.compile(r"[a-z0-9]+", re.IGNORECASE)


@dataclass(frozen=True)
class _Edit:
    operation: str
    old_line: str | None
    new_line: str | None


def diff_documents(
    old_text: str,
    new_text: str,
    *,
    rename_threshold: float = 0.6,
) -> list[DeltaUnit]:
    """Produce section-aligned ADDED, REMOVED, and MODIFIED delta units.

    Exact section paths are paired first. Remaining sections are paired by a
    deterministic greedy token-Jaccard match when similarity meets the
    rename threshold; unmatched sections become additions/removals.
    Within matched sections, Myers' shortest-edit script operates on lines.
    """
    if not 0.0 <= rename_threshold <= 1.0:
        raise ValueError("rename_threshold must be between 0 and 1")

    old_sections = parse_markdown_sections(old_text)
    new_sections = parse_markdown_sections(new_text)
    pairs, old_unmatched, new_unmatched = _align_sections(
        old_sections, new_sections, rename_threshold
    )

    deltas: list[DeltaUnit] = []
    for old_index, new_index in pairs:
        old_section = old_sections[old_index]
        new_section = new_sections[new_index]
        deltas.extend(_diff_section(old_section, new_section))

    for index in old_unmatched:
        section = old_sections[index]
        old_value = _section_verbatim(section)
        if old_value:
            deltas.append(
                DeltaUnit(
                    change_type=ChangeType.REMOVED,
                    section_path=section.section_path,
                    old_text=old_value,
                    new_text="",
                    old_start=section.verbatim_start,
                    old_end=section.verbatim_end,
                )
            )

    for index in new_unmatched:
        section = new_sections[index]
        new_value = _section_verbatim(section)
        if new_value:
            deltas.append(
                DeltaUnit(
                    change_type=ChangeType.ADDED,
                    section_path=section.section_path,
                    old_text="",
                    new_text=new_value,
                    new_start=section.verbatim_start,
                    new_end=section.verbatim_end,
                )
            )

    return sorted(
        deltas,
        key=lambda item: (
            item.new_start if item.new_start is not None else item.old_start or 0,
            item.change_type.value,
            item.section_path,
        ),
    )


def _align_sections(
    old_sections: list[SectionBlock],
    new_sections: list[SectionBlock],
    threshold: float,
) -> tuple[list[tuple[int, int]], list[int], list[int]]:
    old_by_path = {
        section.section_path: index for index, section in enumerate(old_sections)
    }
    new_by_path = {
        section.section_path: index for index, section in enumerate(new_sections)
    }
    pairs = [
        (old_index, new_by_path[path])
        for path, old_index in old_by_path.items()
        if path in new_by_path
    ]
    used_old = {old for old, _ in pairs}
    used_new = {new for _, new in pairs}

    candidates: list[tuple[float, int, int]] = []
    for old_index, old_section in enumerate(old_sections):
        if old_index in used_old:
            continue
        for new_index, new_section in enumerate(new_sections):
            if new_index in used_new:
                continue
            if old_section.heading is None or new_section.heading is None:
                continue
            score = _jaccard(old_section.heading, new_section.heading)
            if score >= threshold:
                candidates.append((score, old_index, new_index))

    # Stable tie-breaking makes the alignment reproducible.
    candidates.sort(key=lambda item: (-item[0], item[1], item[2]))
    for _, old_index, new_index in candidates:
        if old_index not in used_old and new_index not in used_new:
            pairs.append((old_index, new_index))
            used_old.add(old_index)
            used_new.add(new_index)

    pairs.sort(key=lambda pair: (pair[1], pair[0]))
    return (
        pairs,
        [i for i in range(len(old_sections)) if i not in used_old],
        [i for i in range(len(new_sections)) if i not in used_new],
    )


def _jaccard(left: str, right: str) -> float:
    left_tokens = {token.lower() for token in _WORD.findall(left)}
    right_tokens = {token.lower() for token in _WORD.findall(right)}
    if not left_tokens or not right_tokens:
        return 0.0
    return len(left_tokens & right_tokens) / len(left_tokens | right_tokens)


def _diff_section(old: SectionBlock, new: SectionBlock) -> list[DeltaUnit]:
    deltas: list[DeltaUnit] = []
    if (
        old.heading_line != new.heading_line
        and old.heading_line is not None
        and new.heading_line is not None
    ):
        deltas.append(
            DeltaUnit(
                ChangeType.MODIFIED,
                new.section_path,
                old.heading_line,
                new.heading_line,
                old.heading_start,
                old.heading_end,
                new.heading_start,
                new.heading_end,
            )
        )

    old_lines = old.text.splitlines(keepends=True)
    new_lines = new.text.splitlines(keepends=True)
    edits = _myers_edits(old_lines, new_lines)
    old_offset = old.start_offset
    new_offset = new.start_offset
    pending_old: list[str] = []
    pending_new: list[str] = []
    pending_old_start: int | None = None
    pending_new_start: int | None = None

    def flush() -> None:
        nonlocal pending_old, pending_new, pending_old_start, pending_new_start
        if not pending_old and not pending_new:
            return
        change_type = (
            ChangeType.MODIFIED if pending_old and pending_new
            else ChangeType.REMOVED if pending_old
            else ChangeType.ADDED
        )
        deltas.append(
            DeltaUnit(
                change_type=change_type,
                section_path=new.section_path,
                old_text="".join(pending_old),
                new_text="".join(pending_new),
                old_start=pending_old_start,
                old_end=old_offset if pending_old else None,
                new_start=pending_new_start,
                new_end=new_offset if pending_new else None,
            )
        )
        pending_old = []
        pending_new = []
        pending_old_start = None
        pending_new_start = None

    for edit in edits:
        if edit.operation == "equal":
            flush()
            assert edit.old_line is not None and edit.new_line is not None
            old_offset += len(edit.old_line)
            new_offset += len(edit.new_line)
        elif edit.operation == "delete":
            if pending_old_start is None:
                pending_old_start = old_offset
            assert edit.old_line is not None
            pending_old.append(edit.old_line)
            old_offset += len(edit.old_line)
        else:
            if pending_new_start is None:
                pending_new_start = new_offset
            assert edit.new_line is not None
            pending_new.append(edit.new_line)
            new_offset += len(edit.new_line)
    flush()
    return deltas


def _section_verbatim(section: SectionBlock) -> str:
    return section.verbatim_text


def _myers_edits(old: list[str], new: list[str]) -> list[_Edit]:
    """Return a deterministic shortest edit script for two line sequences."""
    n, m = len(old), len(new)
    max_distance = n + m
    frontier: dict[int, int] = {1: 0}
    trace: list[dict[int, int]] = []

    for distance in range(max_distance + 1):
        trace.append(frontier.copy())
        finished = False
        for diagonal in range(-distance, distance + 1, 2):
            if diagonal == -distance or (
                diagonal != distance
                and frontier.get(diagonal - 1, -1) < frontier.get(diagonal + 1, -1)
            ):
                x = frontier.get(diagonal + 1, 0)
            else:
                x = frontier.get(diagonal - 1, 0) + 1
            y = x - diagonal

            while x < n and y < m and old[x] == new[y]:
                x += 1
                y += 1
            frontier[diagonal] = x

            if x >= n and y >= m:
                finished = True
                break
        if finished:
            break

    x, y = n, m
    edits: list[_Edit] = []
    for distance in range(len(trace) - 1, -1, -1):
        previous = trace[distance]
        diagonal = x - y
        if diagonal == -distance or (
            diagonal != distance
            and previous.get(diagonal - 1, -1) < previous.get(diagonal + 1, -1)
        ):
            previous_diagonal = diagonal + 1
            previous_x = previous.get(previous_diagonal, 0)
            previous_y = previous_x - previous_diagonal
            operation = "insert"
        else:
            previous_diagonal = diagonal - 1
            previous_x = previous.get(previous_diagonal, 0)
            previous_y = previous_x - previous_diagonal
            operation = "delete"

        while x > previous_x and y > previous_y:
            edits.append(_Edit("equal", old[x - 1], new[y - 1]))
            x -= 1
            y -= 1

        if distance > 0:
            if operation == "delete":
                edits.append(_Edit("delete", old[x - 1], None))
                x -= 1
            else:
                edits.append(_Edit("insert", None, new[y - 1]))
                y -= 1

    edits.reverse()
    return edits
