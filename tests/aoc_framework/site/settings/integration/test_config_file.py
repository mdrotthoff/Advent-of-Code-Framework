"""Integration tests: real files, concurrent first reads, and the other users code."""

from __future__ import annotations

# Standard libraries
import json
import threading
from typing import TYPE_CHECKING

# Third-party packages
import pytest

# Local application
from aoc_framework.site import settings
from aoc_framework.site.settings import (
    CONFIG_FILENAME,
    current_settings,
    wait_limit_for,
)
from aoc_framework.users.store import LockSettings

if TYPE_CHECKING:
    from collections.abc import Callable
    from pathlib import Path


@pytest.mark.integration
def test_two_threads_reading_from_a_missing_file_leave_one_complete_file(
    configured_data_dir: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Show that two threads reading from a missing file leave one complete file."""
    # a fake sleeper so that lock contention never really waits

    # Arrange
    monkeypatch.setattr(
        settings, "LOCK_SETTINGS", LockSettings(sleep=lambda _s: None, poll_interval=0)
    )
    barrier = threading.Barrier(2)
    results: list[object] = []

    def read() -> None:
        barrier.wait()
        settings.reset_settings_cache()
        results.append(current_settings())

    threads = [threading.Thread(target=read) for _ in range(2)]

    # Act
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()

    # Assert
    assert len(results) == 2
    assert results[0] == results[1]
    content = json.loads((configured_data_dir / CONFIG_FILENAME).read_text())
    assert set(content) == {"request_gap", "default_wait_limit", "contact_email"}
    assert [
        p.name for p in configured_data_dir.iterdir() if p.name.startswith(".")
    ] == [".tokens.lock"]


@pytest.mark.integration
def test_a_bad_wait_limit_in_the_accounts_file_affects_only_that_account(
    configured_data_dir: Path, write_account: Callable[..., Path]
) -> None:
    """Show that a bad wait limit in the accounts file affects only that account."""
    # Arrange
    from aoc_framework.users.registry import list_users  # noqa: PLC0415  # imported when the test runs

    write_account(configured_data_dir, "casey", "1111111", wait_limit="nonsense")
    write_account(configured_data_dir, "robin", "2222222", wait_limit=20)

    # Act / Assert
    assert wait_limit_for(name="casey") == 120.0
    assert wait_limit_for(name="robin") == 20.0
    # the accounts file is still a valid file for every other operation
    assert (configured_data_dir / "accounts.json").is_file()
    assert list_users() == [] or isinstance(list_users(), list)


@pytest.mark.integration
def test_the_settings_come_from_the_configured_data_folder(
    configured_data_dir: Path, write_config: Callable[..., Path]
) -> None:
    """Show that the settings come from the configured data folder."""
    # Act
    write_config(configured_data_dir, request_gap=4, default_wait_limit=15)

    # Assert
    assert current_settings().request_gap == 4.0
    assert wait_limit_for(name="anyone") == 15.0
