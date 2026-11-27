"""Shared steps and fixtures for the puzzle-level BDD scenarios."""

from collections.abc import Callable  # noqa: TC003  # pytest-bdd reads annotations
from pathlib import Path  # noqa: TC003  # pytest-bdd reads annotations at run time

import pytest
from pytest_bdd import given, parsers

from aoc_framework.users.registry import add_user, get_user


@pytest.fixture
def people(account_a, account_b) -> dict[str, object]:
    """Map the scenario names to the made-up accounts."""
    return {account_a.name: account_a, account_b.name: account_b}


@pytest.fixture
def users() -> dict[str, object]:
    """Hold the registered users of the scenario by name."""
    return {}


@pytest.fixture
def results() -> dict[str, object]:
    """Hold values and errors produced by the scenario's When steps."""
    return {}


@pytest.fixture
def listing() -> Callable[[Path], list[str]]:
    """Return a function listing every file under a folder as sorted relative paths."""

    def lister(root: Path) -> list[str]:
        return sorted(
            p.relative_to(root).as_posix() for p in root.rglob("*") if p.is_file()
        )

    return lister


@given(parsers.parse("the fake site knows {first} and {second}"))
def the_site_knows(fake_advent, people, first: str, second: str) -> None:
    fake_advent.register(people[first], people[second])


@given(parsers.parse("{name} is a registered user"))
def a_registered_user(
    configured_data_dir, fake_advent, people, users, name: str
) -> None:
    add_user(name=name, token=people[name].token)
    users[name] = get_user(name=name, owner_of=fake_advent.owner_of)
