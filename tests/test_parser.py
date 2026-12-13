from pathlib import Path

import pytest

from app.ingestion.parser import parse_document


def test_parse_txt_normalizes_newlines_and_hashes_content(tmp_path: Path) -> None:
    source = tmp_path / "notes.txt"
    source.write_text("alpha\r\nbeta\r\n", encoding="utf-8")

    parsed = parse_document(source)

    assert parsed.title == "notes"
    assert parsed.file_type == "txt"
    assert parsed.text == "alpha\nbeta"
    assert len(parsed.content_hash) == 64
    assert parsed.page_spans == ()


def test_parse_markdown_as_text(tmp_path: Path) -> None:
    source = tmp_path / "guide.md"
    source.write_text("# Heading\n\nUseful content.", encoding="utf-8")

    parsed = parse_document(source)

    assert parsed.file_type == "md"
    assert parsed.text.startswith("# Heading")


def test_reject_unsupported_file_type(tmp_path: Path) -> None:
    source = tmp_path / "image.png"
    source.write_bytes(b"not an image")

    with pytest.raises(ValueError, match="Unsupported file type"):
        parse_document(source)


def test_reject_empty_document(tmp_path: Path) -> None:
    source = tmp_path / "empty.txt"
    source.write_text(" \n  ", encoding="utf-8")

    with pytest.raises(ValueError, match="No extractable text"):
        parse_document(source)


def test_missing_file_raises(tmp_path: Path) -> None:
    with pytest.raises(FileNotFoundError):
        parse_document(tmp_path / "missing.txt")
