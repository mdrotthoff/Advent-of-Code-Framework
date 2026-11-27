"""BDD: no default or ambient user is reachable (US1-3, FR-002, FR-018)."""

import pytest
from pytest_bdd import given, parsers, scenarios, then, when

from aoc_framework.users import _aocd
from aoc_framework.users.registry import get_user

pytestmark = pytest.mark.bdd

scenarios("features/no_ambient_user.feature")


@given("a session value is set in the environment")
def a_session_value_is_set(monkeypatch) -> None:
    monkeypatch.setenv("AOC_SESSION", "ambient-session-value")


@given(parsers.parse('the site knows that token as account "{owner}"'))
def the_site_knows_that_token(fake_owner_of, owner: str) -> None:
    fake_owner_of.owners["0123456789abcdef"] = owner


@given("the default user is being watched", target_fixture="default_user_calls")
def the_default_user_is_being_watched(monkeypatch):
    calls: list[str] = []
    monkeypatch.setattr("aocd.models.default_user", lambda: calls.append("called"))
    return calls


@when("the names the gateway exports are listed", target_fixture="exported")
def the_names_are_listed():
    return {name for name in vars(_aocd) if not name.startswith("_")}


@when("an operation is attempted without naming a user")
def an_operation_without_a_name(capture) -> None:
    capture(lambda: get_user(name=""))


@when(parsers.parse('the puzzle of user "{name}" is built'))
def the_puzzle_is_built(capture, fake_owner_of, name: str) -> None:
    capture(
        lambda: get_user(name=name, owner_of=fake_owner_of).puzzle(year=2025, day=1)
    )


@then("the default user is not among them")
def the_default_user_is_not_among_them(exported) -> None:
    assert "default_user" not in exported


@then("the default user was never asked for")
def the_default_user_was_never_asked_for(context, default_user_calls) -> None:
    assert "error" not in context
    assert default_user_calls == []
