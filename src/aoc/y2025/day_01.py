"""Placeholder solution skeleton showing the part1/part2 convention."""

from utils.parsing import parse_ints


def part1(*, data: str) -> int:
    """Return the answer for part 1 (placeholder: sum of the input numbers).

    Args:
        data: Raw puzzle input text.

    Returns:
        The sum of the input numbers.
    """
    return sum(parse_ints(data=data))


def part2(*, data: str) -> int:
    """Return the answer for part 2 (placeholder: largest input number).

    Args:
        data: Raw puzzle input text.

    Returns:
        The largest input number.
    """
    return max(parse_ints(data=data))
