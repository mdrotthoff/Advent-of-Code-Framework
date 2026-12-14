"""When a puzzle opens, and the guard that keeps a locked puzzle from being requested.

A puzzle opens at midnight New York time on its December day (FR-005). Asking the site
for a puzzle that has not opened yet only produces an error page, so
:func:`require_unlocked` fails first, naming the puzzle and the time left, and no
request is made (FR-006). The site's own reply stays authoritative: this module never
tries to correct an owner's clock.
"""

# Standard libraries
import datetime as dt

# Third-party packages
# None
# Local application
from aoc_framework.site.errors import PuzzleNotUnlockedError
from aoc_framework.users._aocd import AOC_TZ

NO_TIME = dt.timedelta(0)


def _checked_date(year: object, day: object) -> tuple[int, int]:
    """Validate the date the same way the cache layout does (the year first)."""
    # Imported here: ``aoc_framework.cache`` imports this module (research R-08).
    from aoc_framework.cache.layout import validate_puzzle_date  # noqa: PLC0415  # R-08

    return validate_puzzle_date(year=year, day=day)


def opening_moment(year: int, day: int) -> dt.datetime:
    """Return the moment a puzzle opens.

    Args:
        year: The puzzle year.
        day: The puzzle day.

    Returns:
        Midnight of the December day in America/New_York (timezone-aware).

    Raises:
        InvalidPuzzleDateError: If the year or the day is not a valid puzzle date.
    """
    year, day = _checked_date(year=year, day=day)
    return dt.datetime(year, 12, day, tzinfo=AOC_TZ)


def time_until_unlock(
    year: int, day: int, now: dt.datetime | None = None
) -> dt.timedelta:
    """Return how long is left until a puzzle opens.

    Args:
        year: The puzzle year.
        day: The puzzle day.
        now: The moment to measure from (timezone-aware); the current time by default.

    Returns:
        The time left, or zero from the exact opening instant on.

    Raises:
        InvalidPuzzleDateError: If the year or the day is not a valid puzzle date.
        ValueError: If ``now`` has no timezone.
    """
    opening = opening_moment(year=year, day=day)
    if now is None:
        now = dt.datetime.now(dt.UTC)
    elif now.tzinfo is None:
        message = "now must be timezone-aware"
        raise ValueError(message)
    return max(opening - now, NO_TIME)


def is_unlocked(year: int, day: int, now: dt.datetime | None = None) -> bool:
    """Tell whether a puzzle has opened (the opening instant itself counts as open).

    Args:
        year: The puzzle year.
        day: The puzzle day.
        now: The moment to test (timezone-aware); the current time by default.

    Returns:
        ``True`` when nothing is left to wait for.
    """
    return time_until_unlock(year=year, day=day, now=now) == NO_TIME


def require_unlocked(year: int, day: int, now: dt.datetime | None = None) -> None:
    """Fail unless a puzzle has opened.

    Args:
        year: The puzzle year.
        day: The puzzle day.
        now: The moment to test (timezone-aware); the current time by default.

    Raises:
        PuzzleNotUnlockedError: If the puzzle has not opened; it names the puzzle and
            the time left.
        InvalidPuzzleDateError: If the year or the day is not a valid puzzle date.
    """
    remaining = time_until_unlock(year=year, day=day, now=now)
    if remaining > NO_TIME:
        raise PuzzleNotUnlockedError(year=year, day=day, remaining=remaining)
