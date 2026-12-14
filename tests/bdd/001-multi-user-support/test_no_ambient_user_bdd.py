"""BDD: no default or ambient user is reachable (US1-3, FR-002, FR-018)."""

# Standard libraries
from collections.abc import Callable  # pytest-bdd reads annotations at run time
from typing import Any

# Third-party packages
import pytest
from pytest_bdd import given, parsers, scenarios, then, when

# Local application
from aoc_framework.users import _aocd
from aoc_framework.users.registry import get_user
from tests.support.fake_owner import (
    OwnerFake,  # pytest-bdd reads annotations at run time
)

pytestmark = pytest.mark.bdd

scenarios("no_ambient_user.feature")


@given("a session value is set in the environment")
def a_session_value_is_set(monkeypatch: pytest.MonkeyPatch) -> None:
    """Given a session value is set in the environment."""
    monkeypatch.setenv("AOC_SESSION", "ambient-session-value")


@given(parsers.parse('the site knows that token as account "{owner}"'))
def the_site_knows_that_token(fake_owner_of: OwnerFake, owner: str) -> None:
    """Given the site knows that token as account "<owner>"."""
    fake_owner_of.owners["0123456789abcdef"] = owner


@given("the default user is being watched", target_fixture="default_user_calls")
def the_default_user_is_being_watched(monkeypatch: pytest.MonkeyPatch) -> list[str]:
    """Given the default user is being watched."""
    calls: list[str] = []
    monkeypatch.setattr("aocd.models.default_user", lambda: calls.append("called"))
    return calls


@when("the names the gateway exports are listed", target_fixture="exported")
def the_names_are_listed() -> set[str]:
    """When the names the gateway exports are listed."""
    return {name for name in vars(_aocd) if not name.startswith("_")}


@when("an operation is attempted without naming a user")
def an_operation_without_a_name(
    capture: Callable[[Callable[[], object]], None],
) -> None:
    """When an operation is attempted without naming a user."""
    capture(lambda: get_user(name=""))


@when(parsers.parse('the puzzle of user "{name}" is built'))
def the_puzzle_is_built(
    capture: Callable[[Callable[[], object]], None], fake_owner_of: OwnerFake, name: str
) -> None:
    """When the puzzle of user "<name>" is built."""
    capture(
        lambda: get_user(name=name, owner_of=fake_owner_of).puzzle(year=2025, day=1)
    )


@then("the default user is not among them")
def the_default_user_is_not_among_them(exported: set[str]) -> None:
    """Then the default user is not among them."""
    assert "default_user" not in exported


@then("the default user was never asked for")
def the_default_user_was_never_asked_for(
    context: dict[str, Any], default_user_calls: list[str]
) -> None:
    """Then the default user was never asked for."""
    assert "error" not in context
    assert default_user_calls == []
