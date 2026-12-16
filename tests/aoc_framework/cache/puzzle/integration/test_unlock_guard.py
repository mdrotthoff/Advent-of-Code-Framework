"""Integration tests: a puzzle that has not opened is never requested (FR-005)."""

from __future__ import annotations

# Standard libraries
import datetime as dt
from typing import TYPE_CHECKING

# Third-party packages
import pytest
from aocd.exceptions import PuzzleLockedError

# Local application
from aoc_framework.site.errors import PuzzleNotUnlockedError

if TYPE_CHECKING:
    from collections.abc import Callable
    from pathlib import Path

    from time_machine import TimeMachineFixture

    from aoc_framework.cache import CachedPuzzle
    from aoc_framework.users.models import AocUser
    from tests.support.fake_site import FakeAccount, FakeAdvent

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
def puzzle_at(
    make_user: Callable[..., AocUser],
    account_a: FakeAccount,
    time_machine: TimeMachineFixture,
) -> Callable[[dt.datetime], CachedPuzzle]:
    """Return a function that builds the test puzzle with the clock at a moment."""

    def build(moment: dt.datetime) -> CachedPuzzle:
        time_machine.move_to(moment, tick=False)
        return make_user(account_a).puzzle(year=YEAR, day=DAY)  # pyrefly: ignore[bad-return]  # puzzle() is typed as aocd's Puzzle; the object is the cached subclass

    return build


@pytest.mark.integration
@pytest.mark.parametrize("operation", sorted(OPERATIONS))
def test_a_locked_puzzle_costs_no_request_and_leaves_no_file(
    puzzle_at: Callable[[dt.datetime], CachedPuzzle],
    fake_advent: FakeAdvent,
    files_under: Callable[[Path], list[Path]],
    configured_data_dir: Path,
    operation: str,
) -> None:
    """Show that a locked puzzle costs no request and leaves no file."""
    # Arrange
    puzzle = puzzle_at(BEFORE)
    requests_before = len(fake_advent.requests)
    files_before = files_under(configured_data_dir)

    # Act / Assert
    with pytest.raises(PuzzleNotUnlockedError) as caught:
        OPERATIONS[operation](puzzle)

    assert caught.value.remaining == dt.timedelta(hours=1, minutes=30)
    assert (caught.value.year, caught.value.day) == (YEAR, DAY)
    assert "1 h 30 min 00 s" in str(caught.value)
    assert len(fake_advent.requests) == requests_before
    assert files_under(configured_data_dir) == files_before


@pytest.mark.integration
def test_a_cached_input_and_a_cached_page_still_work_offline_while_locked(
    make_user: Callable[..., AocUser],
    account_a: FakeAccount,
    fake_advent: FakeAdvent,
    time_machine: TimeMachineFixture,
) -> None:
    """Show that cached input and page still work offline while locked."""
    # Arrange
    time_machine.move_to(AFTER, tick=False)
    user = make_user(account_a)
    first = user.puzzle(year=YEAR, day=DAY)
    data, title = first.input_data, first.title
    requests_after_fetch = len(fake_advent.requests)

    time_machine.move_to(BEFORE, tick=False)  # a clock set back must not hide the cache

    # Act
    again = user.puzzle(year=YEAR, day=DAY)

    # Assert
    assert (again.input_data, again.title) == (data, title)
    assert len(fake_advent.requests) == requests_after_fetch


@pytest.mark.integration
@pytest.mark.parametrize("operation", ["input_data", "title", "refresh_initial_page"])
def test_after_the_opening_moment_the_same_calls_make_requests(
    puzzle_at: Callable[[dt.datetime], CachedPuzzle],
    fake_advent: FakeAdvent,
    operation: str,
) -> None:
    """Show that after the opening moment the same calls make requests."""
    # the exact opening instant counts as open

    # Arrange
    puzzle = puzzle_at(OPENING)
    requests_before = len(fake_advent.requests)

    # Act
    OPERATIONS[operation](puzzle)

    # Assert
    assert len(fake_advent.requests) > requests_before


@pytest.mark.integration
def test_the_remaining_time_and_the_open_flag_agree(
    puzzle_at: Callable[[dt.datetime], CachedPuzzle], time_machine: TimeMachineFixture
) -> None:
    """Show that the remaining time and the open flag agree."""
    # Arrange
    puzzle = puzzle_at(BEFORE)

    # Act / Assert
    assert puzzle.time_until_unlock() == dt.timedelta(hours=1, minutes=30)
    assert puzzle.is_unlocked() is False

    time_machine.move_to(OPENING, tick=False)

    assert puzzle.time_until_unlock() == dt.timedelta(0)
    assert puzzle.is_unlocked() is True


@pytest.mark.integration
def test_the_sites_own_reply_stays_authoritative_when_our_clock_says_open(
    puzzle_at: Callable[[dt.datetime], CachedPuzzle], fake_advent: FakeAdvent
) -> None:
    """Show that the reply of the site stays authoritative when our clock says open."""
    # Arrange
    puzzle = puzzle_at(AFTER)
    fake_advent.lock(year=YEAR, day=DAY)  # the site disagrees with our clock
    requests_before = len(fake_advent.requests)

    # Act / Assert
    with pytest.raises(PuzzleLockedError):
        puzzle.input_data  # the property is the call

    assert len(fake_advent.requests) == requests_before + 1
