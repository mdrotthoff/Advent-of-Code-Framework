"""Unit tests for the default lock of the old-file readers (behavior file review)."""

from __future__ import annotations

# Standard libraries
from typing import TYPE_CHECKING

# Third-party packages
import pytest

# Local application
from aoc_framework.users.legacy import LegacyAccounts, LegacyTokens
from aoc_framework.users.store_core import DEFAULT_LOCK_TIMEOUT, LockSettings

if TYPE_CHECKING:
    from pathlib import Path


@pytest.mark.unit
@pytest.mark.parametrize("reader_class", [LegacyTokens, LegacyAccounts])
def test_a_reader_without_lock_settings_waits_five_seconds(
    tmp_path: Path, reader_class: type[LegacyTokens | LegacyAccounts]
) -> None:
    """Show that a reader built without lock settings uses the five second default."""
    # Act
    reader = reader_class(directory=tmp_path)

    # Assert
    assert reader._lock == LockSettings()  # noqa: SLF001  # the setting has no getter
    assert reader._lock.timeout == DEFAULT_LOCK_TIMEOUT == 5.0  # noqa: SLF001
