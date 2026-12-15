import pytest

from app.veridiff import ChangeType, diff_documents


def test_modified_lines_are_emitted_verbatim_with_exact_offsets() -> None:
    old = "# Guide\n\nKeep this.\nOld value.\n"
    new = "# Guide\n\nKeep this.\nNew value.\n"

    deltas = diff_documents(old, new)

    assert len(deltas) == 1
    delta = deltas[0]
    assert delta.change_type is ChangeType.MODIFIED
    assert delta.old_text == "Old value."
    assert delta.new_text == "New value."
    assert old[delta.old_start:delta.old_end] == delta.old_text
    assert new[delta.new_start:delta.new_end] == delta.new_text


def test_added_and_removed_sections_are_explicit() -> None:
    old = "# Guide\n\nIntro."
    new = "# Guide\n\nIntro.\n\n## Limits\nNo external services."

    added = diff_documents(old, new)
    added_limit = next(
        item for item in added
        if item.change_type is ChangeType.ADDED and "No external services" in item.new_text
    )
    assert new[added_limit.new_start:added_limit.new_end] == added_limit.new_text

    removed = diff_documents(new, old)
    removed_limit = next(
        item for item in removed
        if item.change_type is ChangeType.REMOVED and "No external services" in item.old_text
    )
    assert new[removed_limit.old_start:removed_limit.old_end] == removed_limit.old_text


def test_renamed_heading_is_paired_by_jaccard_similarity() -> None:
    old = "## Runtime Configuration\n\nUse Python 3.11."
    new = "## Runtime Configuration Guide\n\nUse Python 3.12."

    deltas = diff_documents(old, new)

    assert any(
        item.change_type is ChangeType.MODIFIED
        and item.old_text.startswith("## Runtime Configuration")
        for item in deltas
    )
    assert any(
        item.change_type is ChangeType.MODIFIED
        and "3.11" in item.old_text and "3.12" in item.new_text
        for item in deltas
    )
    assert not any(item.change_type is ChangeType.ADDED for item in deltas)
    assert not any(item.change_type is ChangeType.REMOVED for item in deltas)


def test_identical_documents_produce_no_deltas() -> None:
    text = "# Guide\n\nFirst paragraph.\n\n## API\nCall run()."
    assert diff_documents(text, text) == []


def test_empty_documents_and_invalid_threshold() -> None:
    assert diff_documents("", "") == []
    with pytest.raises(ValueError, match="rename_threshold"):
        diff_documents("a", "b", rename_threshold=1.5)
