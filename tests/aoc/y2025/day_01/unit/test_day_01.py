"""Unit tests for the day 1 placeholder skeleton (made-up data, not puzzle text)."""

import pytest

from aoc.y2025 import day_01

SAMPLE = "1\n2\n3\n"


@pytest.mark.unit
def test_part1_sums_numbers() -> None:
    assert day_01.part1(data=SAMPLE) == 6


@pytest.mark.unit
def test_part2_returns_largest_number() -> None:
    assert day_01.part2(data=SAMPLE) == 3
