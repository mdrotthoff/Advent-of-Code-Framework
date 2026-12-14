"""Unit tests for the recorded-account store (FR-020)."""

from __future__ import annotations

# Standard libraries
import json
from typing import TYPE_CHECKING, cast

# Third-party packages
import pytest

# Local application
from aoc_framework.users.errors import DamagedTokenFileError, InvalidUserNameError
from aoc_framework.users.store import AccountRecord, AccountStore

if TYPE_CHECKING:
    from pathlib import Path

OCTOCAT: AccountRecord = {
    "provider": "github",
    "account_name": "octocat",
    "account_id": "123456",
}
SAM: AccountRecord = {
    "provider": "google",
    "account_name": "sam",
    "account_id": "777",
}


def make_store(tmp_path: Path) -> AccountStore:
    """Return an account store in a not-yet-created ``aoc-data`` folder."""
    return AccountStore(directory=tmp_path / "aoc-data")


@pytest.mark.unit
def test_set_get_and_names(tmp_path: Path) -> None:
    """Show that set get and names."""
    # Arrange
    store = make_store(tmp_path)

    store.set(name="sam", record=SAM)

    # Act
    store.set(name="alex", record=OCTOCAT)

    # Assert
    assert store.get(name="alex") == OCTOCAT
    assert store.get(name="ghost") is None
    assert store.names() == ["alex", "sam"]


@pytest.mark.unit
def test_set_replaces_an_existing_record(tmp_path: Path) -> None:
    """Show that set replaces an existing record."""
    # Arrange
    store = make_store(tmp_path)
    store.set(name="alex", record=OCTOCAT)

    renamed: AccountRecord = {**OCTOCAT, "account_name": "octocat2"}

    # Act
    store.set(name="alex", record=renamed)

    # Assert
    assert store.get(name="alex") == renamed


@pytest.mark.unit
def test_remove_is_idempotent_and_leaves_other_records(tmp_path: Path) -> None:
    """Show that remove is idempotent and leaves other records."""
    # Arrange
    store = make_store(tmp_path)
    store.set(name="alex", record=OCTOCAT)
    store.set(name="sam", record=SAM)

    store.remove(name="alex")

    # Act
    store.remove(name="alex")

    # Assert
    assert store.names() == ["sam"]


@pytest.mark.unit
def test_removing_from_an_empty_store_writes_nothing(tmp_path: Path) -> None:
    """Show that removing from an empty store writes nothing."""
    # Arrange
    store = make_store(tmp_path)

    # Act
    store.remove(name="alex")

    # Assert
    assert not store.path.exists()


@pytest.mark.unit
def test_name_for_account_finds_the_holder_by_account_id(tmp_path: Path) -> None:
    """Show that name for account finds the holder by account id."""
    # Arrange
    store = make_store(tmp_path)
    store.set(name="alex", record=OCTOCAT)

    # Act
    store.set(name="sam", record=SAM)

    # Assert
    assert store.name_for_account(account_id="123456") == "alex"
    assert store.name_for_account(account_id="777") == "sam"
    assert store.name_for_account(account_id="999") is None


@pytest.mark.unit
def test_an_invalid_name_is_rejected_before_any_file_is_touched(
    tmp_path: Path,
) -> None:
    """Show that an invalid name is rejected before any file is touched."""
    # Arrange
    store = make_store(tmp_path)

    # Act / Assert
    with pytest.raises(InvalidUserNameError):
        store.set(name="Alex", record=OCTOCAT)

    assert not store.path.parent.exists()


@pytest.mark.unit
@pytest.mark.parametrize(
    "record",
    [
        {"provider": "myspace", "account_name": "x", "account_id": "1"},
        {"provider": "github", "account_name": "", "account_id": "1"},
        {"provider": "github", "account_name": "x", "account_id": "abc"},
        {"provider": "github", "account_name": "x", "account_id": ""},
        {"provider": "github", "account_name": "x", "account_id": "١٢"},
        {"provider": "github", "account_name": "x"},
        {"provider": "github", "account_name": "x", "account_id": "1", "extra": "y"},
    ],
)
def test_setting_an_invalid_record_is_a_programming_error(
    tmp_path: Path, record: dict[str, str]
) -> None:
    """Show that setting an invalid record is a programming error."""
    # Arrange
    store = make_store(tmp_path)

    # Act / Assert
    with pytest.raises(ValueError, match="record"):
        store.set(name="alex", record=cast("AccountRecord", record))

    assert not store.path.exists()


@pytest.mark.unit
@pytest.mark.parametrize(
    "content",
    [
        {"alex": "github"},
        {"alex": {"provider": "github"}},
        {"alex": {"provider": "myspace", "account_name": "x", "account_id": "1"}},
        {"alex": {"provider": "github", "account_name": "x", "account_id": "x1"}},
        {"alex": {"provider": "github", "account_name": 5, "account_id": "1"}},
        {"Alex": {"provider": "github", "account_name": "x", "account_id": "1"}},
    ],
)
def test_a_file_with_invalid_entries_is_damaged_and_untouched(
    tmp_path: Path, content: dict[str, object]
) -> None:
    """Show that a file with invalid entries is damaged and untouched."""
    # Arrange
    store = make_store(tmp_path)
    store.path.parent.mkdir()
    entries = {
        name: {"token": "", **value} if isinstance(value, dict) else value
        for name, value in content.items()
    }
    document = {"format": 1, "accounts": entries}
    store.path.write_text(json.dumps(document), encoding="utf-8")
    before = store.path.read_bytes()

    # Act / Assert
    with pytest.raises(DamagedTokenFileError):
        store.names()

    assert store.path.read_bytes() == before


@pytest.mark.unit
def test_recording_an_account_stores_no_token(tmp_path: Path) -> None:
    """Show that recording an account stores no token."""
    # Arrange
    store = make_store(tmp_path)

    # Act
    store.set(name="alex", record=OCTOCAT)

    # Assert
    entries = json.loads(store.path.read_text(encoding="utf-8"))["accounts"]
    assert entries == {"alex": {"token": "", **OCTOCAT}}
