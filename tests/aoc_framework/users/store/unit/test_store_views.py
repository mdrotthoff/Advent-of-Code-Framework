"""The token and account stores are views over the one combined file (feature 004)."""

import json
from typing import TYPE_CHECKING

import pytest

from aoc_framework.users.errors import (
    AccountAlreadyRegisteredError,
    AccountMismatchError,
    AccountNotRecordedError,
    DuplicateTokenError,
    UnknownUserError,
    UserExistsError,
)
from aoc_framework.users.store import AccountStore, TokenStore

if TYPE_CHECKING:
    from pathlib import Path

FIRST = "made-up-token-one-0123456789"
SECOND = "made-up-token-two-0123456789"
OCTOCAT = {"provider": "github", "account_name": "octocat", "account_id": "1001"}
SAM = {"provider": "google", "account_name": "Sam Doe", "account_id": "1002"}


@pytest.fixture
def stores(tmp_path: Path) -> tuple[TokenStore, AccountStore]:
    """Return both views over one data folder."""
    directory = tmp_path / "aoc-data"
    return TokenStore(directory=directory), AccountStore(directory=directory)


def stored(store: TokenStore) -> dict[str, dict[str, object]]:
    """Return the entries as written in the combined file."""
    return json.loads(store.path.read_text(encoding="utf-8"))["accounts"]


@pytest.mark.unit
def test_both_views_use_the_combined_file(stores) -> None:
    tokens, accounts = stores

    assert tokens.path == accounts.path
    assert tokens.path.name == "accounts.json"
    assert tokens.directory == accounts.directory


@pytest.mark.unit
def test_a_token_only_entry_has_no_recorded_account(stores) -> None:
    tokens, accounts = stores

    tokens.add(name="alex", token=FIRST)

    assert stored(tokens) == {"alex": {"token": FIRST}}
    assert tokens.names() == ["alex"]
    assert accounts.names() == []
    assert accounts.get(name="alex") is None


@pytest.mark.unit
def test_recording_an_account_keeps_the_token_in_the_same_entry(stores) -> None:
    tokens, accounts = stores
    tokens.add(name="alex", token=FIRST)

    accounts.record_verified(name="alex", record=OCTOCAT)

    assert stored(tokens) == {"alex": {"token": FIRST, **OCTOCAT}}
    assert accounts.get(name="alex") == OCTOCAT
    assert accounts.name_for_account(account_id="1001") == "alex"


@pytest.mark.unit
def test_replacing_the_token_keeps_the_account_and_the_wait_limit(stores) -> None:
    tokens, accounts = stores
    tokens.add(name="alex", token=FIRST)
    accounts.record_verified(name="alex", record=OCTOCAT)
    accounts.set_wait_limit(name="alex", seconds=45.0)

    tokens.replace(name="alex", token=SECOND)

    assert stored(tokens)["alex"] == {"token": SECOND, **OCTOCAT, "wait_limit": 45.0}


@pytest.mark.unit
def test_recording_the_account_again_keeps_the_wait_limit(stores) -> None:
    tokens, accounts = stores
    tokens.add(name="alex", token=FIRST)
    accounts.record_verified(name="alex", record=OCTOCAT)
    accounts.set_wait_limit(name="alex", seconds=45.0)

    renamed = {**OCTOCAT, "account_name": "octocat2"}
    accounts.record_verified(name="alex", record=renamed)

    assert accounts.read()["alex"] == {**renamed, "wait_limit": 45.0}


@pytest.mark.unit
def test_removing_an_entry_removes_token_and_account_together(stores) -> None:
    tokens, accounts = stores
    tokens.add(name="alex", token=FIRST)
    tokens.add(name="sam", token=SECOND)
    accounts.record_verified(name="alex", record=OCTOCAT)

    tokens.remove(name="alex")

    assert stored(tokens) == {"sam": {"token": SECOND}}
    assert accounts.get(name="alex") is None


