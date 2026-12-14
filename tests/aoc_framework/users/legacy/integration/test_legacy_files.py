"""Integration test: both old files read from a real data folder (feature 004)."""

from __future__ import annotations

# Standard libraries
from typing import TYPE_CHECKING

# Third-party packages
import pytest

# Local application
from aoc_framework.users.legacy import LegacyAccounts, LegacyTokens

if TYPE_CHECKING:
    from pathlib import Path

    from tests.support.data_folder import LegacyFiles


@pytest.mark.integration
def test_both_old_files_read_back_and_are_left_untouched(
    configured_data_dir: Path, legacy_files: LegacyFiles
) -> None:
    """Show that both old files read back and are left untouched."""
    # Arrange
    legacy_files.write(
        tokens={"alex": "made-up-token"},
        accounts={
            "alex": {"provider": "github", "account_name": "a", "account_id": "1"}
        },
    )
    before = legacy_files.hashes()

    # Act / Assert
    assert LegacyTokens(directory=configured_data_dir).read() == {
        "alex": "made-up-token"
    }
    assert list(LegacyAccounts(directory=configured_data_dir).read()) == ["alex"]
    assert legacy_files.hashes() == before
