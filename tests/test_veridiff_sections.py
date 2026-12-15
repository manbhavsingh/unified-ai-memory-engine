from app.veridiff.sections import parse_markdown_sections


def test_heading_paths_and_offsets_are_preserved() -> None:
    text = "# Guide\nIntro text.\n\n## Install\nRun install.\n\n## Usage\nUse it."
    sections = parse_markdown_sections(text)

    assert [section.section_path for section in sections] == [
        "Guide", "Guide > Install", "Guide > Usage"
    ]
    for section in sections:
        assert text[section.start_offset:section.end_offset] == section.text
        assert section.start_offset <= section.end_offset


def test_plain_text_is_one_document_section() -> None:
    text = "  plain text document  "
    sections = parse_markdown_sections(text)

    assert len(sections) == 1
    assert sections[0].section_path == "Document"
    assert sections[0].text == "plain text document"
    assert text[sections[0].start_offset:sections[0].end_offset] == sections[0].text


def test_duplicate_sibling_headings_receive_stable_disambiguators() -> None:
    sections = parse_markdown_sections("# API\nFirst\n\n# API\nSecond")

    assert [section.section_path for section in sections] == ["API", "API [2]"]
