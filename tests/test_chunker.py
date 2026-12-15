import pytest

from app.ingestion.chunker import chunk_text
from app.models import PageSpan


def test_chunks_respect_size_and_source_offsets() -> None:
    text = "alpha beta gamma delta epsilon zeta eta theta"
    chunks = chunk_text(text, chunk_size=18, chunk_overlap=4)

    assert len(chunks) > 1
    for chunk in chunks:
        assert chunk.text == text[chunk.start_offset:chunk.end_offset]
        assert len(chunk.text) <= 18


def test_chunker_assigns_pdf_page_ranges() -> None:
    text = "first page\n\nsecond page"
    spans = (PageSpan(1, 0, 10), PageSpan(2, 12, len(text)))

    chunks = chunk_text(text, chunk_size=100, chunk_overlap=0, page_spans=spans)

    assert chunks[0].page_start == 1
    assert chunks[0].page_end == 2


@pytest.mark.parametrize(
    ("chunk_size", "chunk_overlap"),
    [(0, 0), (10, -1), (10, 10)],
)
def test_invalid_chunk_settings_raise(chunk_size: int, chunk_overlap: int) -> None:
    with pytest.raises(ValueError):
        chunk_text("some text", chunk_size=chunk_size, chunk_overlap=chunk_overlap)


def test_empty_text_returns_no_chunks() -> None:
    assert chunk_text("") == []
