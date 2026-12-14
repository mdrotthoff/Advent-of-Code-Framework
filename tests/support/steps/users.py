"""Shared steps of the user scenarios."""

# Standard libraries
from collections.abc import Callable
from pathlib import Path
from typing import Any

# Third-party packages
from pytest_bdd import given, parsers, then, when

# Local application
from aoc_framework.users.registry import add_user, get_user
from tests.support.fake_owner import (
    OwnerFake,
)


@given("an empty workspace")
def an_empty_workspace(configured_data_dir: Path) -> Path:
    """Use a clean, configured ``aoc-data`` folder.

    The annotations are real run-time imports: pytest-bdd evaluates them.
    """
    return configured_data_dir


@given(parsers.parse('a registered user "{name}" with token "{token}"'))
def a_registered_user_with_token(
    configured_data_dir: Path, name: str, token: str
) -> None:
    """Register a user with a made-up token (no network)."""
    assert configured_data_dir.is_dir()
    add_user(name=name, token=token)


@given(parsers.parse('a registered user "{name}" without a token'))
def a_registered_user_without_token(configured_data_dir: Path, name: str) -> None:
    """Register a user that has no token yet."""
    assert configured_data_dir.is_dir()
    add_user(name=name)


@then(parsers.parse('it fails with a message containing "{text}"'))
def it_fails_with_a_message_containing(context: dict[str, Any], text: str) -> None:
    """Check the captured refusal mentions ``text``."""
    error = context.get("error")
    assert isinstance(error, Exception), "the action did not fail"
    assert text in str(error)


@then(parsers.parse('the message does not contain "{text}"'))
def the_message_does_not_contain(context: dict[str, Any], text: str) -> None:
    """Check the captured refusal does not mention ``text``."""
    assert text not in str(context.get("error"))


@given("Advent of Code reports that token as expired")
def advent_of_code_reports_that_token_as_expired(fake_owner_of: OwnerFake) -> None:
    """Nothing to do: a token the fake owner lookup does not know is dead."""
    assert fake_owner_of.owners == {}


@when(parsers.parse('an operation for "{name}" is attempted'))
def an_operation_is_attempted(
    capture: Callable[[Callable[[], object]], None], fake_owner_of: OwnerFake, name: str
) -> None:
    """Build the user's first puzzle, which needs a live token."""
    capture(
        lambda: get_user(name=name, owner_of=fake_owner_of).puzzle(year=2025, day=1)
    )
