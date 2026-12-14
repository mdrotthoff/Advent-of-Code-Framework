"""BDD: every change to a stored account is one atomic write (FR-016, 018, 020)."""

# Standard libraries
import contextlib
import os
from collections.abc import (  # pytest-bdd reads annotations at run time
    Callable,
    Mapping,
)
from pathlib import Path  # pytest-bdd reads annotations at run time
from typing import Any

# Third-party packages
import pytest
from pytest_bdd import given, parsers, scenarios, then, when

# Local application
from aoc_framework.users.accounts import AccountsFile, Entry
from aoc_framework.users.book import AccountBook
from aoc_framework.users.models import AccountDetails
from aoc_framework.users.store_core import LockSettings, exclusive_lock

pytestmark = pytest.mark.bdd

scenarios("one_write.feature")

QUICK = LockSettings(timeout=0.2, poll_interval=0.01)


def entry_for(
    *, token: str, owner: str, wait_limit: int | None = None
) -> dict[str, object]:
    """Build the stored entry of a verified account from ``provider.name.id``."""
    provider, account_name, account_id = owner.split(".")
    entry: dict[str, object] = {
        "token": token,
        "provider": provider,
        "account_name": account_name,
        "account_id": account_id,
    }
    if wait_limit is not None:
        entry["wait_limit"] = wait_limit
    return entry


@given(
    parsers.parse(
        'the stored entry "{name}" holds token "{token}" recorded as "{owner}" '
        "with the wait limit {limit:d}"
    )
)
def a_stored_entry_with_limit(
    write_accounts: Callable[[Mapping[str, Mapping[str, object]]], Path],
    context: dict[str, Any],
    name: str,
    token: str,
    owner: str,
    limit: int,
) -> None:
    """Given the stored entry <name> holds <token> as <owner>, limit <limit>."""
    entries = context.setdefault("entries", {})
    entries[name] = entry_for(token=token, owner=owner, wait_limit=limit)
    context["path"] = write_accounts(entries)


@given(
    parsers.parse(
        'the stored entry "{name}" holds token "{token}" recorded as "{owner}"'
    )
)
def a_stored_entry(
    write_accounts: Callable[[Mapping[str, Mapping[str, object]]], Path],
    context: dict[str, Any],
    name: str,
    token: str,
    owner: str,
) -> None:
    """Given the stored entry "<name>" holds token "<token>" recorded as "<owner>"."""
    entries = context.setdefault("entries", {})
    entries[name] = entry_for(token=token, owner=owner)
    context["path"] = write_accounts(entries)


@given("the next replacement of the file will be interrupted")
def the_next_replacement_is_interrupted(monkeypatch: pytest.MonkeyPatch) -> None:
    """Given the next replacement of the file will be interrupted."""

    def interrupt(*_arguments: object) -> None:
        message = "simulated interruption"
        raise OSError(message)

    monkeypatch.setattr(os, "replace", interrupt)


@given("another process holds the shared lock")
def another_process_holds_the_lock(
    configured_data_dir: Path, request: pytest.FixtureRequest
) -> None:
    """Given another process holds the shared lock."""
    stack = contextlib.ExitStack()
    request.addfinalizer(stack.close)
    stack.enter_context(
        exclusive_lock(
            path=configured_data_dir / ".tokens.lock", settings=LockSettings()
        )
    )


@pytest.fixture
def book(configured_data_dir: Path) -> AccountBook:
    """A book with a short lock wait, so a busy lock fails quickly."""
    return AccountBook(directory=configured_data_dir, lock=QUICK)


@pytest.fixture
def write_count(monkeypatch: pytest.MonkeyPatch) -> list[object]:
    """Count the writes of the combined file while still performing them."""
    seen: list[object] = []
    real = AccountsFile.write

    def spy(self: AccountsFile, data: Mapping[str, Entry]) -> None:
        seen.append(dict(data))
        real(self, data)

    monkeypatch.setattr(AccountsFile, "write", spy)
    return seen


@when(parsers.parse('the owner registers the account "{owner}" with token "{token}"'))
def the_owner_registers(
    book: AccountBook,
    write_count: list[object],
    capture: Callable[[Callable[[], object]], None],
    owner: str,
    token: str,
) -> None:
    """When the owner registers the account "<owner>" with token "<token>"."""
    provider, account_name, account_id = owner.split(".")
    details = AccountDetails(
        provider=provider, account_name=account_name, account_id=account_id
    )
    capture(lambda: book.register(details=details, token=token))


@when(parsers.parse('the owner renames "{old}" to "{new}"'))
def the_owner_renames(
    book: AccountBook,
    capture: Callable[[Callable[[], object]], None],
    context: dict[str, Any],
    configured_data_dir: Path,
    old: str,
    new: str,
) -> None:
    """When the owner renames "<old>" to "<new>"."""
    path = configured_data_dir / "accounts.json"
    context["before"] = path.read_bytes()
    capture(lambda: book.rename(name=old, new_name=new))


@when(parsers.parse('the owner removes the entry "{name}"'))
def the_owner_removes(book: AccountBook, name: str) -> None:
    """When the owner removes the entry "<name>"."""
    book.remove_entry(name=name)


@then("the file was written once")
def the_file_was_written_once(write_count: list[object]) -> None:
    """Then the file was written once."""
    assert len(write_count) == 1


@then(parsers.parse('the entry "{name}" holds the token and the whole account'))
def the_entry_is_whole(
    read_accounts: Callable[[], dict[str, object]], name: str
) -> None:
    """Then the entry "<name>" holds the token and the whole account."""
    entry = read_accounts()[name]
    assert entry["token"]  # pyrefly: ignore[bad-index]  # read_accounts returns the raw document as dict[str, object]
    assert {"provider", "account_name", "account_id"} <= set(entry)  # pyrefly: ignore[bad-argument-type]  # read_accounts returns the raw document as dict[str, object]


@then(parsers.parse('the entry "{name}" has the wait limit {limit:d}'))
def the_entry_has_the_limit(
    read_accounts: Callable[[], dict[str, object]], name: str, limit: int
) -> None:
    """Then the entry "<name>" has the wait limit <limit>."""
    assert read_accounts()[name]["wait_limit"] == limit  # pyrefly: ignore[bad-index]  # read_accounts returns the raw document as dict[str, object]


@then(parsers.parse('no entry named "{name}" exists'))
def no_entry_named(read_accounts: Callable[[], dict[str, object]], name: str) -> None:
    """Then no entry named "<name>" exists."""
    assert name not in read_accounts()


@then(parsers.parse('the entry "{name}" is unchanged'))
def the_entry_is_unchanged(
    read_accounts: Callable[[], dict[str, object]],
    context: dict[str, Any],
    name: str,
) -> None:
    """Then the entry "<name>" is unchanged."""
    assert read_accounts()[name] == context["entries"][name]


@then("the change fails")
def the_change_fails(context: dict[str, Any]) -> None:
    """Then the change fails."""
    assert isinstance(context["error"], OSError)


@then("the stored file is exactly as it was")
def the_file_is_as_it_was(context: dict[str, Any], configured_data_dir: Path) -> None:
    """Then the stored file is exactly as it was."""
    assert (configured_data_dir / "accounts.json").read_bytes() == context["before"]


@then("no temporary file is left behind")
def no_temporary_file(configured_data_dir: Path) -> None:
    """Then no temporary file is left behind."""
    names = sorted(
        path.name
        for path in configured_data_dir.iterdir()
        if path.name != ".tokens.lock"
    )
    assert names == ["accounts.json"]
