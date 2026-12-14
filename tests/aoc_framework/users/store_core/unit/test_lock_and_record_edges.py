"""Unit tests for the lock retry and the string checks of an account record."""

from __future__ import annotations

# Standard libraries
import fcntl
import os
from typing import TYPE_CHECKING

# Third-party packages
import pytest

# Local application
from aoc_framework.users.store_core import LockSettings, check_record, exclusive_lock

if TYPE_CHECKING:
    from pathlib import Path

GOOD = {"provider": "github", "account_name": "octocat", "account_id": "1001"}


@pytest.mark.unit
def test_a_lock_that_becomes_free_while_waiting_is_taken(tmp_path: Path) -> None:
    """Show that the lock is taken after a wait, with no error before the deadline."""
    # Arrange
    path = tmp_path / "lock"
    holder = os.open(path, os.O_RDWR | os.O_CREAT, 0o600)
    fcntl.flock(holder, fcntl.LOCK_EX)
    sleeps: list[float] = []

    def release_while_sleeping(seconds: float) -> None:
        sleeps.append(seconds)
        os.close(holder)

    settings = LockSettings(
        timeout=5.0,
        poll_interval=0.25,
        clock=lambda: 0.0,
        sleep=release_while_sleeping,
    )
    ran = False

    # Act
    with exclusive_lock(path=path, settings=settings):
        ran = True

    # Assert
    assert ran
    assert sleeps == [0.25]


@pytest.mark.unit
@pytest.mark.parametrize("field", ["provider", "account_name"])
@pytest.mark.parametrize("value", [None, 5, ["github"]])
def test_a_provider_or_account_name_that_is_not_text_is_invalid(
    field: str, value: object
) -> None:
    """Show that a provider or account name that is not text gives None."""
    # Act / Assert
    assert check_record(record={**GOOD, field: value}) is None
