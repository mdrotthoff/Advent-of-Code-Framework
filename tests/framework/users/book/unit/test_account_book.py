"""Unit tests for the account book: one atomic write per operation (feature 004)."""

import logging
from typing import TYPE_CHECKING

import pytest

from framework.users.accounts import AccountsFile
from framework.users.book import AccountBook
from framework.users.errors import (
    InvalidUserNameError,
    NameInUseError,
    UnknownUserError,
)
from framework.users.models import AccountDetails
from framework.users.redaction import TOKEN_FILTER

if TYPE_CHECKING:
    from collections.abc import Mapping
    from pathlib import Path

    from framework.users.accounts import Entry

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
def test_register_writes_exactly_once(book: AccountBook, writes) -> None:
    book.register(details=OCTOCAT, token=TOKEN)

    assert len(writes) == 1


@pytest.mark.unit
def test_register_registers_the_token_for_redaction(book: AccountBook) -> None:
    TOKEN_FILTER.clear()

    book.register(details=OCTOCAT, token=TOKEN)

    record = logging.LogRecord("aocd", logging.INFO, __file__, 1, TOKEN, (), None)
    TOKEN_FILTER.filter(record)
    assert TOKEN not in record.getMessage()


@pytest.mark.unit
def test_the_result_and_the_book_never_show_the_token(book: AccountBook) -> None:
    result = book.register(details=OCTOCAT, token=TOKEN)

    assert TOKEN not in repr(result)
    assert TOKEN not in repr(book)


@pytest.mark.unit
def test_a_refused_registration_writes_nothing(
    book: AccountBook, write_accounts, writes
) -> None:
    write_accounts({"github-octocat": {"token": OTHER}})
    writes.clear()

    with pytest.raises(NameInUseError):
        book.register(details=OCTOCAT, token=TOKEN)

    assert writes == []


@pytest.mark.unit
def test_rename_moves_the_whole_entry_in_one_write(
    book: AccountBook, write_accounts, read_accounts, writes
) -> None:
    write_accounts(
        {"uat-a": {"token": TOKEN, **RECORD, "wait_limit": 45, "note": "kept"}}
    )

    book.rename(name="uat-a", new_name="github-octocat")

    assert read_accounts() == {
        "github-octocat": {"token": TOKEN, **RECORD, "wait_limit": 45, "note": "kept"}
    }
    assert len(writes) == 1


@pytest.mark.unit
def test_rename_refuses_an_unknown_name_listing_the_known_ones(
    book: AccountBook, write_accounts
) -> None:
    write_accounts({"uat-a": {"token": TOKEN}})

    with pytest.raises(UnknownUserError) as caught:
        book.rename(name="ghost", new_name="github-octocat")

    assert "uat-a" in str(caught.value)


@pytest.mark.unit
def test_rename_refuses_a_name_that_is_used(
    book: AccountBook, write_accounts, writes
) -> None:
    write_accounts({"uat-a": {"token": TOKEN}, "taken": {"token": OTHER}})
    writes.clear()

    with pytest.raises(NameInUseError):
        book.rename(name="uat-a", new_name="taken")

    assert writes == []


@pytest.mark.unit
def test_rename_refuses_an_invalid_name(book: AccountBook, write_accounts) -> None:
    write_accounts({"uat-a": {"token": TOKEN}})

    with pytest.raises(InvalidUserNameError):
        book.rename(name="uat-a", new_name="Not Allowed")


@pytest.mark.unit
def test_remove_entry_deletes_token_and_account_together(
    book: AccountBook, write_accounts, read_accounts, writes
) -> None:
    write_accounts({"a": {"token": TOKEN, **RECORD}, "b": {"token": OTHER}})

    book.remove_entry(name="a")

    assert read_accounts() == {"b": {"token": OTHER}}
    assert len(writes) == 1


@pytest.mark.unit
def test_remove_entry_refuses_an_unknown_name(
    book: AccountBook, write_accounts
) -> None:
    write_accounts({"a": {"token": TOKEN}})

    with pytest.raises(UnknownUserError):
        book.remove_entry(name="ghost")
