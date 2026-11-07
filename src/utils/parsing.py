"""Input parsing helpers."""


def parse_lines(*, data: str) -> list[str]:
    """Split puzzle input into non-empty, stripped lines.

    Args:
        data: Raw puzzle input text.

    Returns:
        The stripped, non-empty lines in their original order.
    """
    return [line.strip() for line in data.splitlines() if line.strip()]


def parse_ints(*, data: str) -> list[int]:
    """Parse one integer per line.

    Args:
        data: Raw puzzle input text with one integer per non-empty line.

    Returns:
        The integers in their original order.
    """
    return [int(line) for line in parse_lines(data=data)]
