"""Tests for the day 1 placeholder skeleton (uses made-up data, not puzzle text)."""

from aoc.y2025 import day_01

SAMPLE = "1\n2\n3\n"


def test_part1() -> None:
    assert day_01.part1(data=SAMPLE) == 6


def test_part2() -> None:
    assert day_01.part2(data=SAMPLE) == 3
