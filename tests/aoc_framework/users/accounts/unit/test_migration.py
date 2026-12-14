"""Unit tests for the migration of the two old files into the combined file."""

from __future__ import annotations

# Standard libraries
import json
import logging
from typing import TYPE_CHECKING, cast

# Third-party packages
import pytest

# Local application
from aoc_framework.private_files import write_private_atomic
from aoc_framework.users.accounts import AccountsFile, build_entries
from aoc_framework.users.errors import DamagedTokenFileError
from aoc_framework.users.store_core import AccountRecord, LockSettings

if TYPE_CHECKING:
    from collections.abc import Callable
    from pathlib import Path

    from tests.support.data_folder import LegacyFiles

FIRST = "made-up-token-one-0123456789"
SECOND = "made-up-token-two-0123456789"
OCTOCAT = {"provider": "github", "account_name": "octocat", "account_id": "1001"}
SAM = {"provider": "google", "account_name": "Sam Doe", "account_id": "1002"}
ORPHAN = {"provider": "reddit", "account_name": "ghost", "account_id": "1003"}
TOKENS = {"alex": FIRST, "sam": SECOND, "blank": ""}
ACCOUNTS = {"alex": {**OCTOCAT, "wait_limit": 90}, "sam": SAM, "orphan": ORPHAN}
EXPECTED = {
    "alex": {"token": FIRST, **OCTOCAT, "wait_limit": 90},
    "sam": {"token": SECOND, **SAM},
    "blank": {"token": ""},
}


def make_file(directory: Path, lock: LockSettings | None = None) -> AccountsFile:
    """Return an account file object over the data folder."""
    return AccountsFile(directory=directory, lock=lock)


@pytest.mark.unit
def test_build_entries_merges_tokens_with_their_records() -> None:
    """Show that build entries merges tokens with their records."""
    # Arrange
    records = cast("dict[str, AccountRecord]", ACCOUNTS)

    # Act
    entries = build_entries(tokens=TOKENS, records=records)

    # Assert
    assert entries == EXPECTED


@pytest.mark.unit
def test_both_old_files_become_the_combined_file(
    configured_data_dir: Path,
    legacy_files: LegacyFiles,
    read_accounts: Callable[[], dict[str, object]],
) -> None:
    """Show that both old files become the combined file."""
    # Arrange
    legacy_files.write(tokens=TOKENS, accounts=ACCOUNTS)

    # Act
    entries = make_file(configured_data_dir).read()

    # Assert
    assert entries == EXPECTED
    assert read_accounts() == EXPECTED


@pytest.mark.unit
def test_the_old_files_are_unchanged_by_the_migration(
    configured_data_dir: Path, legacy_files: LegacyFiles
) -> None:
    """Show that the old files are unchanged by the migration."""
    # Arrange
    legacy_files.write(tokens=TOKENS, accounts=ACCOUNTS)
    before = legacy_files.hashes()

    # Act
    make_file(configured_data_dir).read()

    # Assert
    assert legacy_files.hashes() == before


@pytest.mark.unit
def test_only_the_token_file_gives_entries_that_need_sign_in(
    configured_data_dir: Path, legacy_files: LegacyFiles
) -> None:
    """Show that only the token file gives entries that need sign in."""
    # Arrange
    legacy_files.write(tokens={"alex": FIRST})

    # Act / Assert
    assert make_file(configured_data_dir).read() == {"alex": {"token": FIRST}}


@pytest.mark.unit
def test_only_the_account_file_gives_an_empty_combined_file(
    configured_data_dir: Path,
    legacy_files: LegacyFiles,
    read_accounts: Callable[[], dict[str, object]],
) -> None:
    """Show that only the account file gives an empty combined file."""
    # Arrange
    legacy_files.write(accounts=ACCOUNTS)

    # Act / Assert
    assert make_file(configured_data_dir).read() == {}
    assert (configured_data_dir / "accounts.json").exists()
    assert read_accounts() == {}


@pytest.mark.unit
def test_no_old_file_reads_as_empty_and_creates_nothing(
    configured_data_dir: Path,
) -> None:
    """Show that no old file reads as empty and creates nothing."""
    # Act / Assert
    assert make_file(configured_data_dir).read() == {}
    assert not (configured_data_dir / "accounts.json").exists()


