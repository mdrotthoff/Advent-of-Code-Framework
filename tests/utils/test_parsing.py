"""Tests for input parsing helpers."""

from utils.parsing import parse_ints, parse_lines


def test_parse_lines_strips_and_drops_blanks() -> None:
    assert parse_lines(data=" a \n\nb\n") == ["a", "b"]


def test_parse_ints() -> None:
    assert parse_ints(data="1\n-2\n3\n") == [1, -2, 3]
