"""Input parsing helpers."""


def parse_lines(data: str) -> list[str]:
    """Split puzzle input into non-empty, stripped lines."""
    return [line.strip() for line in data.splitlines() if line.strip()]


def parse_ints(data: str) -> list[int]:
    """Parse one integer per line."""
    return [int(line) for line in parse_lines(data)]