@pytest.mark.unit
def test_an_existing_combined_file_wins_over_different_old_files(
    configured_data_dir: Path, legacy_files: LegacyFiles
) -> None:
    """Show that an existing combined file wins over different old files."""
    # Arrange
    file = make_file(configured_data_dir)
    file.write({"only": {"token": "combined-made-up-token"}})

    # Act
    legacy_files.write(tokens=TOKENS, accounts=ACCOUNTS)

    # Assert
    assert list(file.read()) == ["only"]


DAMAGED_TOKENS = {
    "empty": "",
    "not json": "{nope",
    "bad name": json.dumps({"Bad Name": "token"}),
    "token not a string": json.dumps({"alex": 5}),
}


@pytest.mark.unit
@pytest.mark.parametrize("text", DAMAGED_TOKENS.values(), ids=DAMAGED_TOKENS.keys())
def test_a_damaged_old_token_file_stops_the_migration_and_creates_nothing(
    configured_data_dir: Path, legacy_files: LegacyFiles, text: str
) -> None:
    """Show that a damaged old token file stops the migration and creates nothing."""
    # Arrange
    legacy_files.write(accounts=ACCOUNTS)
    legacy_files.tokens_path.write_text(text, encoding="utf-8")

    # Act / Assert
    with pytest.raises(DamagedTokenFileError) as caught:
        make_file(configured_data_dir).read()

    assert "tokens.json" in str(caught.value)
    assert not (configured_data_dir / "accounts.json").exists()
    assert legacy_files.tokens_path.read_text(encoding="utf-8") == text


@pytest.mark.unit
def test_a_damaged_old_account_file_stops_the_migration_and_creates_nothing(
    configured_data_dir: Path, legacy_files: LegacyFiles
) -> None:
    """Show that a damaged old account file stops the migration and creates nothing."""
    # Arrange
    legacy_files.write(tokens=TOKENS, accounts={"alex": {"provider": "github"}})

    # Act / Assert
    with pytest.raises(DamagedTokenFileError) as caught:
        make_file(configured_data_dir).read()

    assert "users.json" in str(caught.value)
    assert not (configured_data_dir / "accounts.json").exists()


@pytest.mark.unit
def test_two_old_entries_holding_one_account_stop_the_migration(
    configured_data_dir: Path, legacy_files: LegacyFiles
) -> None:
    """Show that two old entries holding one account stop the migration."""
    # Arrange
    legacy_files.write(
        tokens={"alex": FIRST, "sam": SECOND},
        accounts={"alex": OCTOCAT, "sam": OCTOCAT},
    )

    # Act / Assert
    with pytest.raises(DamagedTokenFileError):
        make_file(configured_data_dir).read()

    assert not (configured_data_dir / "accounts.json").exists()


@pytest.mark.unit
def test_a_read_back_that_differs_removes_the_new_file_and_uses_the_old_ones(
    configured_data_dir: Path,
    legacy_files: LegacyFiles,
    monkeypatch: pytest.MonkeyPatch,
    caplog: pytest.LogCaptureFixture,
) -> None:
    """Show that a read back that differs removes the new file and uses the old ones."""
    # Arrange
    legacy_files.write(tokens=TOKENS, accounts=ACCOUNTS)

    def write_something_else(self: AccountsFile, data: object) -> None:
        del data  # a stand-in that stores other content than it was given
        text = json.dumps({"format": 1, "accounts": {}})
        write_private_atomic(path=self.path, text=text)

    monkeypatch.setattr(AccountsFile, "write", write_something_else)

    # Act
    with caplog.at_level(logging.WARNING):
        entries = make_file(configured_data_dir).read()

    # Assert
    assert entries == EXPECTED
    assert not (configured_data_dir / "accounts.json").exists()
    warnings = [record.getMessage() for record in caplog.records]
    assert len(warnings) == 1
    assert "accounts.json" in warnings[0]
    assert FIRST not in warnings[0]
    assert SECOND not in warnings[0]


@pytest.mark.unit
def test_reading_inside_the_held_lock_migrates_without_waiting(
    configured_data_dir: Path,
    legacy_files: LegacyFiles,
    caplog: pytest.LogCaptureFixture,
) -> None:
    """Show that reading inside the held lock migrates without waiting."""
    # Arrange
    legacy_files.write(tokens=TOKENS, accounts=ACCOUNTS)
    file = make_file(
        configured_data_dir, lock=LockSettings(timeout=0.2, poll_interval=0.01)
    )

    # Act
    with caplog.at_level(logging.WARNING), file.locked():
        entries = file.read()

    # Assert
    assert entries == EXPECTED
    assert (configured_data_dir / "accounts.json").exists()
    assert caplog.records == []
    with file.locked():  # the lock was released
        pass
