"""BDD: cache errors give cause and fix and never show a token (FR-016..FR-018)."""

# Standard libraries
# None

# Third-party packages
import pytest
from pytest_bdd import parsers, scenarios, then, when

# Local application
from aoc_framework.cache.errors import (
    CacheDirectoryError,
    CacheError,
    InitialPageUnavailableError,
    InvalidAccountIdError,
    InvalidPuzzleDateError,
    PageNotRecognisedError,
)

pytestmark = pytest.mark.bdd

scenarios("error_messages.feature")

TOKEN_LIKE = "c4c4c4c4c4c4c4c4c4c4c4c4c4c4c4c4c4c4"


@pytest.fixture
def raised() -> dict[str, CacheError]:
    """Hold the error built by the scenario."""
    return {}


def message(raised: dict[str, CacheError]) -> str:
    """Return the message of the scenario's error."""
    return str(raised["error"])


@when(
    parsers.parse("a puzzle {field} of {value} is rejected"),
)
def a_date_is_rejected(raised: dict[str, CacheError], field: str, value: str) -> None:
    """When a puzzle <field> of <value> is rejected."""
    parsed: object = True if value == "True" else int(value)
    raised["error"] = InvalidPuzzleDateError(field=field, value=parsed)


@when("an account id that looks like a token is rejected")
def a_token_like_id(raised: dict[str, CacheError]) -> None:
    """When an account id that looks like a token is rejected."""
    raised["error"] = InvalidAccountIdError(account_id=TOKEN_LIKE)


@when(parsers.parse('the cache folder "{folder}" cannot be created because "{reason}"'))
def a_folder_fails(raised: dict[str, CacheError], folder: str, reason: str) -> None:
    """When the cache folder "<folder>" cannot be created because "<reason>"."""
    raised["error"] = CacheDirectoryError(folder=folder, reason=reason)


@when(parsers.parse("a page of {year:d} day {day:d} cannot be read"))
def a_page_is_unreadable(raised: dict[str, CacheError], year: int, day: int) -> None:
    """When a page of <year> day <day> cannot be read."""
    raised["error"] = PageNotRecognisedError(year=year, day=day)


@when(parsers.parse("the initial page of {year:d} day {day:d} cannot be refreshed"))
def a_refresh_is_refused(raised: dict[str, CacheError], year: int, day: int) -> None:
    """When the initial page of <year> day <day> cannot be refreshed."""
    raised["error"] = InitialPageUnavailableError(year=year, day=day)


@when(parsers.parse('the error "{kind}" is built with the token-like text "{text}"'))
def built_with_a_token(raised: dict[str, CacheError], kind: str, text: str) -> None:
    """When the error "<kind>" is built with the token-like text "<text>"."""
    if kind == "account id":
        raised["error"] = InvalidAccountIdError(account_id=text)
    else:
        raised["error"] = InvalidPuzzleDateError(field="year", value=text)


@then(parsers.parse("the message says it is an invalid {field}"))
def says_invalid(raised: dict[str, CacheError], field: str) -> None:
    """Then the message says it is an invalid <field>."""
    assert f"Invalid {field}" in message(raised)


@then("the message tells the owner to pass an integer in range")
def says_pass_integer(raised: dict[str, CacheError]) -> None:
    """Then the message tells the owner to pass an integer in range."""
    assert "Pass an integer" in message(raised)


@then("the message does not contain the whole value")
def not_whole(raised: dict[str, CacheError]) -> None:
    """Then the message does not contain the whole value."""
    assert TOKEN_LIKE not in message(raised)
    assert TOKEN_LIKE not in repr(raised["error"])


@then("the message says an account id is digits only")
def says_digits(raised: dict[str, CacheError]) -> None:
    """Then the message says an account id is digits only."""
    assert "digits only" in message(raised)


@then(parsers.parse('the message names the folder and "{reason}"'))
def names_folder(raised: dict[str, CacheError], reason: str) -> None:
    """Then the message names the folder and "<reason>"."""
    assert "/data/1111111/2025" in message(raised)
    assert reason in message(raised)


@then("the message says nothing was changed and what to check")
def says_nothing_changed(raised: dict[str, CacheError]) -> None:
    """Then the message says nothing was changed and what to check."""
    text = message(raised)
    assert "nothing was changed" in text
    assert "Check that" in text


@then(parsers.parse('the message names "{year}" and "{day}"'))
def names_puzzle(raised: dict[str, CacheError], year: str, day: str) -> None:
    """Then the message names "<year>" and "<day>"."""
    assert year in message(raised)
    assert day in message(raised)


@then("the message quotes no page text")
def quotes_nothing(raised: dict[str, CacheError]) -> None:
    """Then the message quotes no page text."""
    assert "<" not in message(raised)
    assert "nothing was cached from it" in message(raised)


@then("the message says part one was already solved")
def says_solved(raised: dict[str, CacheError]) -> None:
    """Then the message says part one was already solved."""
    assert "already solved part one" in message(raised)


@then("the message says the shared page was not changed")
def says_shared_unchanged(raised: dict[str, CacheError]) -> None:
    """Then the message says the shared page was not changed."""
    assert "shared page was not changed" in message(raised)
