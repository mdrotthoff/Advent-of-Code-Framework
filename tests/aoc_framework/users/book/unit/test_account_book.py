"""Unit tests for the account book: one atomic write per operation (feature 004)."""

from __future__ import annotations

# Standard libraries
import logging
from typing import TYPE_CHECKING

# Third-party packages
import pytest

# Local application
from aoc_framework.users.accounts import AccountsFile
from aoc_framework.users.book import AccountBook
from aoc_framework.users.errors import (
    AccountAlreadyRegisteredError,
    AccountMismatchError,
    DuplicateTokenError,
    InvalidUserNameError,
    NameInUseError,
    UnknownUserError,
)
from aoc_framework.users.models import AccountDetails
from aoc_framework.users.redaction import TOKEN_FILTER

if TYPE_CHECKING:
    from collections.abc import Callable, Mapping
    from pathlib import Path

    from aoc_framework.users.accounts import Entry

TOKEN = "made-up-token-new-0123456789"
OTHER = "made-up-token-other-0123456789"
OCTOCAT = AccountDetails(provider="github", account_name="octocat", account_id="1001")
RECORD = OCTOCAT.to_record()


@pytest.fixture
def writes(monkeypatch: pytest.MonkeyPatch) -> list[dict[str, object]]:
    """Record every write of the combined file while still performing it."""
    seen: list[dict[str, object]] = []
    real = AccountsFile.write

    def spy(self: AccountsFile, data: Mapping[str, Entry]) -> None:
        seen.append(dict(data))
        real(self, data)

    monkeypatch.setattr(AccountsFile, "write", spy)
    return seen


@pytest.fixture
def book(configured_data_dir: Path) -> AccountBook:
    """Return an account book over the test's data folder."""
    return AccountBook(directory=configured_data_dir)


@pytest.mark.unit
def test_register_writes_exactly_once(
    book: AccountBook, writes: list[dict[str, object]]
) -> None:
    """Show that register writes exactly once."""
    # Act
    book.register(details=OCTOCAT, token=TOKEN)

    # Assert
    assert len(writes) == 1


@pytest.mark.unit
def test_register_registers_the_token_for_redaction(book: AccountBook) -> None:
    """Show that register registers the token for redaction."""
    # Arrange
    TOKEN_FILTER.clear()

    # Act
    book.register(details=OCTOCAT, token=TOKEN)

    # Assert
    record = logging.LogRecord("aocd", logging.INFO, __file__, 1, TOKEN, (), None)
    TOKEN_FILTER.filter(record)
    assert TOKEN not in record.getMessage()


@pytest.mark.unit
def test_the_result_and_the_book_never_show_the_token(book: AccountBook) -> None:
    """Show that the result and the book never show the token."""
    # Act
    result = book.register(details=OCTOCAT, token=TOKEN)

    # Assert
    assert TOKEN not in repr(result)
    assert TOKEN not in repr(book)


@pytest.mark.unit
def test_a_refused_registration_writes_nothing(
    book: AccountBook,
    write_accounts: Callable[[Mapping[str, Mapping[str, object]]], Path],
    writes: list[dict[str, object]],
) -> None:
    """Show that a refused registration writes nothing."""
    # Arrange
    write_accounts({"github-octocat": {"token": OTHER}})
    writes.clear()

    # Act / Assert
    with pytest.raises(NameInUseError):
        book.register(details=OCTOCAT, token=TOKEN)

    assert writes == []


@pytest.mark.unit
def test_rename_moves_the_whole_entry_in_one_write(
    book: AccountBook,
    write_accounts: Callable[[Mapping[str, Mapping[str, object]]], Path],
    read_accounts: Callable[[], dict[str, object]],
    writes: list[dict[str, object]],
) -> None:
    """Show that rename moves the whole entry in one write."""
    # Arrange
    write_accounts(
        {"uat-a": {"token": TOKEN, **RECORD, "wait_limit": 45, "note": "kept"}}
    )

    # Act
    book.rename(name="uat-a", new_name="github-octocat")

    # Assert
    assert read_accounts() == {
        "github-octocat": {"token": TOKEN, **RECORD, "wait_limit": 45, "note": "kept"}
    }
    assert len(writes) == 1


@pytest.mark.unit
def test_rename_refuses_an_unknown_name_listing_the_known_ones(
    book: AccountBook,
    write_accounts: Callable[[Mapping[str, Mapping[str, object]]], Path],
) -> None:
    """Show that rename refuses an unknown name listing the known ones."""
    # Arrange
    write_accounts({"uat-a": {"token": TOKEN}})

    # Act / Assert
    with pytest.raises(UnknownUserError) as caught:
        book.rename(name="ghost", new_name="github-octocat")

    assert "uat-a" in str(caught.value)


@pytest.mark.unit
def test_rename_refuses_a_name_that_is_used(
    book: AccountBook,
    write_accounts: Callable[[Mapping[str, Mapping[str, object]]], Path],
    writes: list[dict[str, object]],
) -> None:
    """Show that rename refuses a name that is used."""
    # Arrange
    write_accounts({"uat-a": {"token": TOKEN}, "taken": {"token": OTHER}})
    writes.clear()

    # Act / Assert
    with pytest.raises(NameInUseError):
        book.rename(name="uat-a", new_name="taken")

    assert writes == []


@pytest.mark.unit
def test_rename_refuses_an_invalid_name(
    book: AccountBook,
    write_accounts: Callable[[Mapping[str, Mapping[str, object]]], Path],
) -> None:
    """Show that rename refuses an invalid name."""
    # Arrange
    write_accounts({"uat-a": {"token": TOKEN}})

    # Act / Assert
    with pytest.raises(InvalidUserNameError):
        book.rename(name="uat-a", new_name="Not Allowed")


