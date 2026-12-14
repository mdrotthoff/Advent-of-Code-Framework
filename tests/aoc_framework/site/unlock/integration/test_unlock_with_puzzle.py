"""Integration tests: the unlock guard on a real ``CachedPuzzle`` around its opening."""

# Standard libraries
import datetime as dt
from collections.abc import Callable

# Third-party packages
import pytest
from time_machine import TimeMachineFixture

# Local application
from aoc_framework.site.errors import PuzzleNotUnlockedError
from aoc_framework.site.unlock import require_unlocked, time_until_unlock
from aoc_framework.users.models import AocUser
from tests.support.fake_site import FakeAccount

YEAR = 2025
DAY = 3
OPENING = dt.datetime(YEAR, 12, DAY, 5, 0, tzinfo=dt.UTC)  # midnight New York time
SECOND = dt.timedelta(seconds=1)


@pytest.mark.integration
def test_the_puzzle_agrees_with_the_module_one_second_before_at_and_after_opening(
    make_user: Callable[..., AocUser],
    account_a: FakeAccount,
    time_machine: TimeMachineFixture,
) -> None:
    """Show that the puzzle agrees with the module around its opening moment."""
    # Arrange
    time_machine.move_to(OPENING - SECOND, tick=False)

    # Act
    puzzle = make_user(account_a).puzzle(year=YEAR, day=DAY)

    # Assert
    assert puzzle.time_until_unlock() == SECOND  # pyrefly: ignore[missing-attribute]  # make_user returns aocd's Puzzle; the framework's CachedPuzzle adds this method
    assert puzzle.time_until_unlock() == time_until_unlock(year=YEAR, day=DAY)  # pyrefly: ignore[missing-attribute]  # make_user returns aocd's Puzzle; the framework's CachedPuzzle adds this method
    assert puzzle.is_unlocked() is False  # pyrefly: ignore[missing-attribute]  # make_user returns aocd's Puzzle; the framework's CachedPuzzle adds this method
    with pytest.raises(PuzzleNotUnlockedError) as caught:
        require_unlocked(year=YEAR, day=DAY)
    assert caught.value.remaining == SECOND

    time_machine.move_to(OPENING, tick=False)

    assert puzzle.time_until_unlock() == dt.timedelta(0)  # pyrefly: ignore[missing-attribute]  # make_user returns aocd's Puzzle; the framework's CachedPuzzle adds this method
    assert puzzle.is_unlocked() is True  # pyrefly: ignore[missing-attribute]  # make_user returns aocd's Puzzle; the framework's CachedPuzzle adds this method
    assert require_unlocked(year=YEAR, day=DAY) is None

    time_machine.move_to(OPENING + SECOND, tick=False)

    assert puzzle.is_unlocked() is True  # pyrefly: ignore[missing-attribute]  # make_user returns aocd's Puzzle; the framework's CachedPuzzle adds this method
