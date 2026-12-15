"""Map character ranges in normalized document text onto PDF page numbers."""

from __future__ import annotations

from collections.abc import Sequence

from app.models import PageSpan


def validate_page_spans(page_spans: Sequence[PageSpan], text_length: int) -> None:
    """Reject page spans that cannot describe a text of ``text_length`` characters.

    Spans must be non-empty, half-open ranges that lie inside the text, must
    not overlap, and must carry strictly increasing page numbers starting at 1
    or later. Persisting inconsistent spans would silently produce wrong
    citations, so this fails loudly instead.
    """
    previous_page = 0
    previous_end = 0
    for span in page_spans:
        if span.page_number < 1 or span.page_number <= previous_page:
            raise ValueError("page_spans must have strictly increasing page numbers >= 1")
        if not 0 <= span.start_offset < span.end_offset <= text_length:
            raise ValueError(
                "page_spans must be non-empty ranges inside the document text; "
                f"page {span.page_number} has [{span.start_offset}, {span.end_offset}) "
                f"for a text of {text_length} characters"
            )
        if span.start_offset < previous_end:
            raise ValueError("page_spans must not overlap")
        previous_page = span.page_number
        previous_end = span.end_offset


def page_range(
    page_spans: Sequence[PageSpan], start: int, end: int
) -> tuple[int | None, int | None]:
    """Return (first_page, last_page) of pages overlapping the range [start, end).

    A page overlaps when ``span.start < end and span.end > start``, the same
    half-open rule used by the inherited chunker, so a range that merely
    touches a page boundary does not claim the neighbouring page. Returns
    (None, None) for an empty range, no spans, or no overlap. ``page_spans``
    must already be validated (ordered, non-overlapping).
    """
    if end <= start:
        return None, None
    first: int | None = None
    last: int | None = None
    for span in page_spans:
        if span.end_offset <= start:
            continue
        if span.start_offset >= end:
            break
        if first is None:
            first = span.page_number
        last = span.page_number
    return first, last
