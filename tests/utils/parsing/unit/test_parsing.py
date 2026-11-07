"""Unit tests for input parsing helpers."""

import pytest

from utils.parsing import parse_ints, parse_lines


@pytest.mark.unit
def test_parse_lines_strips_and_drops_blanks() -> None:
    assert parse_lines(data=" a \n\nb\n") == ["a", "b"]


@pytest.mark.unit
def test_parse_ints_reads_one_integer_per_line() -> None:
    assert parse_ints(data="1\n-2\n3\n") == [1, -2, 3]
