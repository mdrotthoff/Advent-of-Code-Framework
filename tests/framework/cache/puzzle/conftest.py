"""Fixtures for the ``CachedPuzzle`` tests: users and puzzles over the fake site."""

from typing import TYPE_CHECKING

import pytest

from framework.cache.layout import CacheLayout
from framework.cache.puzzle import CachedPuzzle
from framework.users._aocd import User
from framework.users.models import AocUser, _prime_user_memo
from framework.users.store import AccountStore

if TYPE_CHECKING:
    from collections.abc import Callable
    from pathlib import Path


@pytest.fixture
def make_user(configured_data_dir: Path, fake_advent) -> Callable[..., AocUser]:
    """Return a builder of users over a real account store and the fake site."""

    def build(account, *, directory: Path | None = None) -> AocUser:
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
def build_puzzle(configured_data_dir: Path) -> Callable[..., CachedPuzzle]:
    """Return a builder of ``CachedPuzzle`` objects that never touches the network.

    The user memo is primed with the account id, as ``AocUser.puzzle`` does, so aocd
    never asks the site who owns the token.
    """

    def build(account, *, year: int = 2025, day: int = 1, root: Path | None = None):
        _prime_user_memo(token=account.token, account_id=account.account_id)
        layout = CacheLayout(
            root=root or configured_data_dir, account_id=account.account_id
        )
        return CachedPuzzle(
            year=year, day=day, user=User(token=account.token), layout=layout
        )

    return build
