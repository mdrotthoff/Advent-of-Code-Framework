"""Integration tests: day 1 solution with the real parsing helpers and a file."""

from typing import TYPE_CHECKING

import pytest

from aoc.y2025 import day_01

if TYPE_CHECKING:
    from pathlib import Path


@pytest.fixture
def puzzle_file(tmp_path: Path) -> Path:
    """Write made-up puzzle input to a temporary file and return its path."""
    path = tmp_path / "input.txt"
    path.write_text("4\n8\n15\n", encoding="utf-8")
    return path


@pytest.mark.integration
def test_part1_reads_input_through_real_parser(puzzle_file: Path) -> None:
    data = puzzle_file.read_text(encoding="utf-8")
    assert day_01.part1(data=data) == 27


@pytest.mark.integration
def test_part2_reads_input_through_real_parser(puzzle_file: Path) -> None:
    data = puzzle_file.read_text(encoding="utf-8")
    assert day_01.part2(data=data) == 15