@pytest.mark.unit
def test_removing_the_account_keeps_the_token(stores) -> None:
    tokens, accounts = stores
    tokens.add(name="alex", token=FIRST)
    accounts.record_verified(name="alex", record=OCTOCAT)
    accounts.set_wait_limit(name="alex", seconds=45.0)

    accounts.remove(name="alex")

    assert stored(tokens) == {"alex": {"token": FIRST}}


@pytest.mark.unit
def test_removing_a_missing_account_does_nothing(stores) -> None:
    tokens, accounts = stores
    tokens.add(name="alex", token=FIRST)
    before = tokens.path.read_bytes()

    accounts.remove(name="alex")
    accounts.remove(name="ghost")

    assert tokens.path.read_bytes() == before


@pytest.mark.unit
def test_recording_an_account_for_an_unknown_name_creates_a_token_less_entry(
    stores,
) -> None:
    tokens, accounts = stores

    accounts.record_verified(name="alex", record=OCTOCAT)

    assert stored(tokens) == {"alex": {"token": "", **OCTOCAT}}
    assert tokens.token_for(name="alex") == ""


@pytest.mark.unit
def test_the_account_rules_are_unchanged(stores) -> None:
    tokens, accounts = stores
    tokens.add(name="alex", token=FIRST)
    tokens.add(name="sam", token=SECOND)
    accounts.record_verified(name="alex", record=OCTOCAT)

    with pytest.raises(AccountAlreadyRegisteredError):
        accounts.record_verified(name="sam", record=OCTOCAT)
    with pytest.raises(AccountMismatchError):
        accounts.record_verified(name="alex", record=SAM)
    accounts.record_verified(name="alex", record=SAM, allow_owner_change=True)
    assert accounts.get(name="alex") == SAM


@pytest.mark.unit
def test_the_token_rules_are_unchanged(stores) -> None:
    tokens, _accounts = stores
    tokens.add(name="alex", token=FIRST)

    with pytest.raises(UserExistsError):
        tokens.add(name="alex", token=SECOND)
    with pytest.raises(DuplicateTokenError):
        tokens.add(name="sam", token=FIRST)
    with pytest.raises(UnknownUserError):
        tokens.replace(name="ghost", token=SECOND)
    with pytest.raises(UnknownUserError):
        tokens.token_for(name="ghost")
    tokens.add(name="one")
    tokens.add(name="two")  # empty tokens never conflict
    assert tokens.names() == ["alex", "one", "two"]


@pytest.mark.unit
def test_a_wait_limit_needs_a_recorded_account(stores) -> None:
    tokens, accounts = stores
    tokens.add(name="alex", token=FIRST)

    with pytest.raises(AccountNotRecordedError):
        accounts.set_wait_limit(name="alex", seconds=5.0)


@pytest.mark.unit
def test_the_first_read_migrates_a_folder_that_has_only_the_old_files(
    configured_data_dir: Path, legacy_files
) -> None:
    legacy_files.write(
        tokens={"alex": FIRST}, accounts={"alex": {**OCTOCAT, "wait_limit": 30}}
    )
    before = legacy_files.hashes()

    accounts = AccountStore(directory=configured_data_dir)

    assert accounts.get(name="alex") == {**OCTOCAT, "wait_limit": 30}
    assert TokenStore(directory=configured_data_dir).token_for(name="alex") == FIRST
    assert (configured_data_dir / "accounts.json").exists()
    assert legacy_files.hashes() == before


@pytest.mark.unit
def test_setting_an_account_that_another_name_holds_is_refused(stores) -> None:
    tokens, accounts = stores
    tokens.add(name="alex", token=FIRST)
    tokens.add(name="sam", token=SECOND)
    accounts.set(name="alex", record=OCTOCAT)
    before = tokens.path.read_bytes()

    with pytest.raises(AccountAlreadyRegisteredError):
        accounts.set(name="sam", record=OCTOCAT)

    assert tokens.path.read_bytes() == before
