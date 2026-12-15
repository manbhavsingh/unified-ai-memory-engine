"""Deterministic version-diff primitives and local VeriDiff engine."""

from app.veridiff.diff import diff_documents
from app.veridiff.engine import VeriDiffEngine
from app.veridiff.models import ChangeType, DeltaUnit, SectionBlock
from app.veridiff.sections import parse_markdown_sections
from app.veridiff.store import VeriDiffStore

__all__ = [
    "ChangeType",
    "DeltaUnit",
    "SectionBlock",
    "VeriDiffEngine",
    "VeriDiffStore",
    "diff_documents",
    "parse_markdown_sections",
]
