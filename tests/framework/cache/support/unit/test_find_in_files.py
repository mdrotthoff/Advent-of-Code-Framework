"""Unit tests for the helpers that scan cache files for forbidden text."""

from typing import TYPE_CHECKING

import pytest

if TYPE_CHECKING:
    from pathlib import Path


@pytest.mark.unit
def test_files_under_lists_every_file_recursively(tmp_path: Path, files_under) -> None:
    (tmp_path / "a" / "b").mkdir(parents=True)
    (tmp_path / "a" / "b" / "one.txt").write_text("1")
    (tmp_path / "two.txt").write_text("2")

    assert [p.name for p in files_under(tmp_path)] == ["one.txt", "two.txt"]


@pytest.mark.unit
def test_find_in_files_reports_the_file_and_the_needle(
    tmp_path: Path, find_in_files
) -> None:
    (tmp_path / "x").mkdir()
    (tmp_path / "x" / "clean.txt").write_text("nothing here")
    (tmp_path / "x" / "dirty.txt").write_text("the secret-7 value")

    hits = find_in_files(tmp_path, ["secret-7", "absent"])

    assert hits == [(tmp_path / "x" / "dirty.txt", "secret-7")]


@pytest.mark.unit
def test_find_in_files_finds_nothing_in_clean_files(
    tmp_path: Path, find_in_files
) -> None:
    (tmp_path / "ok.txt").write_text("fine")

    assert find_in_files(tmp_path, ["secret-7"]) == []
