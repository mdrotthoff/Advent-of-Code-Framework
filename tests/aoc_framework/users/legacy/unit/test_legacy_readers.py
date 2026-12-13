"""Unit tests for the readers of feature 001's two files (feature 004)."""

import json
from typing import TYPE_CHECKING

import pytest

from aoc_framework.users.errors import DamagedTokenFileError
from aoc_framework.users.legacy import LegacyAccounts, LegacyTokens

if TYPE_CHECKING:
    from pathlib import Path

RECORD = {"provider": "github", "account_name": "octocat", "account_id": "1001"}


@pytest.mark.unit
def test_the_token_reader_reads_names_and_tokens(tmp_path: Path) -> None:
    """Show that the token reader reads names and tokens."""
    # Arrange
    reader = LegacyTokens(directory=tmp_path)
    (tmp_path / "tokens.json").write_text(json.dumps({"alex": "made-up", "sam": ""}))

    # Act / Assert
    assert reader.read() == {"alex": "made-up", "sam": ""}
    assert reader.path.name == "tokens.json"


@pytest.mark.unit
@pytest.mark.parametrize("content", [{"Bad Name": "x"}, {"alex": 5}, []])
def test_the_token_reader_rejects_what_the_old_store_rejected(
    tmp_path: Path, content: object
) -> None:
    """Show that the token reader rejects what the old store rejected."""
    # Arrange
    (tmp_path / "tokens.json").write_text(json.dumps(content))

    # Act / Assert
    with pytest.raises(DamagedTokenFileError):
        LegacyTokens(directory=tmp_path).read()


@pytest.mark.unit
def test_the_account_reader_reads_records(tmp_path: Path) -> None:
    """Show that the account reader reads records."""
    # Arrange
    reader = LegacyAccounts(directory=tmp_path)
    (tmp_path / "users.json").write_text(
        json.dumps({"alex": {**RECORD, "wait_limit": 5}})
    )

    # Act / Assert
    assert reader.read() == {"alex": {**RECORD, "wait_limit": 5}}
    assert reader.path.name == "users.json"


@pytest.mark.unit
@pytest.mark.parametrize(
    "content",
    [
        {"alex": {"provider": "github"}},
        {"Bad Name": RECORD},
        {"alex": {**RECORD, "provider": "x"}},
    ],
)
def test_the_account_reader_rejects_what_the_old_store_rejected(
    tmp_path: Path, content: object
) -> None:
    """Show that the account reader rejects what the old store rejected."""
    # Arrange
    (tmp_path / "users.json").write_text(json.dumps(content))

    # Act / Assert
    with pytest.raises(DamagedTokenFileError):
        LegacyAccounts(directory=tmp_path).read()
