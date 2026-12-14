"""Registered users and open puzzles built on the fake site."""

from __future__ import annotations

# Standard libraries
from typing import TYPE_CHECKING

# Third-party packages
import pytest

# Local application
from aoc_framework.users.models import AocUser
from aoc_framework.users.store import AccountStore

if TYPE_CHECKING:
    from collections.abc import Callable
    from pathlib import Path

    from aoc_framework.users._aocd import Puzzle
    from tests.support.fake_site import FakeAccount, FakeAdvent


__all__ = ["make_user", "open_puzzle"]


@pytest.fixture
def make_user(
    configured_data_dir: Path, fake_advent: FakeAdvent
) -> Callable[..., AocUser]:
    """Return a builder of users over a real account store and the fake site."""

    def build(account: FakeAccount, *, directory: Path | None = None) -> AocUser:
        fake_advent.register(account)
        accounts = AccountStore(directory=directory or configured_data_dir)
        return AocUser(
            name=account.name,
            token=account.token,
            accounts=accounts,
            owner_of=fake_advent.owner_of,
        )

    return build


@pytest.fixture
def open_puzzle(
    make_user: Callable[..., AocUser], account_a: FakeAccount
) -> Callable[..., Puzzle]:
    """Return a function that builds a puzzle of the first account on the fake site."""

    def build(*, year: int = 2016, day: int = 6) -> Puzzle:
        return make_user(account_a).puzzle(year=year, day=day)

    return build
