"""Unit tests for the readers of feature 001's two files (feature 004)."""

from __future__ import annotations

# Standard libraries
import json
import logging
from typing import TYPE_CHECKING

# Third-party packages
import pytest

# Local application
from aoc_framework.users import legacy
from aoc_framework.users.errors import DamagedTokenFileError
from aoc_framework.users.legacy import LegacyAccounts, LegacyTokens
from aoc_framework.users.redaction import TokenRedactionFilter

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


@pytest.mark.unit
def test_reading_tokens_masks_each_non_empty_token(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Show that reading registers every non-empty token and skips the empty one."""
    # Arrange
    token_filter = TokenRedactionFilter()
    monkeypatch.setattr(legacy, "TOKEN_FILTER", token_filter)
    (tmp_path / "tokens.json").write_text(
        json.dumps({"alex": "made-up-token-1", "sam": ""})
    )
    record = logging.LogRecord(
        "aocd.utils", logging.INFO, __file__, 1, "made-up-token-1 and ''", (), None
    )

    # Act
    LegacyTokens(directory=tmp_path).read()
    token_filter.filter(record)

    # Assert
    assert record.getMessage() == "...en-1 and ''"
    assert token_filter._tokens == {"made-up-token-1"}  # noqa: SLF001  # no getter
