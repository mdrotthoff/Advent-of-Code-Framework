"""Unit tests for input parsing helpers."""

import pytest
from hypothesis import given
from hypothesis import strategies as st

from utils.parsing import parse_ints, parse_lines


@pytest.mark.unit
def test_parse_lines_strips_and_drops_blanks() -> None:
    assert parse_lines(data=" a \n\nb\n") == ["a", "b"]


@pytest.mark.unit
def test_parse_ints_reads_one_integer_per_line() -> None:
    assert parse_ints(data="1\n-2\n3\n") == [1, -2, 3]


@pytest.mark.unit
@given(numbers=st.lists(st.integers()))
def test_parse_ints_round_trips_any_integer_list(numbers: list[int]) -> None:
    data = "\n".join(str(number) for number in numbers)
    assert parse_ints(data=data) == numbers
