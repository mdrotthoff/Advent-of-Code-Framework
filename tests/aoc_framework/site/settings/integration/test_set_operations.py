"""Integration tests: the settings operations against real files and threads."""

from __future__ import annotations

# Standard libraries
import json
import threading
from typing import TYPE_CHECKING

# Third-party packages
import pytest

# Local application
from aoc_framework import site  # noqa: F401  # imported for its effect, not its name
from aoc_framework.site import settings
from aoc_framework.site.settings import (
    CONFIG_FILENAME,
    reload_settings,
    set_contact_email,
    set_request_gap,
    set_wait_limit,
    wait_limit_for,
)
from aoc_framework.users import registry
from aoc_framework.users.store import (
    AccountRecord,
    AccountStore,
    LockSettings,
    TokenStore,
)

if TYPE_CHECKING:
    from collections.abc import Callable
    from pathlib import Path


def fast_locks(monkeypatch: pytest.MonkeyPatch) -> None:
    """Use a fake sleeper so that lock contention never really waits."""
    fake = LockSettings(sleep=lambda _s: None, poll_interval=0)
    monkeypatch.setattr(settings, "LOCK_SETTINGS", fake)
    monkeypatch.setattr(registry, "LOCK_SETTINGS", fake)


def run_together(*actions: Callable[[], None]) -> None:
    """Run each action in its own thread, released at the same moment."""
    barrier = threading.Barrier(len(actions))

    def wrap(action: Callable[[], None]) -> Callable[[], None]:
        def run() -> None:
            barrier.wait()
            action()

        return run

    threads = [threading.Thread(target=wrap(a)) for a in actions]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()


@pytest.mark.integration
def test_two_threads_setting_different_keys_both_land(
    configured_data_dir: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Show that two threads setting different keys both land."""
    # Arrange
    fast_locks(monkeypatch)
    settings.reset_settings_cache()

    # Act
    run_together(
        lambda: set_request_gap(seconds=6),
        lambda: set_contact_email(address="two@example.org"),
    )

    # Assert
    data = json.loads((configured_data_dir / CONFIG_FILENAME).read_text())
    assert (data["request_gap"], data["contact_email"]) == (6.0, "two@example.org")
    assert reload_settings().request_gap == 6.0


@pytest.mark.integration
def test_two_threads_setting_two_accounts_both_land(
    configured_data_dir: Path,
    write_account: Callable[..., Path],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Show that two threads setting two accounts both land."""
    # Arrange
    fast_locks(monkeypatch)
    tokens = TokenStore(directory=configured_data_dir)
    for name, account_id in (("alice", "111"), ("bob", "222")):
        tokens.add(name=name)
        write_account(configured_data_dir, name, account_id)

    # Act
    run_together(
        lambda: set_wait_limit(name="alice", seconds=11),
        lambda: set_wait_limit(name="bob", seconds=22),
    )

    # Assert
    reload_settings()
    assert (wait_limit_for(name="alice"), wait_limit_for(name="bob")) == (11.0, 22.0)


@pytest.mark.integration
def test_a_later_verified_account_record_keeps_the_limit(
    configured_data_dir: Path, write_account: Callable[..., Path]
) -> None:
    """Show that a later verified account record keeps the limit."""
    # Arrange
    TokenStore(directory=configured_data_dir).add(name="alice")
    write_account(configured_data_dir, "alice", "111")
    set_wait_limit(name="alice", seconds=33)
    record: AccountRecord = {
        "provider": "github",
        "account_name": "renamed",
        "account_id": "111",
    }

    # Act
    AccountStore(directory=configured_data_dir).record_verified(
        name="alice", record=record
    )

    # Assert
    assert reload_settings() is not None
    assert wait_limit_for(name="alice") == 33.0
