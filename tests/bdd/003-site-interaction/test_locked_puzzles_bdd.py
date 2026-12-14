"""BDD: a puzzle that has not opened is never requested (US4; FR-005, FR-006)."""

# Standard libraries
import datetime as dt
from collections.abc import Callable  # pytest-bdd reads annotations at run time
from typing import Any

# Third-party packages
import pytest
from pytest_bdd import parsers, scenarios, then, when

# Local application
from aoc_framework.cache.errors import InvalidPuzzleDateError
from aoc_framework.site.errors import PuzzleNotUnlockedError, format_remaining
from aoc_framework.site.unlock import opening_moment
from aoc_framework.users.models import (
    AocUser,  # pytest-bdd reads annotations at run time
)
from tests.support.fake_site import (  # pytest-bdd reads annotations at run time
    FakeAccount,
    FakeAdvent,
)

pytestmark = pytest.mark.bdd

scenarios("locked_puzzles.feature")


def attempt(results: dict, key: str, call: Callable[[], object]) -> None:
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
def ask_for_everything(
    users: dict[str, AocUser],
    fake_advent: FakeAdvent,
    results: dict[str, Any],
    year: int,
    day: int,
) -> None:
    """When casey asks for input, page and submission of <year> day <day>."""
    puzzle = users["casey"].puzzle(year=year, day=day)
    results["before"] = len(fake_advent.requests)
    attempt(results, "input", lambda: puzzle.input_data)
    attempt(results, "page", lambda: puzzle.title)
    attempt(results, "submission", lambda: puzzle.submit_answer(part="a", value="1"))  # pyrefly: ignore[missing-attribute]  # puzzle() is typed as aocd's Puzzle; the object is the cached subclass


@when(parsers.parse("casey asks for the input of {year:d} day {day:d}"))
def ask_for_the_input(
    users: dict[str, AocUser],
    fake_advent: FakeAdvent,
    results: dict[str, Any],
    year: int,
    day: int,
) -> None:
    """When casey asks for the input of <year> day <day>."""
    puzzle = users["casey"].puzzle(year=year, day=day)
    results["before"] = len(fake_advent.requests)
    attempt(results, "input", lambda: puzzle.input_data)


@when(parsers.parse("casey asks how long until {year:d} day {day:d} opens"))
def ask_how_long(
    users: dict[str, AocUser], results: dict[str, Any], year: int, day: int
) -> None:
    """When casey asks how long until <year> day <day> opens."""
    puzzle = users["casey"].puzzle(year=year, day=day)
    results["remaining"] = puzzle.time_until_unlock()  # pyrefly: ignore[missing-attribute]  # puzzle() is typed as aocd's Puzzle; the object is the cached subclass
    results["open"] = puzzle.is_unlocked()  # pyrefly: ignore[missing-attribute]  # puzzle() is typed as aocd's Puzzle; the object is the cached subclass


@when(parsers.parse("the opening time of year {year:d} day {day:d} is asked"))
def ask_opening_time(results: dict[str, Any], year: int, day: int) -> None:
    """When the opening time of year <year> day <day> is asked."""
    attempt(results, "opening", lambda: opening_moment(year=year, day=day))


@then("no request reached the site")
def no_request(fake_advent: FakeAdvent, results: dict[str, Any]) -> None:
    """Then no request reached the site."""
    assert len(fake_advent.requests) == results["before"]


@then("a request reached the site")
def a_request(fake_advent: FakeAdvent, results: dict[str, Any]) -> None:
    """Then a request reached the site."""
    assert len(fake_advent.requests) > results["before"]


@then(
    parsers.parse('every error names {year:d} day {day:d} and the time left "{text}"')
)
def errors_name_the_time(
    results: dict[str, Any], year: int, day: int, text: str
) -> None:
    """Then every error names <year> day <day> and the time left "<text>"."""
    errors = results["errors"]
    assert len(errors) == 3
    for error in errors:
        assert isinstance(error, PuzzleNotUnlockedError)
        assert (error.year, error.day) == (year, day)
        assert text in str(error)


@then("casey got the input")
def got_the_input(people: dict[str, FakeAccount], results: dict[str, Any]) -> None:
    """Then casey got the input."""
    assert results["input"] == people["casey"].input_for(year=2025, day=3)


@then(parsers.parse('the answer is "{text}"'))
def answer_is_text(results: dict[str, Any], text: str) -> None:
    """Then the answer is "<text>"."""
    assert format_remaining(remaining=results["remaining"]) == text


@then("the answer is zero")
def answer_is_zero(results: dict[str, Any]) -> None:
    """Then the answer is zero."""
    assert results["remaining"] == dt.timedelta(0)


@then("the puzzle counts as open")
def counts_as_open(results: dict[str, Any]) -> None:
    """Then the puzzle counts as open."""
    assert results["open"] is True


@then("it is refused as an invalid year")
def refused_year(results: dict[str, Any]) -> None:
    """Then it is refused as an invalid year."""
    (error,) = results["errors"]
    assert isinstance(error, InvalidPuzzleDateError)
    assert "year" in str(error)
