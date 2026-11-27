"""Integration tests: a puzzle that has not opened is never requested (FR-005)."""

import datetime as dt
from typing import TYPE_CHECKING

import pytest
from aocd.exceptions import PuzzleLockedError

from aoc_framework.site.errors import PuzzleNotUnlockedError

if TYPE_CHECKING:
    from collections.abc import Callable
    from pathlib import Path

YEAR = 2025
DAY = 3
OPENING = dt.datetime(YEAR, 12, DAY, 5, 0, tzinfo=dt.UTC)  # midnight in New York
BEFORE = OPENING - dt.timedelta(hours=1, minutes=30)
AFTER = OPENING + dt.timedelta(hours=1)

OPERATIONS: dict[str, Callable] = {
    "input_data": lambda puzzle: puzzle.input_data,
    "title": lambda puzzle: puzzle.title,
    "examples": lambda puzzle: puzzle.examples,
    "easter_eggs": lambda puzzle: puzzle.easter_eggs,
    "answer_a": lambda puzzle: puzzle.answer_a,
    "refresh_initial_page": lambda puzzle: puzzle.refresh_initial_page(),
    "refresh_examples": lambda puzzle: puzzle.refresh_examples(),
}


@pytest.fixture
def puzzle_at(make_user, account_a, time_machine):
    """Return a function that builds the test puzzle with the clock at a moment."""

    def build(moment: dt.datetime):
        time_machine.move_to(moment, tick=False)
        return make_user(account_a).puzzle(year=YEAR, day=DAY)

    return build


@pytest.mark.integration
@pytest.mark.parametrize("operation", sorted(OPERATIONS))
def test_a_locked_puzzle_costs_no_request_and_leaves_no_file(
    puzzle_at, fake_advent, files_under, configured_data_dir: Path, operation: str
) -> None:
    puzzle = puzzle_at(BEFORE)
    requests_before = len(fake_advent.requests)
    files_before = files_under(configured_data_dir)

    with pytest.raises(PuzzleNotUnlockedError) as caught:
        OPERATIONS[operation](puzzle)

    assert caught.value.remaining == dt.timedelta(hours=1, minutes=30)
    assert (caught.value.year, caught.value.day) == (YEAR, DAY)
    assert "1 h 30 min 00 s" in str(caught.value)
    assert len(fake_advent.requests) == requests_before
    assert files_under(configured_data_dir) == files_before


@pytest.mark.integration
def test_a_cached_input_and_a_cached_page_still_work_offline_while_locked(
    make_user, account_a, fake_advent, time_machine
) -> None:
    time_machine.move_to(AFTER, tick=False)
    user = make_user(account_a)
    first = user.puzzle(year=YEAR, day=DAY)
    data, title = first.input_data, first.title
    requests_after_fetch = len(fake_advent.requests)

    time_machine.move_to(BEFORE, tick=False)  # a clock set back must not hide the cache
    again = user.puzzle(year=YEAR, day=DAY)

    assert (again.input_data, again.title) == (data, title)
    assert len(fake_advent.requests) == requests_after_fetch


@pytest.mark.integration
@pytest.mark.parametrize("operation", ["input_data", "title", "refresh_initial_page"])
def test_after_the_opening_moment_the_same_calls_make_requests(
    puzzle_at, fake_advent, operation: str
) -> None:
    # the exact opening instant counts as open
    puzzle = puzzle_at(OPENING)
    requests_before = len(fake_advent.requests)

    OPERATIONS[operation](puzzle)

    assert len(fake_advent.requests) > requests_before


@pytest.mark.integration
def test_the_remaining_time_and_the_open_flag_agree(puzzle_at, time_machine) -> None:
    puzzle = puzzle_at(BEFORE)

    assert puzzle.time_until_unlock() == dt.timedelta(hours=1, minutes=30)
    assert puzzle.is_unlocked() is False

    time_machine.move_to(OPENING, tick=False)

    assert puzzle.time_until_unlock() == dt.timedelta(0)
    assert puzzle.is_unlocked() is True


@pytest.mark.integration
def test_the_sites_own_reply_stays_authoritative_when_our_clock_says_open(
    puzzle_at, fake_advent
) -> None:
    puzzle = puzzle_at(AFTER)
    fake_advent.lock(year=YEAR, day=DAY)  # the site disagrees with our clock
    requests_before = len(fake_advent.requests)

    with pytest.raises(PuzzleLockedError):
        puzzle.input_data  # noqa: B018  # the property is the call

    assert len(fake_advent.requests) == requests_before + 1
