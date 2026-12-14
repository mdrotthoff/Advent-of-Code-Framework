"""Integration test: each registration result applied to a real combined file."""

from __future__ import annotations

# Standard libraries
from typing import TYPE_CHECKING

# Third-party packages
import pytest

# Local application
from aoc_framework.users.accounts import AccountsFile
from aoc_framework.users.book import AccountBook
from aoc_framework.users.errors import DuplicateTokenError, NameInUseError
from aoc_framework.users.models import AccountDetails
from aoc_framework.users.registration import Outcome

if TYPE_CHECKING:
    from collections.abc import Callable, Mapping
    from pathlib import Path

TOKEN = "made-up-token-new-0123456789"
OTHER = "made-up-token-other-0123456789"
OCTOCAT = AccountDetails(provider="github", account_name="octocat", account_id="1001")
RECORD = OCTOCAT.to_record()


@pytest.fixture
def book(configured_data_dir: Path) -> AccountBook:
    """Return an account book over the test's data folder."""
    return AccountBook(directory=configured_data_dir)


@pytest.mark.integration
def test_create_writes_one_new_entry(
    book: AccountBook, read_accounts: Callable[[], dict[str, object]]
) -> None:
    """Show that create writes one new entry."""
    # Act
    result = book.register(details=OCTOCAT, token=TOKEN)

    # Assert
    assert (result.name, result.outcome) == ("github-octocat", Outcome.CREATED)
    assert read_accounts() == {"github-octocat": {"token": TOKEN, **RECORD}}


@pytest.mark.integration
def test_replace_token_changes_only_the_token_and_the_account_details(
    book: AccountBook,
    write_accounts: Callable[[Mapping[str, Mapping[str, object]]], Path],
    read_accounts: Callable[[], dict[str, object]],
) -> None:
    """Show that replace token changes only the token and the account details."""
    # Arrange
    write_accounts(
        {
            "legacy": {
                "token": OTHER,
                **RECORD,
                "account_name": "old-name",
                "wait_limit": 45,
            }
        }
    )

    # Act
    result = book.register(details=OCTOCAT, token=TOKEN)

    # Assert
    assert (result.name, result.outcome) == ("legacy", Outcome.TOKEN_REPLACED)
    assert read_accounts() == {"legacy": {"token": TOKEN, **RECORD, "wait_limit": 45}}


@pytest.mark.integration
def test_adopt_renames_the_entry_and_records_the_account(
    book: AccountBook,
    write_accounts: Callable[[Mapping[str, Mapping[str, object]]], Path],
    read_accounts: Callable[[], dict[str, object]],
) -> None:
    """Show that adopt renames the entry and records the account."""
    # Arrange
    write_accounts({"uat-a": {"token": TOKEN, "note": "kept"}})

    # Act
    result = book.register(details=OCTOCAT, token=TOKEN)

    # Assert
    assert (result.name, result.outcome) == ("github-octocat", Outcome.ADOPTED)
    assert read_accounts() == {
        "github-octocat": {"token": TOKEN, "note": "kept", **RECORD}
    }


@pytest.mark.integration
def test_record_account_keeps_the_name(
    book: AccountBook,
    write_accounts: Callable[[Mapping[str, Mapping[str, object]]], Path],
    read_accounts: Callable[[], dict[str, object]],
) -> None:
    """Show that record account keeps the name."""
    # Arrange
    write_accounts({"github-octocat": {"token": TOKEN}})

    # Act
    result = book.register(details=OCTOCAT, token=TOKEN)

    # Assert
    assert (result.name, result.outcome) == ("github-octocat", Outcome.ADOPTED)
    assert read_accounts() == {"github-octocat": {"token": TOKEN, **RECORD}}


@pytest.mark.integration
@pytest.mark.parametrize(
    ("entries", "error"),
    [
        (
            {"legacy": {"token": OTHER, **RECORD}, "thief": {"token": TOKEN}},
            DuplicateTokenError,
        ),
        ({"github-octocat": {"token": OTHER}}, NameInUseError),
    ],
)
def test_a_refusal_leaves_the_file_byte_for_byte(
    book: AccountBook,
    write_accounts: Callable[..., Path],
    entries: dict[str, dict[str, object]],
    error: type[Exception],
    configured_data_dir: Path,
) -> None:
    """Show that a refusal leaves the file byte for byte."""
    # Arrange
    path = write_accounts(entries)
    before = path.read_bytes()

    # Act / Assert
    with pytest.raises(error):
        book.register(details=OCTOCAT, token=TOKEN)

    assert path.read_bytes() == before
    assert AccountsFile(directory=configured_data_dir).read().keys() == entries.keys()
