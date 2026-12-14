"""Fixtures for the page-cache tests: cache helpers over the shared fake site.

The made-up accounts, pages, and the fake Advent of Code live in
``tests/aoc_framework/conftest.py`` because the site tests use them too.
"""

from __future__ import annotations

# Standard libraries
from typing import TYPE_CHECKING

# Third-party packages
import pytest

# Local application
from aoc_framework.cache.layout import CacheLayout
from aoc_framework.cache.puzzle import CachedPuzzle
from aoc_framework.users._aocd import User
from aoc_framework.users.models import _prime_user_memo

if TYPE_CHECKING:
    from collections.abc import Callable, Iterable
    from pathlib import Path

    from tests.support.fake_site import FakeAccount


@pytest.fixture
def files_under() -> Callable[[Path], list[Path]]:
    """Return a function that lists every file below a folder, sorted."""

    def lister(root: Path) -> list[Path]:
        return sorted(path for path in root.rglob("*") if path.is_file())

    return lister


@pytest.fixture
def find_in_files(
    files_under: Callable[[Path], list[Path]],
) -> Callable[[Path, Iterable[str]], list[tuple[Path, str]]]:
    """Return a function that reports ``(file, needle)`` for each needle found."""

    def finder(root: Path, needles: Iterable[str]) -> list[tuple[Path, str]]:
        wanted = [(needle, needle.encode()) for needle in needles]
        hits = []
        for path in files_under(root):
            content = path.read_bytes()
            hits.extend((path, needle) for needle, raw in wanted if raw in content)
        return hits

    return finder


@pytest.fixture
def build_puzzle(configured_data_dir: Path) -> Callable[..., CachedPuzzle]:
    """Return a builder of ``CachedPuzzle`` objects that never touches the network.

    The user memo is primed with the account id, as ``AocUser.puzzle`` does, so aocd
    never asks the site who owns the token.
    """

    def build(
        account: FakeAccount,
        *,
        year: int = 2025,
        day: int = 1,
        root: Path | None = None,
        name: str | None = None,
    ) -> CachedPuzzle:
        _prime_user_memo(token=account.token, account_id=account.account_id)
        layout = CacheLayout(
            root=root or configured_data_dir, account_id=account.account_id
        )
        return CachedPuzzle(
            year=year,
            day=day,
            user=User(token=account.token),
            layout=layout,
            name=name,
        )

    return build