@pytest.mark.unit
def test_remove_entry_deletes_token_and_account_together(
    book: AccountBook,
    write_accounts: Callable[[Mapping[str, Mapping[str, object]]], Path],
    read_accounts: Callable[[], dict[str, object]],
    writes: list[dict[str, object]],
) -> None:
    """Show that remove entry deletes token and account together."""
    # Arrange
    write_accounts({"a": {"token": TOKEN, **RECORD}, "b": {"token": OTHER}})

    # Act
    book.remove_entry(name="a")

    # Assert
    assert read_accounts() == {"b": {"token": OTHER}}
    assert len(writes) == 1


@pytest.mark.unit
def test_remove_entry_refuses_an_unknown_name(
    book: AccountBook,
    write_accounts: Callable[[Mapping[str, Mapping[str, object]]], Path],
) -> None:
    """Show that remove entry refuses an unknown name."""
    # Arrange
    write_accounts({"a": {"token": TOKEN}})

    # Act / Assert
    with pytest.raises(UnknownUserError):
        book.remove_entry(name="ghost")


SAM = AccountDetails(provider="google", account_name="Sam Doe", account_id="1002")


@pytest.mark.unit
def test_refresh_replaces_the_token_and_records_the_account_in_one_write(
    book: AccountBook,
    write_accounts: Callable[[Mapping[str, Mapping[str, object]]], Path],
    read_accounts: Callable[[], dict[str, object]],
    writes: list[dict[str, object]],
) -> None:
    """Show that refresh replaces the token and records the account in one write."""
    # Arrange
    write_accounts({"alex": {"token": OTHER, **RECORD, "wait_limit": 45}})
    writes.clear()

    # Act
    book.refresh(name="alex", details=OCTOCAT, token=TOKEN)

    # Assert
    assert read_accounts() == {"alex": {"token": TOKEN, **RECORD, "wait_limit": 45}}
    assert len(writes) == 1


@pytest.mark.unit
def test_refresh_of_a_never_verified_entry_records_the_account_under_its_name(
    book: AccountBook,
    write_accounts: Callable[[Mapping[str, Mapping[str, object]]], Path],
    read_accounts: Callable[[], dict[str, object]],
) -> None:
    """Show that refreshing a never verified entry records it under its name."""
    # Arrange
    write_accounts({"alex": {"token": OTHER}})

    # Act
    book.refresh(name="alex", details=OCTOCAT, token=TOKEN)

    # Assert
    assert read_accounts() == {"alex": {"token": TOKEN, **RECORD}}


@pytest.mark.unit
def test_refresh_refuses_a_token_held_by_another_entry_first(
    book: AccountBook,
    write_accounts: Callable[[Mapping[str, Mapping[str, object]]], Path],
    writes: list[dict[str, object]],
) -> None:
    """Show that refresh refuses a token held by another entry first."""
    # Arrange
    write_accounts(
        {"alex": {"token": OTHER, **RECORD}, "sam": {"token": TOKEN, **SAM.to_record()}}
    )
    writes.clear()

    # Act / Assert
    with pytest.raises(DuplicateTokenError):
        book.refresh(name="alex", details=SAM, token=TOKEN)

    assert writes == []


@pytest.mark.unit
def test_refresh_refuses_an_account_held_by_another_name(
    book: AccountBook,
    write_accounts: Callable[[Mapping[str, Mapping[str, object]]], Path],
) -> None:
    """Show that refresh refuses an account held by another name."""
    # Arrange
    write_accounts(
        {"alex": {"token": OTHER}, "sam": {"token": "third-made-up-token", **RECORD}}
    )

    # Act / Assert
    with pytest.raises(AccountAlreadyRegisteredError):
        book.refresh(name="alex", details=OCTOCAT, token=TOKEN)


@pytest.mark.unit
def test_refresh_refuses_a_different_account_unless_allowed(
    book: AccountBook,
    write_accounts: Callable[[Mapping[str, Mapping[str, object]]], Path],
    read_accounts: Callable[[], dict[str, object]],
) -> None:
    """Show that refresh refuses a different account unless allowed."""
    # Arrange
    write_accounts({"alex": {"token": OTHER, **RECORD}})

    # Act / Assert
    with pytest.raises(AccountMismatchError):
        book.refresh(name="alex", details=SAM, token=TOKEN)
    book.refresh(name="alex", details=SAM, token=TOKEN, allow_owner_change=True)

    assert read_accounts() == {"alex": {"token": TOKEN, **SAM.to_record()}}


@pytest.mark.unit
def test_refresh_refuses_an_unknown_name(
    book: AccountBook,
    write_accounts: Callable[[Mapping[str, Mapping[str, object]]], Path],
) -> None:
    """Show that refresh refuses an unknown name."""
    # Arrange
    write_accounts({"alex": {"token": OTHER}})

    # Act / Assert
    with pytest.raises(UnknownUserError):
        book.refresh(name="ghost", details=OCTOCAT, token=TOKEN)


@pytest.mark.unit
def test_entries_returns_a_snapshot_without_writing(
    book: AccountBook,
    write_accounts: Callable[[Mapping[str, Mapping[str, object]]], Path],
    writes: list[dict[str, object]],
) -> None:
    """Show that entries returns a snapshot without writing."""
    # Arrange
    write_accounts({"a": {"token": TOKEN}})
    writes.clear()

    entries = book.entries()

    # Act
    entries["b"] = {"token": OTHER}

    # Assert
    assert list(book.entries()) == ["a"]
    assert writes == []
