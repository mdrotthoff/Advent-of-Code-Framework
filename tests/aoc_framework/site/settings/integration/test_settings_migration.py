"""The settings reader migrates the old files on its first read (feature 004)."""

from __future__ import annotations

# Standard libraries
import json
import logging
from typing import TYPE_CHECKING

# Third-party packages
import pytest

# Local application
from aoc_framework.site.settings import DEFAULT_WAIT_LIMIT, wait_limit_for

if TYPE_CHECKING:
    from pathlib import Path

    from tests.support.data_folder import LegacyFiles

SECRET = "made-up-token-0123456789abcdef"
RECORD = {"provider": "github", "account_name": "casey", "account_id": "1111111"}


@pytest.mark.integration
def test_the_first_settings_read_creates_the_combined_file(
    configured_data_dir: Path, legacy_files: LegacyFiles
) -> None:
    """Show that the first settings read creates the combined file."""
    # Arrange
    legacy_files.write(
        tokens={"casey": SECRET, "robin": ""},
        accounts={"casey": {**RECORD, "wait_limit": 15}},
    )
    before = legacy_files.hashes()

    # Act / Assert
    assert wait_limit_for(name="casey") == 15.0
    assert wait_limit_for(name="robin") == DEFAULT_WAIT_LIMIT

    assert (configured_data_dir / "accounts.json").is_file()
    assert legacy_files.hashes() == before


@pytest.mark.integration
def test_a_damaged_old_file_gives_the_defaults_and_creates_nothing(
    configured_data_dir: Path,
    legacy_files: LegacyFiles,
    caplog: pytest.LogCaptureFixture,
) -> None:
    """Show that a damaged old file gives the defaults and creates nothing."""
    # Arrange
    legacy_files.write(tokens={"casey": SECRET})
    legacy_files.users_path.write_text("{ broken", encoding="utf-8")

    # Act
    with caplog.at_level(logging.WARNING):
        limit = wait_limit_for(name="casey")

    # Assert
    assert limit == DEFAULT_WAIT_LIMIT
    assert any("damaged" in record.getMessage() for record in caplog.records)
    assert SECRET not in "".join(record.getMessage() for record in caplog.records)
    assert not (configured_data_dir / "accounts.json").exists()
    assert json.loads(legacy_files.tokens_path.read_text()) == {"casey": SECRET}
