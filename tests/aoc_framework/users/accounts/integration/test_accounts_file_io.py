"""Integration tests for the combined account file on real files (feature 004)."""

from __future__ import annotations

# Standard libraries
import json
import os
import stat
import threading
from typing import TYPE_CHECKING

# Third-party packages
import pytest

# Local application
from aoc_framework.users.accounts import AccountsFile
from aoc_framework.users.errors import LockTimeoutError
from aoc_framework.users.store_core import LockSettings

if TYPE_CHECKING:
    from pathlib import Path

ACCOUNT = {"provider": "github", "account_name": "octocat", "account_id": "1001"}


def make_file(tmp_path: Path, *, lock: LockSettings | None = None) -> AccountsFile:
    """Return an account file object over a temporary data folder."""
    return AccountsFile(directory=tmp_path / "aoc-data", lock=lock)


def mode(path: Path) -> int:
    """Return the permission bits of ``path``."""
    return stat.S_IMODE(path.stat().st_mode)


@pytest.mark.integration
def test_the_first_write_creates_a_private_folder_and_file(tmp_path: Path) -> None:
    """Show that the first write creates a private folder and file."""
    # Arrange
    file = make_file(tmp_path)

    file.write({"alex": {"token": "made-up-token", **ACCOUNT}})

    # Act
    file.write({"alex": {"token": "other-made-up-token", **ACCOUNT}})

    # Assert
    assert mode(file.directory) == 0o700
    assert mode(file.path) == 0o600


@pytest.mark.integration
def test_the_content_is_the_wrapper_sorted_and_indented(tmp_path: Path) -> None:
    """Show that the content is the wrapper sorted and indented."""
    # Arrange
    file = make_file(tmp_path)

    file.write({"b": {"token": "two"}, "a": {"token": "one"}})

    # Act
    text = file.path.read_text(encoding="utf-8")

    # Assert
    assert text.endswith("}\n")
    assert json.loads(text) == {
        "format": 1,
        "accounts": {"a": {"token": "one"}, "b": {"token": "two"}},
    }
    assert text.index('"a"') < text.index('"b"')
    assert "\n  " in text


@pytest.mark.integration
def test_a_failed_replace_keeps_the_old_file_and_leaves_no_temporary_file(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Show that a failed replace keeps the old file and leaves no temporary file."""
    # Arrange
    file = make_file(tmp_path)
    file.write({"alex": {"token": "made-up-token"}})
    original = file.path.read_bytes()

    def crash(*_arguments: object) -> None:
        message = "simulated crash"
        raise OSError(message)

    monkeypatch.setattr(os, "replace", crash)

    # Act / Assert
    with pytest.raises(OSError, match="simulated crash"):
        file.write({"lost": {"token": "update"}})

    assert file.path.read_bytes() == original
    assert sorted(path.name for path in file.directory.iterdir()) == ["accounts.json"]


@pytest.mark.integration
def test_a_failed_first_write_leaves_no_file(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Show that a failed first write leaves no file."""
    # Arrange
    file = make_file(tmp_path)

    def crash(*_arguments: object) -> None:
        message = "simulated crash"
        raise OSError(message)

    monkeypatch.setattr(os, "replace", crash)

    # Act / Assert
    with pytest.raises(OSError, match="simulated crash"):
        file.write({"alex": {"token": "made-up-token"}})

    assert list(file.directory.iterdir()) == []


@pytest.mark.integration
def test_locking_uses_the_shared_lock_file(tmp_path: Path) -> None:
    """Show that locking uses the shared lock file."""
    # Arrange
    file = make_file(tmp_path)

    # Act
    with file.locked():
        assert (file.directory / ".tokens.lock").exists()

    # Assert
    assert mode(file.directory / ".tokens.lock") == 0o600


@pytest.mark.integration
def test_a_held_lock_blocks_a_second_writer_with_a_clear_error(tmp_path: Path) -> None:
    """Show that a held lock blocks a second writer with a clear error."""
    # Arrange
    quick = LockSettings(timeout=0.2, poll_interval=0.01)
    first = make_file(tmp_path)
    second = make_file(tmp_path, lock=quick)

    # Act / Assert
    with first.locked(), pytest.raises(LockTimeoutError), second.locked():
        pass  # pragma: no cover  # never reached: the lock is held


@pytest.mark.integration
def test_writers_taking_turns_under_the_lock_lose_no_entry(tmp_path: Path) -> None:
    """Show that writers taking turns under the lock lose no entry."""
    # Arrange
    file = make_file(tmp_path)
    names = [f"user{number}" for number in range(8)]

    def add(name: str) -> None:
        with file.locked():
            entries = file.read()
            entries[name] = {"token": f"token-{name}"}
            file.write(entries)

    threads = [threading.Thread(target=add, args=(name,)) for name in names]
    for thread in threads:
        thread.start()

    # Act
    for thread in threads:
        thread.join()

    # Assert
    assert sorted(file.read()) == sorted(names)
