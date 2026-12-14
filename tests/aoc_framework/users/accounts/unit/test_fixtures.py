"""Tests of the shared fixtures for the combined account file (feature 004, T003)."""

from __future__ import annotations

# Standard libraries
import json
import stat
from typing import TYPE_CHECKING

# Third-party packages
import pytest

# Local application
# None

if TYPE_CHECKING:
    from collections.abc import Callable
    from pathlib import Path

    from tests.support.data_folder import LegacyFiles
    from tests.support.users_cli import FakePrompt


@pytest.mark.unit
def test_legacy_files_write_owner_only_json_and_stable_hashes(
    legacy_files: LegacyFiles,
) -> None:
    """Show that legacy files write owner only json and stable hashes."""
    # Act
    legacy_files.write(
        tokens={"alex": "made-up-token"},
        accounts={
            "alex": {"provider": "github", "account_name": "a", "account_id": "1"}
        },
    )

    # Assert
    assert json.loads(legacy_files.tokens_path.read_text()) == {"alex": "made-up-token"}
    assert stat.S_IMODE(legacy_files.tokens_path.stat().st_mode) == 0o600
    assert stat.S_IMODE(legacy_files.users_path.stat().st_mode) == 0o600
    assert legacy_files.hashes() == legacy_files.hashes()
    assert set(legacy_files.hashes()) == {"tokens.json", "users.json"}


@pytest.mark.unit
def test_legacy_files_write_only_the_files_asked_for(legacy_files: LegacyFiles) -> None:
    """Show that legacy files write only the files asked for."""
    # Act
    legacy_files.write(tokens={"alex": "made-up-token"})

    # Assert
    assert set(legacy_files.hashes()) == {"tokens.json"}
    assert not legacy_files.users_path.exists()


@pytest.mark.unit
def test_read_accounts_returns_nothing_without_a_file(
    read_accounts: Callable[[], dict[str, object]],
) -> None:
    """Show that read accounts returns nothing without a file."""
    # Act / Assert
    assert read_accounts() == {}


@pytest.mark.unit
def test_read_accounts_reads_a_combined_file(
    read_accounts: Callable[[], dict[str, object]], configured_data_dir: Path
) -> None:
    """Show that read accounts reads a combined file."""
    # Arrange
    entry = {
        "token": "made-up",
        "provider": "github",
        "account_name": "a",
        "account_id": "1",
    }

    # Act
    (configured_data_dir / "accounts.json").write_text(
        json.dumps({"format": 1, "accounts": {"github-a": entry}})
    )

    # Assert
    assert read_accounts() == {"github-a": entry}


@pytest.mark.unit
def test_fake_prompt_returns_scripted_values_and_records_only_prompts(
    fake_prompt: Callable[..., FakePrompt],
) -> None:
    """Show that fake prompt returns scripted values and records only prompts."""
    # Act
    prompt = fake_prompt("first", "second")

    # Assert
    assert prompt("Token: ") == "first"
    assert prompt("Again: ") == "second"
    assert prompt.prompts == ["Token: ", "Again: "]


@pytest.mark.unit
def test_fake_prompt_fails_when_called_more_often_than_scripted(
    fake_prompt: Callable[..., FakePrompt],
) -> None:
    """Show that fake prompt fails when called more often than scripted."""
    # Arrange
    prompt = fake_prompt("only")
    prompt("Token: ")

    # Act / Assert
    with pytest.raises(AssertionError, match="more often than scripted"):
        prompt("Token: ")
