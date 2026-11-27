"""Unit tests for the locked account-recording rule (FR-015, FR-020)."""

import json
from typing import TYPE_CHECKING

import pytest

from aoc_framework.users.errors import (
    AccountAlreadyRegisteredError,
    AccountMismatchError,
    InvalidUserNameError,
)
from aoc_framework.users.store import AccountRecord, AccountStore

if TYPE_CHECKING:
    from pathlib import Path

OCTOCAT: AccountRecord = {
    "provider": "github",
    "account_name": "octocat",
    "account_id": "123456",
}
SAM: AccountRecord = {"provider": "google", "account_name": "sam", "account_id": "777"}


def make_store(tmp_path: Path) -> AccountStore:
    """Return an account store in a not-yet-created ``aoc-data`` folder."""
    return AccountStore(directory=tmp_path / "aoc-data")


@pytest.mark.unit
def test_the_first_record_for_a_user_is_stored(tmp_path: Path) -> None:
    store = make_store(tmp_path)

    store.record_verified(name="alex", record=OCTOCAT)

    assert store.get(name="alex") == OCTOCAT


@pytest.mark.unit
def test_the_same_account_under_a_new_name_updates_the_details(tmp_path: Path) -> None:
    store = make_store(tmp_path)
    store.record_verified(name="alex", record=OCTOCAT)
    renamed: AccountRecord = {**OCTOCAT, "account_name": "octocat2"}

    store.record_verified(name="alex", record=renamed)

    assert store.get(name="alex") == renamed


@pytest.mark.unit
def test_a_different_account_for_the_same_user_is_refused_and_names_both(
    tmp_path: Path,
) -> None:
    store = make_store(tmp_path)
    store.record_verified(name="alex", record=OCTOCAT)

    with pytest.raises(AccountMismatchError) as raised:
        store.record_verified(name="alex", record=SAM)

    assert "github/octocat" in str(raised.value)
    assert "google/sam" in str(raised.value)
    assert "allow_owner_change" in str(raised.value)
    assert store.get(name="alex") == OCTOCAT


@pytest.mark.unit
def test_allow_owner_change_switches_the_account(tmp_path: Path) -> None:
    store = make_store(tmp_path)
    store.record_verified(name="alex", record=OCTOCAT)

    store.record_verified(name="alex", record=SAM, allow_owner_change=True)

    assert store.get(name="alex") == SAM


@pytest.mark.unit
def test_an_account_held_by_another_user_is_refused_naming_the_holder(
    tmp_path: Path,
) -> None:
    store = make_store(tmp_path)
    store.record_verified(name="alex", record=OCTOCAT)

    with pytest.raises(AccountAlreadyRegisteredError) as raised:
        store.record_verified(name="sam", record=OCTOCAT)

    assert "alex" in str(raised.value)
    assert store.names() == ["alex"]


@pytest.mark.unit
def test_the_holder_check_applies_even_with_allow_owner_change(tmp_path: Path) -> None:
    store = make_store(tmp_path)
    store.record_verified(name="alex", record=OCTOCAT)
    store.record_verified(name="sam", record=SAM)

    with pytest.raises(AccountAlreadyRegisteredError):
        store.record_verified(name="sam", record=OCTOCAT, allow_owner_change=True)

    assert store.get(name="sam") == SAM


@pytest.mark.unit
def test_a_user_can_record_its_own_account_again(tmp_path: Path) -> None:
    store = make_store(tmp_path)
    store.record_verified(name="alex", record=OCTOCAT)

    store.record_verified(name="alex", record=OCTOCAT)

    assert store.get(name="alex") == OCTOCAT


@pytest.mark.unit
def test_an_invalid_record_or_name_changes_nothing(tmp_path: Path) -> None:
    store = make_store(tmp_path)
    bad: AccountRecord = {**OCTOCAT, "account_id": "not-digits"}

    with pytest.raises(ValueError, match="record"):
        store.record_verified(name="alex", record=bad)
    with pytest.raises(InvalidUserNameError):
        store.record_verified(name="Alex", record=OCTOCAT)

    assert not store.path.parent.exists()


@pytest.mark.unit
def test_recording_an_account_stores_no_token(tmp_path: Path) -> None:
    store = make_store(tmp_path)
    store.record_verified(name="alex", record=OCTOCAT)

    entries = json.loads(store.path.read_text(encoding="utf-8"))["accounts"]
    assert entries == {"alex": {"token": "", **OCTOCAT}}
