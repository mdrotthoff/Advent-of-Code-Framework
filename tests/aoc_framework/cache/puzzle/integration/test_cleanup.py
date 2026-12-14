"""Integration tests: nothing expires; users and their data are removed cleanly."""

from __future__ import annotations

# Standard libraries
from typing import TYPE_CHECKING

# Third-party packages
import pytest
import time_machine
from aocd.models import User

# Local application
from aoc_framework.users.registry import add_user, get_user, remove_user

if TYPE_CHECKING:
    from pathlib import Path

    from aoc_framework.users.models import AocUser
    from tests.support.fake_site import FakeAccount, FakeAdvent

YEAR = 2016
DAY = 6
YEAR_ARGS = {"year": YEAR, "day": DAY}
FEATURE_ONE_FILES = {"accounts.json", "tokens.json", "users.json", ".tokens.lock"}


def snapshot(root: Path) -> dict[str, tuple[bytes, int]]:
    """Return every file under ``root`` with its bytes and modification time."""
    return {
        str(path.relative_to(root)): (path.read_bytes(), path.stat().st_mtime_ns)
        for path in sorted(root.rglob("*"))
        if path.is_file()
    }


def cache_everything(*users: AocUser, fake_advent: FakeAdvent) -> None:
    """Fetch input, page, answers and examples for each user."""
    for user in users:
        puzzle = user.puzzle(**YEAR_ARGS)
        puzzle.input_data  # noqa: B018
        puzzle.examples  # noqa: B018
    assert fake_advent.count("GET", f"/{YEAR}/day/{DAY}/input") == len(users)


@pytest.fixture
def two_users(
    configured_data_dir: Path,
    fake_advent: FakeAdvent,
    account_a: FakeAccount,
    account_b: FakeAccount,
) -> list[AocUser]:
    """Register both accounts as users and cache a puzzle for each."""
    assert configured_data_dir.is_dir()
    fake_advent.register(account_a, account_b)
    add_user(name=account_a.name, token=account_a.token)
    add_user(name=account_b.name, token=account_b.token)
    users = [
        get_user(name=account.name, owner_of=fake_advent.owner_of)
        for account in (account_a, account_b)
    ]
    cache_everything(*users, fake_advent=fake_advent)
    return users


@pytest.mark.integration
def test_years_pass_and_nothing_is_requested_or_changed(
    two_users: list[AocUser], fake_advent: FakeAdvent, configured_data_dir: Path
) -> None:
    """Show that years pass and nothing is requested or changed."""
    # Arrange
    before = snapshot(configured_data_dir)
    requests = len(fake_advent.requests)

    # Act
    with time_machine.travel("2036-12-25", tick=False):
        for user in two_users:
            puzzle = user.puzzle(**YEAR_ARGS)
            puzzle.input_data  # noqa: B018
            puzzle.examples  # noqa: B018
            puzzle.title  # noqa: B018
            puzzle.easter_eggs  # noqa: B018

    # Assert
    assert snapshot(configured_data_dir) == before
    assert len(fake_advent.requests) == requests


@pytest.mark.integration
@pytest.mark.usefixtures("two_users")
def test_removing_a_user_with_data_removes_only_that_accounts_folders(
    account_a: FakeAccount, account_b: FakeAccount, configured_data_dir: Path
) -> None:
    """Show that removing a user with data removes only that account's folders."""
    # Arrange
    other_before = {
        name: value
        for name, value in snapshot(configured_data_dir).items()
        if name.startswith((account_b.account_id, "prose", "examples"))
    }

    # Act
    remove_user(name=account_a.name, purge_data=True)

    # Assert
    assert not (configured_data_dir / account_a.account_id).exists()
    after = snapshot(configured_data_dir)
    assert {
        name: value
        for name, value in after.items()
        if name.startswith((account_b.account_id, "prose", "examples"))
    } == other_before
    assert (configured_data_dir / "prose" / str(YEAR)).is_dir()
    assert (configured_data_dir / "examples" / str(YEAR)).is_dir()


@pytest.mark.integration
@pytest.mark.usefixtures("two_users")
def test_removing_a_user_without_data_leaves_everything_in_place(
    account_a: FakeAccount, configured_data_dir: Path
) -> None:
    """Show that removing a user without data leaves everything in place."""
    # Arrange
    data_before = {
        name: value
        for name, value in snapshot(configured_data_dir).items()
        if name.startswith(account_a.account_id)
    }

    # Act
    remove_user(name=account_a.name, purge_data=False)

    # Assert
    assert data_before
    assert {
        name: value
        for name, value in snapshot(configured_data_dir).items()
        if name.startswith(account_a.account_id)
    } == data_before


@pytest.mark.integration
@pytest.mark.usefixtures("two_users")
def test_statistics_are_never_cached(
    account_a: FakeAccount, fake_advent: FakeAdvent, configured_data_dir: Path
) -> None:
    """Show that statistics are never cached."""
    # Act
    User(token=account_a.token).get_stats(YEAR)

    # Assert
    assert fake_advent.count("GET", f"/{YEAR}/leaderboard/self") >= 1
    allowed_names = FEATURE_ONE_FILES
    for path in configured_data_dir.rglob("*"):
        if not path.is_file():
            continue
        relative = path.relative_to(configured_data_dir)
        in_layout = relative.parts[0] in {"prose", "examples"} or (
            len(relative.parts) == 3 and relative.parts[0].isdigit()
        )
        assert relative.name in allowed_names or in_layout, relative
