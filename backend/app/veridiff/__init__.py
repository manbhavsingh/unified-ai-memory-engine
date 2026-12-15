"""Deterministic version-diff primitives for VeriDiff-RAG."""

from app.veridiff.diff import diff_documents
from app.veridiff.models import ChangeType, DeltaUnit, SectionBlock
from app.veridiff.sections import parse_markdown_sections

__all__ = [
    "ChangeType",
    "DeltaUnit",
    "SectionBlock",
    "diff_documents",
    "parse_markdown_sections",
]
