"""Shared steps that set up the fake site and register its users."""

from pathlib import Path

from pytest_bdd import given, parsers
from tests.support.fake_site import (
    FakeAccount,
    FakeAdvent,
)

from aoc_framework.users.models import AocUser
from aoc_framework.users.registry import add_user, get_user


@given(parsers.parse("the fake site knows {first} and {second}"))
def the_site_knows(
    fake_advent: FakeAdvent, people: dict[str, FakeAccount], first: str, second: str
) -> None:
    """Register two scenario accounts on the fake site."""
    fake_advent.register(people[first], people[second])


@given(parsers.parse("{name} is a registered user"))
def a_registered_user(
    configured_data_dir: Path,  # the data folder must exist first
    fake_advent: FakeAdvent,
    people: dict[str, FakeAccount],
    users: dict[str, AocUser],
    name: str,
) -> None:
    """Store the made-up token of a scenario account and open its user."""
    add_user(name=name, token=people[name].token)
    users[name] = get_user(name=name, owner_of=fake_advent.owner_of)
