"""Unit tests for the optional per-account ``wait_limit`` field (FR-012)."""

from __future__ import annotations

# Standard libraries
import json
from typing import TYPE_CHECKING

# Third-party packages
import pytest

# Local application
from aoc_framework.users.errors import DamagedTokenFileError
from aoc_framework.users.store import AccountRecord, AccountStore

if TYPE_CHECKING:
    from collections.abc import Mapping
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
    """Return an account store in a not-yet-created ``aoc-data`` folder."""
    return AccountStore(directory=tmp_path / "aoc-data")


def write_users(
    store: AccountStore, records: Mapping[str, Mapping[str, object]]
) -> None:
    """Write ``accounts.json`` with each record as the account of a token-less entry."""
    store.directory.mkdir(parents=True, exist_ok=True)
    entries = {name: {"token": "", **record} for name, record in records.items()}
    document = {"format": 1, "accounts": entries}
    store.path.write_text(json.dumps(document), encoding="utf-8")


@pytest.mark.unit
@pytest.mark.parametrize("value", [60.0, 0, "soon", None, True, -3, [1], {"a": 1}])
def test_a_record_may_hold_a_wait_limit_of_any_json_type(
    tmp_path: Path, value: object
) -> None:
    """Show that a record may hold a wait limit of any json type."""
    # Arrange
    store = make_store(tmp_path)
    write_users(store, {"alex": {**BASE, "wait_limit": value}})

    # Act
    record = store.get(name="alex")

    # Assert
    assert record is not None
    assert record["wait_limit"] == value  # validity is decided by the settings reader


@pytest.mark.unit
def test_files_without_the_field_read_exactly_as_before(tmp_path: Path) -> None:
    """Show that files without the field read exactly as before."""
    # Arrange
    store = make_store(tmp_path)
    write_users(store, {"alex": dict(BASE)})

    # Act / Assert
    assert store.get(name="alex") == BASE


@pytest.mark.unit
@pytest.mark.parametrize(
    "bad",
    [
        {"provider": "github", "account_name": "octocat", "wait_limit": 1},
        {**BASE, "provider": "nowhere", "wait_limit": 1},
        {**BASE, "account_id": "12x", "wait_limit": 1},
    ],
)
def test_the_strict_rules_for_the_account_fields_still_apply(
    tmp_path: Path, bad: dict[str, object]
) -> None:
    """Show that the strict rules for the account fields still apply."""
    # Arrange
    store = make_store(tmp_path)
    write_users(store, {"alex": bad})

    # Act / Assert
    with pytest.raises(DamagedTokenFileError):
        store.read()


@pytest.mark.unit
def test_record_verified_keeps_the_wait_limit_for_the_same_account(
    tmp_path: Path,
) -> None:
    """Show that record verified keeps the wait limit for the same account."""
    # Arrange
    store = make_store(tmp_path)
    write_users(store, {"alex": {**BASE, "wait_limit": 45.0}})

    # Act
    store.record_verified(name="alex", record=BASE)

    # Assert
    assert store.read()["alex"] == {**BASE, "wait_limit": 45.0}


@pytest.mark.unit
def test_record_verified_keeps_the_wait_limit_when_the_account_may_change(
    tmp_path: Path,
) -> None:
    """Show that record verified keeps the wait limit when the account may change."""
    # Arrange
    store = make_store(tmp_path)
    write_users(store, {"alex": {**BASE, "wait_limit": 45.0}})

    # Act
    store.record_verified(name="alex", record=OTHER, allow_owner_change=True)

    # Assert
    assert store.read()["alex"] == {**OTHER, "wait_limit": 45.0}


@pytest.mark.unit
def test_set_keeps_the_wait_limit_of_the_record_it_replaces(tmp_path: Path) -> None:
    """Show that set keeps the wait limit of the record it replaces."""
    # Arrange
    store = make_store(tmp_path)
    write_users(store, {"alex": {**BASE, "wait_limit": 45.0}})

    # Act
    store.set(name="alex", record=OTHER)

    # Assert
    assert store.read()["alex"] == {**OTHER, "wait_limit": 45.0}


@pytest.mark.unit
def test_a_record_that_brings_its_own_wait_limit_uses_it(tmp_path: Path) -> None:
    """Show that a record that brings its own wait limit uses it."""
    # Arrange
    store = make_store(tmp_path)
    write_users(store, {"alex": {**BASE, "wait_limit": 45.0}})

    # Act
    store.set(name="alex", record={**OTHER, "wait_limit": 5.0})

    # Assert
    assert store.read()["alex"] == {**OTHER, "wait_limit": 5.0}


@pytest.mark.unit
def test_a_new_account_without_a_previous_record_gets_no_field(tmp_path: Path) -> None:
    """Show that a new account without a previous record gets no field."""
    # Arrange
    store = make_store(tmp_path)

    # Act
    store.record_verified(name="alex", record=BASE)

    # Assert
    assert "wait_limit" not in store.read()["alex"]
