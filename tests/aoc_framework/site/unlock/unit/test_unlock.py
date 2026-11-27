"""Unit tests for the opening moment of a puzzle and the guard (FR-005, FR-006)."""

import datetime as dt

import pytest
from hypothesis import given
from hypothesis import strategies as st

from aoc_framework.cache.errors import InvalidPuzzleDateError
from aoc_framework.site.errors import PuzzleNotUnlockedError
from aoc_framework.site.unlock import (
    is_unlocked,
    opening_moment,
    require_unlocked,
    time_until_unlock,
)

UTC = dt.UTC
YEAR = 2025
DAY = 3
OPENING = dt.datetime(YEAR, 12, DAY, 5, 0, tzinfo=UTC)  # midnight in New York (UTC-5)


@pytest.mark.unit
@pytest.mark.parametrize(
    ("year", "day", "utc"),
    [
        (2025, 1, dt.datetime(2025, 12, 1, 5, 0, tzinfo=UTC)),
        (2024, 25, dt.datetime(2024, 12, 25, 5, 0, tzinfo=UTC)),
        (2015, 13, dt.datetime(2015, 12, 13, 5, 0, tzinfo=UTC)),
    ],
)
def test_a_puzzle_opens_at_midnight_new_york_time_of_its_december_day(
    year: int, day: int, utc: dt.datetime
) -> None:
    moment = opening_moment(year=year, day=day)

    assert moment == utc
    assert moment.tzinfo is not None
    assert (moment.month, moment.day, moment.hour) == (12, day, 0)


@pytest.mark.unit
def test_the_remaining_time_is_the_exact_difference() -> None:
    now = OPENING - dt.timedelta(days=1, hours=1, seconds=1)

    remaining = time_until_unlock(year=YEAR, day=DAY, now=now)

    assert remaining == dt.timedelta(days=1, hours=1, seconds=1)


@pytest.mark.unit
def test_the_exact_opening_instant_counts_as_open() -> None:
    before = OPENING - dt.timedelta(seconds=1)

    assert not is_unlocked(year=YEAR, day=DAY, now=before)
    assert time_until_unlock(year=YEAR, day=DAY, now=before) == dt.timedelta(seconds=1)
    assert is_unlocked(year=YEAR, day=DAY, now=OPENING)
    assert time_until_unlock(year=YEAR, day=DAY, now=OPENING) == dt.timedelta(0)


@pytest.mark.unit
def test_a_long_open_puzzle_has_nothing_remaining() -> None:
    later = OPENING + dt.timedelta(days=400)

    assert time_until_unlock(year=YEAR, day=DAY, now=later) == dt.timedelta(0)
    assert is_unlocked(year=YEAR, day=DAY, now=later)


@pytest.mark.unit
def test_require_unlocked_names_the_puzzle_and_the_remaining_time() -> None:
    now = OPENING - dt.timedelta(hours=2, minutes=5)

    with pytest.raises(PuzzleNotUnlockedError) as caught:
        require_unlocked(year=YEAR, day=DAY, now=now)

    assert (caught.value.year, caught.value.day) == (YEAR, DAY)
    assert caught.value.remaining == dt.timedelta(hours=2, minutes=5)
    assert "2 h 05 min 00 s" in str(caught.value)


@pytest.mark.unit
def test_require_unlocked_is_silent_for_an_open_puzzle() -> None:
    assert require_unlocked(year=YEAR, day=DAY, now=OPENING) is None


@pytest.mark.unit
def test_by_default_now_is_the_current_time(time_machine) -> None:
    time_machine.move_to(OPENING - dt.timedelta(minutes=30), tick=False)

    assert time_until_unlock(year=YEAR, day=DAY) == dt.timedelta(minutes=30)
    assert not is_unlocked(year=YEAR, day=DAY)

    time_machine.move_to(OPENING, tick=False)

    assert is_unlocked(year=YEAR, day=DAY)


@pytest.mark.unit
def test_a_moment_given_in_another_zone_is_compared_as_the_same_instant() -> None:
    new_york = OPENING.astimezone(dt.timezone(dt.timedelta(hours=-5)))
    tokyo = (OPENING - dt.timedelta(seconds=1)).astimezone(
        dt.timezone(dt.timedelta(hours=9))
    )

    assert is_unlocked(year=YEAR, day=DAY, now=new_york)
    assert not is_unlocked(year=YEAR, day=DAY, now=tokyo)


@pytest.mark.unit
def test_a_naive_now_is_refused() -> None:
    with pytest.raises(ValueError, match="timezone"):
        time_until_unlock(year=YEAR, day=DAY, now=dt.datetime(2025, 12, 1, 0, 0))  # noqa: DTZ001


@pytest.mark.unit
@pytest.mark.parametrize("year", [2014, 0, -1, True, "2025", None, 2025.0])
def test_an_invalid_year_is_refused_before_anything_else(year: object) -> None:
    with pytest.raises(InvalidPuzzleDateError) as caught:
        time_until_unlock(year=year, day=99)  # type: ignore[arg-type]

    assert "year" in str(caught.value)


@pytest.mark.unit
@pytest.mark.parametrize("day", [0, 26, -1, True, False, "3", None])
def test_an_invalid_day_is_refused(day: object) -> None:
    for function in (opening_moment, is_unlocked, require_unlocked):
        with pytest.raises(InvalidPuzzleDateError) as caught:
            function(year=YEAR, day=day)  # type: ignore[arg-type]

        assert "day" in str(caught.value)


@pytest.mark.unit
@given(
    offset=st.integers(min_value=-10_000_000, max_value=10_000_000),
    day=st.integers(min_value=1, max_value=25),
)
def test_the_remaining_time_is_never_negative_and_matches_is_unlocked(
    offset: int, day: int
) -> None:
    now = opening_moment(year=YEAR, day=day) + dt.timedelta(seconds=offset)

    remaining = time_until_unlock(year=YEAR, day=day, now=now)

    assert remaining >= dt.timedelta(0)
    assert is_unlocked(year=YEAR, day=day, now=now) == (remaining == dt.timedelta(0))
    assert (remaining == dt.timedelta(0)) == (offset >= 0)
