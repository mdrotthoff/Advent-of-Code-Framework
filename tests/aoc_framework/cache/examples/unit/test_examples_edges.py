"""Unit tests: edges of the shared example store (unreadable file, pure merging)."""

from __future__ import annotations

# Standard libraries
import copy
from typing import TYPE_CHECKING

# Third-party packages
import pytest

# Local application
from aoc_framework.cache.examples import (
    Entry,
    SharedExamples,
    merge_parts,
    read_shared_examples,
    replace_parts,
)

if TYPE_CHECKING:
    from pathlib import Path


def entry(text: str) -> Entry:
    """Return one stored example entry without an answer."""
    return {"input_data": text, "answer": None}


@pytest.mark.unit
def test_a_file_that_cannot_be_read_reads_as_none_with_a_warning(
    tmp_path: Path, caplog: pytest.LogCaptureFixture
) -> None:
    """Show that a file that cannot be read reads as none with a warning."""
    # Arrange
    unreadable = tmp_path / "shared.json"
    unreadable.mkdir()  # reading a folder raises an OSError, not FileNotFoundError

    # Act
    with caplog.at_level("WARNING"):
        result = read_shared_examples(path=unreadable)

    # Assert
    assert result is None
    assert [record.getMessage() for record in caplog.records] == [
        "ignoring the damaged shared example file shared.json"
    ]


@pytest.mark.unit
def test_merging_and_replacing_leave_their_arguments_unchanged() -> None:
    """Show that merging and replacing leave their arguments unchanged."""
    # Arrange
    stored: SharedExamples = {"version": 1, "parts": {"a": [entry("old")]}}
    extracted: SharedExamples = {
        "version": 1,
        "parts": {"a": [entry("new")], "b": [entry("more")]},
    }
    stored_before = copy.deepcopy(stored)
    extracted_before = copy.deepcopy(extracted)

    # Act
    merge_parts(stored=stored, extracted=extracted)
    replace_parts(stored=stored, extracted=extracted)

    # Assert
    assert stored == stored_before
    assert extracted == extracted_before
