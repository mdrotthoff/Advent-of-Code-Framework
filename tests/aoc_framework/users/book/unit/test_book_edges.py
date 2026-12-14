"""Unit tests for the edges of the account book: names, damage and masking."""

from __future__ import annotations

# Standard libraries
import logging
from typing import TYPE_CHECKING, cast

# Third-party packages
import pytest

# Local application
from aoc_framework.users.book import AccountBook, derived_name_of
from aoc_framework.users.errors import DamagedTokenFileError, NameNotDerivableError
from aoc_framework.users.models import AccountDetails
from aoc_framework.users.redaction import TOKEN_FILTER

if TYPE_CHECKING:
    from collections.abc import Callable, Mapping
    from pathlib import Path

    from aoc_framework.users.accounts import Entry

OCTOCAT = AccountDetails(provider="github", account_name="octocat", account_id="1001")


@pytest.fixture
def book(configured_data_dir: Path) -> AccountBook:
    """Return an account book over the test's data folder."""
    return AccountBook(directory=configured_data_dir)


@pytest.mark.unit
def test_an_entry_whose_provider_cannot_be_used_gives_no_derived_name() -> None:
    """Show that an entry with an unusable provider raises NameNotDerivableError."""
    # Arrange
    entries = {
        "alex": cast(
            "Entry",
            {
                "token": "made-up-token",
                "provider": "unknown",
                "account_name": "octocat",
                "account_id": "1001",
            },
        )
    }

    # Act / Assert
    with pytest.raises(NameNotDerivableError):
        derived_name_of(entries=entries, name="alex")


@pytest.mark.unit
def test_a_damaged_file_stops_the_listing_and_is_left_alone(
    book: AccountBook, configured_data_dir: Path
) -> None:
    """Show that a damaged file raises DamagedTokenFileError and stays unchanged."""
    # Arrange
    path = configured_data_dir / "accounts.json"
    path.write_text("not json", encoding="utf-8")

    # Act / Assert
    with pytest.raises(DamagedTokenFileError):
        book.entries()

    assert path.read_text(encoding="utf-8") == "not json"


@pytest.mark.unit
def test_refresh_registers_the_new_token_for_redaction(
    book: AccountBook,
    write_accounts: Callable[[Mapping[str, Mapping[str, object]]], Path],
) -> None:
    """Show that refresh registers the new token with the redaction filter."""
    # Arrange
    token = "made-up-refreshed-token-0123"
    write_accounts({"alex": {"token": "made-up-old-token-0123"}})
    TOKEN_FILTER.clear()

    # Act
    book.refresh(name="alex", details=OCTOCAT, token=token)

    # Assert
    record = logging.LogRecord("aocd", logging.INFO, __file__, 1, token, (), None)
    TOKEN_FILTER.filter(record)
    assert token not in record.getMessage()
