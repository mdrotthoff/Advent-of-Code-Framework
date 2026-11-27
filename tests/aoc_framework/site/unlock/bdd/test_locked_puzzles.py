"""BDD: a puzzle that has not opened is never requested (US4; FR-005, FR-006)."""

import datetime as dt

import pytest
from pytest_bdd import parsers, scenarios, then, when

from aoc_framework.cache.errors import InvalidPuzzleDateError
from aoc_framework.site.errors import PuzzleNotUnlockedError, format_remaining
from aoc_framework.site.unlock import opening_moment

pytestmark = pytest.mark.bdd

scenarios("features/locked_puzzles.feature")


def attempt(results: dict, key: str, call) -> None:
    """Run ``call`` and keep its value or its error under ``key``."""
    try:
        results[key] = call()
    except Exception as error:  # noqa: BLE001  # the scenario inspects the error
        results.setdefault("errors", []).append(error)


@when(
    parsers.parse(
        "casey asks for the input, the page and a submission of {year:d} day {day:d}"
    )
)
def ask_for_everything(users, fake_advent, results, year: int, day: int) -> None:
    puzzle = users["casey"].puzzle(year=year, day=day)
    results["before"] = len(fake_advent.requests)
    attempt(results, "input", lambda: puzzle.input_data)
    attempt(results, "page", lambda: puzzle.title)
    attempt(results, "submission", lambda: puzzle.submit_answer(part="a", value="1"))


@when(parsers.parse("casey asks for the input of {year:d} day {day:d}"))
def ask_for_the_input(users, fake_advent, results, year: int, day: int) -> None:
    puzzle = users["casey"].puzzle(year=year, day=day)
    results["before"] = len(fake_advent.requests)
    attempt(results, "input", lambda: puzzle.input_data)


@when(parsers.parse("casey asks how long until {year:d} day {day:d} opens"))
def ask_how_long(users, results, year: int, day: int) -> None:
    puzzle = users["casey"].puzzle(year=year, day=day)
    results["remaining"] = puzzle.time_until_unlock()
    results["open"] = puzzle.is_unlocked()


@when(parsers.parse("the opening time of year {year:d} day {day:d} is asked"))
def ask_opening_time(results, year: int, day: int) -> None:
    attempt(results, "opening", lambda: opening_moment(year=year, day=day))


@then("no request reached the site")
def no_request(fake_advent, results) -> None:
    assert len(fake_advent.requests) == results["before"]


@then("a request reached the site")
def a_request(fake_advent, results) -> None:
    assert len(fake_advent.requests) > results["before"]


@then(
    parsers.parse('every error names {year:d} day {day:d} and the time left "{text}"')
)
def errors_name_the_time(results, year: int, day: int, text: str) -> None:
    errors = results["errors"]
    assert len(errors) == 3
    for error in errors:
        assert isinstance(error, PuzzleNotUnlockedError)
        assert (error.year, error.day) == (year, day)
        assert text in str(error)


@then("casey got the input")
def got_the_input(people, results) -> None:
    assert results["input"] == people["casey"].input_for(year=2025, day=3)


@then(parsers.parse('the answer is "{text}"'))
def answer_is_text(results, text: str) -> None:
    assert format_remaining(remaining=results["remaining"]) == text


@then("the answer is zero")
def answer_is_zero(results) -> None:
    assert results["remaining"] == dt.timedelta(0)


@then("the puzzle counts as open")
def counts_as_open(results) -> None:
    assert results["open"] is True


@then("it is refused as an invalid year")
def refused_year(results) -> None:
    (error,) = results["errors"]
    assert isinstance(error, InvalidPuzzleDateError)
    assert "year" in str(error)
