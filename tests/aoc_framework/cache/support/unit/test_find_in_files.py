"""Unit tests for the helpers that scan cache files for forbidden text."""

from __future__ import annotations

# Standard libraries
from typing import TYPE_CHECKING

# Third-party packages
import pytest

# Local application
# None

if TYPE_CHECKING:
    from collections.abc import Callable, Iterable
    from pathlib import Path


@pytest.mark.unit
def test_files_under_lists_every_file_recursively(
    tmp_path: Path, files_under: Callable[[Path], list[Path]]
) -> None:
    """Show that `files_under` lists every file recursively."""
    # Arrange
    (tmp_path / "a" / "b").mkdir(parents=True)
    (tmp_path / "a" / "b" / "one.txt").write_text("1")
    (tmp_path / "two.txt").write_text("2")

    # Act / Assert
    assert [p.name for p in files_under(tmp_path)] == ["one.txt", "two.txt"]


@pytest.mark.unit
def test_find_in_files_reports_the_file_and_the_needle(
    tmp_path: Path,
    find_in_files: Callable[[Path, Iterable[str]], list[tuple[Path, str]]],
) -> None:
    """Show that `find_in_files` reports the file and the needle."""
    # Arrange
    (tmp_path / "x").mkdir()
    (tmp_path / "x" / "clean.txt").write_text("nothing here")
    (tmp_path / "x" / "dirty.txt").write_text("the secret-7 value")

    # Act
    hits = find_in_files(tmp_path, ["secret-7", "absent"])

    # Assert
    assert hits == [(tmp_path / "x" / "dirty.txt", "secret-7")]


@pytest.mark.unit
def test_find_in_files_finds_nothing_in_clean_files(
    tmp_path: Path,
    find_in_files: Callable[[Path, Iterable[str]], list[tuple[Path, str]]],
) -> None:
    """Show that `find_in_files` finds nothing in clean files."""
    # Arrange
    (tmp_path / "ok.txt").write_text("fine")

    # Act / Assert
    assert find_in_files(tmp_path, ["secret-7"]) == []
