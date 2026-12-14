"""Integration tests: the account book on real files, locks and threads."""

from __future__ import annotations

# Standard libraries
import os
import stat
import threading
from typing import TYPE_CHECKING

# Third-party packages
import pytest

# Local application
from aoc_framework.users.book import AccountBook
from aoc_framework.users.errors import LockTimeoutError
from aoc_framework.users.models import AccountDetails
from aoc_framework.users.store_core import LockSettings

if TYPE_CHECKING:
    from collections.abc import Callable, Mapping
    from pathlib import Path

TOKEN = "made-up-token-new-0123456789"
OTHER = "made-up-token-other-0123456789"
OCTOCAT = AccountDetails(provider="github", account_name="octocat", account_id="1001")
SAM = AccountDetails(provider="google", account_name="Sam Doe", account_id="1002")
QUICK = LockSettings(timeout=0.2, poll_interval=0.01)


@pytest.mark.integration
def test_a_failed_write_leaves_the_file_and_no_temporary_file(
    configured_data_dir: Path,
    write_accounts: Callable[[Mapping[str, Mapping[str, object]]], Path],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Show that a failed write leaves the file and no temporary file."""
    # Arrange
    path = write_accounts({"uat-a": {"token": TOKEN}})
    before = path.read_bytes()

    def crash(*_arguments: object) -> None:
        message = "simulated crash"
        raise OSError(message)

    monkeypatch.setattr(os, "replace", crash)
    book = AccountBook(directory=configured_data_dir)

    # Act / Assert
    with pytest.raises(OSError, match="simulated crash"):
        book.rename(name="uat-a", new_name="github-octocat")

    assert path.read_bytes() == before
    assert sorted(
        p.name for p in configured_data_dir.iterdir() if p.name != ".tokens.lock"
    ) == ["accounts.json"]


@pytest.mark.integration
def test_a_held_lock_gives_a_timeout_and_no_change(
    configured_data_dir: Path,
    write_accounts: Callable[[Mapping[str, Mapping[str, object]]], Path],
) -> None:
    """Show that a held lock gives a timeout and no change."""
    # Arrange
    path = write_accounts({"uat-a": {"token": TOKEN}})
    before = path.read_bytes()
    holder = AccountBook(directory=configured_data_dir)
    waiting = AccountBook(directory=configured_data_dir, lock=QUICK)

    # Act / Assert
    with holder.locked(), pytest.raises(LockTimeoutError):
        waiting.register(details=OCTOCAT, token=OTHER)

    assert path.read_bytes() == before


@pytest.mark.integration
def test_the_file_stays_private(configured_data_dir: Path) -> None:
    """Show that the file stays private."""
    # Arrange
    book = AccountBook(directory=configured_data_dir)

    # Act
    book.register(details=OCTOCAT, token=TOKEN)

    # Assert
    path = configured_data_dir / "accounts.json"
    assert stat.S_IMODE(path.stat().st_mode) == 0o600
    assert stat.S_IMODE(configured_data_dir.stat().st_mode) == 0o700


@pytest.mark.integration
@pytest.mark.usefixtures("fast_thread_switching")
def test_two_different_accounts_registered_at_once_are_both_kept(
    configured_data_dir: Path, read_accounts: Callable[[], dict[str, object]]
) -> None:
    """Show that two different accounts registered at once are both kept."""
    # Arrange
    errors: list[BaseException] = []
    start = threading.Barrier(2)

    def register(details: AccountDetails, token: str) -> None:
        try:
            start.wait()
            AccountBook(directory=configured_data_dir).register(
                details=details, token=token
            )
        except BaseException as error:  # noqa: BLE001  # asserted below
            errors.append(error)

    threads = [
        threading.Thread(target=register, args=(OCTOCAT, TOKEN)),
        threading.Thread(target=register, args=(SAM, OTHER)),
    ]
    for thread in threads:
        thread.start()

    # Act
    for thread in threads:
        thread.join()

    # Assert
    assert errors == []
    assert sorted(read_accounts()) == ["github-octocat", "google-sam-doe"]


@pytest.mark.integration
@pytest.mark.usefixtures("fast_thread_switching")
def test_the_same_account_registered_twice_at_once_leaves_one_entry(
    configured_data_dir: Path, read_accounts: Callable[[], dict[str, object]]
) -> None:
    """Show that the same account registered twice at once leaves one entry."""
    # Arrange
    errors: list[BaseException] = []
    start = threading.Barrier(2)

    def register(token: str) -> None:
        try:
            start.wait()
            AccountBook(directory=configured_data_dir).register(
                details=OCTOCAT, token=token
            )
        except BaseException as error:  # noqa: BLE001  # asserted below
            errors.append(error)

    threads = [
        threading.Thread(target=register, args=(token,)) for token in (TOKEN, OTHER)
    ]
    for thread in threads:
        thread.start()

    # Act
    for thread in threads:
        thread.join()

    # Assert
    assert errors == []
    entries = read_accounts()
    assert list(entries) == ["github-octocat"]
    assert entries["github-octocat"]["token"] in {TOKEN, OTHER}  # pyrefly: ignore[bad-index]  # read_accounts returns the raw document as dict[str, object]
