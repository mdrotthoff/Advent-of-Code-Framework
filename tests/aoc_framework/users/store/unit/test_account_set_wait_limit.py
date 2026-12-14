"""Unit tests for ``AccountStore.set_wait_limit`` (FR-012, FR-025)."""

from __future__ import annotations

# Standard libraries
import json
from typing import TYPE_CHECKING

# Third-party packages
import pytest

# Local application
from aoc_framework.users.errors import AccountNotRecordedError, DamagedTokenFileError
from aoc_framework.users.store import AccountRecord, AccountStore

if TYPE_CHECKING:
    from pathlib import Path

BASE: AccountRecord = {
    "provider": "github",
    "account_name": "octocat",
    "account_id": "123456",
}
OTHER: AccountRecord = {
    "provider": "google",
    "account_name": "sam",
    "account_id": "777",
}


def make_store(tmp_path: Path) -> AccountStore:
    """Return an account store with two recorded accounts."""
    store = AccountStore(directory=tmp_path / "aoc-data")
    store.set(name="alice", record=BASE)
    store.set(name="bob", record=OTHER)
    return store


@pytest.mark.unit
def test_it_sets_then_replaces_the_limit_keeping_everything_else(
    tmp_path: Path,
) -> None:
    """Show that it sets then replaces the limit keeping everything else."""
    # Arrange
    store = make_store(tmp_path)

    # Act
    store.set_wait_limit(name="alice", seconds=30.0)

    # Assert
    assert store.get(name="alice") == {**BASE, "wait_limit": 30.0}
    store.set_wait_limit(name="alice", seconds=45)

    assert store.get(name="alice") == {**BASE, "wait_limit": 45}
    assert store.get(name="bob") == OTHER


@pytest.mark.unit
def test_none_clears_the_limit_and_clearing_an_unset_limit_is_harmless(
    tmp_path: Path,
) -> None:
    """Show that none clears the limit and clearing an unset limit is harmless."""
    # Arrange
    store = make_store(tmp_path)
    store.set_wait_limit(name="alice", seconds=30.0)

    store.set_wait_limit(name="alice", seconds=None)

    # Act
    store.set_wait_limit(name="bob", seconds=None)

    # Assert
    assert store.get(name="alice") == BASE
    assert store.get(name="bob") == OTHER


@pytest.mark.unit
def test_an_account_without_a_record_is_refused_and_nothing_is_written(
    tmp_path: Path,
) -> None:
    """Show that an account without a record is refused and nothing is written."""
    # Arrange
    store = make_store(tmp_path)
    before = store.path.read_bytes()

    # Act / Assert
    with pytest.raises(AccountNotRecordedError):
        store.set_wait_limit(name="carol", seconds=5.0)

    assert store.path.read_bytes() == before


@pytest.mark.unit
def test_a_missing_file_is_refused_and_not_created(tmp_path: Path) -> None:
    """Show that a missing file is refused and not created."""
    # Arrange
    store = AccountStore(directory=tmp_path / "aoc-data")

    # Act / Assert
    with pytest.raises(AccountNotRecordedError):
        store.set_wait_limit(name="alice", seconds=5.0)

    assert not store.path.exists()


@pytest.mark.unit
def test_a_damaged_file_is_left_exactly_as_it_was(tmp_path: Path) -> None:
    """Show that a damaged file is left exactly as it was."""
    # Arrange
    store = AccountStore(directory=tmp_path / "aoc-data")
    store.directory.mkdir(parents=True)
    store.path.write_text(json.dumps(["not", "records"]), encoding="utf-8")
    before = store.path.read_bytes()

    # Act / Assert
    with pytest.raises(DamagedTokenFileError):
        store.set_wait_limit(name="alice", seconds=5.0)

    assert store.path.read_bytes() == before
