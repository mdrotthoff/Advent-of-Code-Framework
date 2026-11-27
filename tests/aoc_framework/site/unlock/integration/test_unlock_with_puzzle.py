"""Integration tests: the unlock guard on a real ``CachedPuzzle`` around its opening."""

import datetime as dt

import pytest

from aoc_framework.site.errors import PuzzleNotUnlockedError
from aoc_framework.site.unlock import require_unlocked, time_until_unlock

YEAR = 2025
DAY = 3
OPENING = dt.datetime(YEAR, 12, DAY, 5, 0, tzinfo=dt.UTC)  # midnight New York time
SECOND = dt.timedelta(seconds=1)


@pytest.mark.integration
def test_the_puzzle_agrees_with_the_module_one_second_before_at_and_after_opening(
    make_user, account_a, time_machine
) -> None:
    time_machine.move_to(OPENING - SECOND, tick=False)
    puzzle = make_user(account_a).puzzle(year=YEAR, day=DAY)

    assert puzzle.time_until_unlock() == SECOND
    assert puzzle.time_until_unlock() == time_until_unlock(year=YEAR, day=DAY)
    assert puzzle.is_unlocked() is False
    with pytest.raises(PuzzleNotUnlockedError) as caught:
        require_unlocked(year=YEAR, day=DAY)
    assert caught.value.remaining == SECOND

    time_machine.move_to(OPENING, tick=False)

    assert puzzle.time_until_unlock() == dt.timedelta(0)
    assert puzzle.is_unlocked() is True
    assert require_unlocked(year=YEAR, day=DAY) is None

    time_machine.move_to(OPENING + SECOND, tick=False)

    assert puzzle.is_unlocked() is True
