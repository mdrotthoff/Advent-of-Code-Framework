"""Integration tests for the migration on real files (feature 004, FR-026)."""

from __future__ import annotations

# Standard libraries
import logging
import os
import stat
import threading
from typing import TYPE_CHECKING

# Third-party packages
import pytest

# Local application
from aoc_framework.users.accounts import AccountsFile
from aoc_framework.users.store_core import LockSettings

if TYPE_CHECKING:
    from collections.abc import Callable
    from pathlib import Path

    from tests.support.data_folder import LegacyFiles

FIRST = "made-up-token-one-0123456789"
SECOND = "made-up-token-two-0123456789"
TOKENS = {"alex": FIRST, "sam": SECOND}
ACCOUNTS = {
    "alex": {"provider": "github", "account_name": "octocat", "account_id": "1001"},
    "sam": {"provider": "google", "account_name": "Sam Doe", "account_id": "1002"},
}
QUICK = LockSettings(timeout=0.2, poll_interval=0.01)


def listing(directory: Path) -> list[str]:
    """Return the sorted file names in the data folder, ignoring the lock file."""
    return sorted(
        path.name for path in directory.iterdir() if path.name != ".tokens.lock"
    )


@pytest.mark.integration
def test_the_new_file_is_private_and_the_old_files_are_left_alone(
    configured_data_dir: Path, legacy_files: LegacyFiles
) -> None:
    """Show that the new file is private and the old files are left alone."""
    # Arrange
    legacy_files.write(tokens=TOKENS, accounts=ACCOUNTS)
    before = legacy_files.hashes()

    # Act
    AccountsFile(directory=configured_data_dir).read()

    # Assert
    assert stat.S_IMODE((configured_data_dir / "accounts.json").stat().st_mode) == 0o600
    assert stat.S_IMODE(configured_data_dir.stat().st_mode) == 0o700
    assert listing(configured_data_dir) == [
        "accounts.json",
        "tokens.json",
        "users.json",
    ]
    assert legacy_files.hashes() == before


@pytest.mark.integration
def test_a_second_read_changes_nothing(
    configured_data_dir: Path, legacy_files: LegacyFiles
) -> None:
    """Show that a second read changes nothing."""
    # Arrange
    legacy_files.write(tokens=TOKENS, accounts=ACCOUNTS)
    file = AccountsFile(directory=configured_data_dir)
    first = file.read()
    written = file.path.read_bytes()

    # Act / Assert
    assert file.read() == first
    assert file.path.read_bytes() == written


@pytest.mark.integration
def test_later_reads_ignore_changes_to_the_old_files(
    configured_data_dir: Path, legacy_files: LegacyFiles
) -> None:
    """Show that later reads ignore changes to the old files."""
    # Arrange
    legacy_files.write(tokens=TOKENS, accounts=ACCOUNTS)
    file = AccountsFile(directory=configured_data_dir)
    file.read()

    # Act
    legacy_files.write(tokens={"intruder": "other-made-up-token"})

    # Assert
    assert sorted(file.read()) == ["alex", "sam"]


@pytest.mark.integration
def test_a_busy_lock_uses_the_old_files_and_the_next_read_migrates(
    configured_data_dir: Path,
    legacy_files: LegacyFiles,
    caplog: pytest.LogCaptureFixture,
) -> None:
    """Show that a busy lock uses the old files and the next read migrates."""
    # Arrange
    legacy_files.write(tokens=TOKENS, accounts=ACCOUNTS)
    holder = AccountsFile(directory=configured_data_dir)
    reader = AccountsFile(directory=configured_data_dir, lock=QUICK)

    # Act
    with caplog.at_level(logging.WARNING), holder.locked():
        entries = reader.read()

    # Assert
    assert sorted(entries) == ["alex", "sam"]
    assert not (configured_data_dir / "accounts.json").exists()
    assert len([r for r in caplog.records if "accounts.json" in r.getMessage()]) == 1
    assert reader.read() == entries
    assert (configured_data_dir / "accounts.json").exists()


@pytest.mark.integration
def test_an_unwritable_folder_uses_the_old_files_and_warns_once(
    configured_data_dir: Path,
    legacy_files: LegacyFiles,
    monkeypatch: pytest.MonkeyPatch,
    caplog: pytest.LogCaptureFixture,
) -> None:
    """Show that an unwritable folder uses the old files and warns once."""
    # Arrange
    legacy_files.write(tokens=TOKENS, accounts=ACCOUNTS)

    def refuse(*_arguments: object) -> None:
        message = "read-only folder"
        raise PermissionError(message)

    monkeypatch.setattr(os, "replace", refuse)

    # Act
    with caplog.at_level(logging.WARNING):
        entries = AccountsFile(directory=configured_data_dir).read()

    # Assert
    assert sorted(entries) == ["alex", "sam"]
    assert not (configured_data_dir / "accounts.json").exists()
    assert listing(configured_data_dir) == ["tokens.json", "users.json"]
    messages = [record.getMessage() for record in caplog.records]
    assert len(messages) == 1
    assert "accounts.json" in messages[0]
    assert FIRST not in messages[0]


@pytest.mark.integration
@pytest.mark.usefixtures("fast_thread_switching")
def test_two_first_reads_at_once_leave_one_complete_file(
    configured_data_dir: Path,
    legacy_files: LegacyFiles,
    read_accounts: Callable[[], dict[str, object]],
) -> None:
    """Show that two first reads at once leave one complete file."""
    # Arrange
    legacy_files.write(tokens=TOKENS, accounts=ACCOUNTS)
    results: list[dict[str, object]] = []
    errors: list[BaseException] = []
    start = threading.Barrier(2)

    def read() -> None:
        try:
            start.wait()
            results.append(dict(AccountsFile(directory=configured_data_dir).read()))
        except BaseException as error:  # noqa: BLE001  # reported by the assertion below
            errors.append(error)

    threads = [threading.Thread(target=read) for _ in range(2)]
    for thread in threads:
        thread.start()

    # Act
    for thread in threads:
        thread.join()

    # Assert
    assert errors == []
    assert results[0] == results[1] == read_accounts()
    assert sorted(results[0]) == ["alex", "sam"]
