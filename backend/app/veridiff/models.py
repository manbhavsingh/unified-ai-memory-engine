"""Typed records for deterministic document-version diffs."""

from dataclasses import dataclass
from enum import Enum


class ChangeType(str, Enum):
    ADDED = "ADDED"
    REMOVED = "REMOVED"
    MODIFIED = "MODIFIED"


@dataclass(frozen=True)
class SectionBlock:
    """A heading-aligned block with offsets into its source document."""

    section_path: str
    heading: str | None
    heading_line: str | None
    heading_start: int | None
    heading_end: int | None
    text: str
    start_offset: int
    end_offset: int
    verbatim_text: str
    verbatim_start: int
    verbatim_end: int


@dataclass(frozen=True)
class DeltaUnit:
    """A verbatim change between two document revisions."""

    change_type: ChangeType
    section_path: str
    old_text: str
    new_text: str
    old_start: int | None = None
    old_end: int | None = None
    new_start: int | None = None
    new_end: int | None = None

    @property
    def diff_text(self) -> str:
        """Return a stable, human-readable transition record."""
        parts = [f"[{self.section_path} | {self.change_type.value}]"]
        if self.old_text:
            parts.append(f"Old: {self.old_text}")
        if self.new_text:
            parts.append(f"New: {self.new_text}")
        return " | ".join(parts)
