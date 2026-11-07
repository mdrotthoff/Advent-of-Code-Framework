"""Integration tests: parsing helpers working together on file input."""

from typing import TYPE_CHECKING

import pytest

from utils.parsing import parse_ints, parse_lines

if TYPE_CHECKING:
    from pathlib import Path


@pytest.mark.integration
def test_parse_ints_matches_parse_lines_on_a_multiline_file(tmp_path: Path) -> None:
    path = tmp_path / "numbers.txt"
    path.write_text("  10 \n\n-3\n7\n", encoding="utf-8")
    data = path.read_text(encoding="utf-8")

    assert parse_lines(data=data) == ["10", "-3", "7"]
    assert parse_ints(data=data) == [10, -3, 7]
