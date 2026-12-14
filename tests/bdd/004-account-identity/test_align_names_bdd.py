"""BDD: names match accounts and can be aligned (US2, FR-017 to FR-021)."""

# Standard libraries
import contextlib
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
from aoc_framework.users import UserSummary, registry
from aoc_framework.users.registry import (
    align_user_name,
    check_token,
    list_users,
    remove_user,
)
from aoc_framework.users.store_core import LockSettings, exclusive_lock
from tests.support.fake_owner import (
    OwnerFake,  # pytest-bdd reads annotations at run time
)

pytestmark = pytest.mark.bdd

scenarios("align_names.feature")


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
        'the account "{name}" holds token "{token}" recorded as "{owner}" '
        "with the wait limit {limit:d}"
    )
)
def an_account_with_a_limit(
    write_accounts: Callable[[Mapping[str, Mapping[str, object]]], Path],
    context: dict[str, Any],
    name: str,
    token: str,
    owner: str,
    limit: int,
) -> None:
    """Given the account <name> holds <token> recorded as <owner>, limit <limit>."""
    entries = context.setdefault("entries", {})
    entries[name] = entry_for(token=token, owner=owner, wait_limit=limit)
    write_accounts(entries)


@given(
    parsers.parse('the account "{name}" holds token "{token}" recorded as "{owner}"')
)
def an_account(
    write_accounts: Callable[[Mapping[str, Mapping[str, object]]], Path],
    context: dict[str, Any],
    name: str,
    token: str,
    owner: str,
) -> None:
    """Given the account "<name>" holds token "<token>" recorded as "<owner>"."""
    entries = context.setdefault("entries", {})
    entries[name] = entry_for(token=token, owner=owner)
    write_accounts(entries)


@given(parsers.parse('a never-verified entry "{name}" holds token "{token}"'))
def a_never_verified_entry(
    write_accounts: Callable[[Mapping[str, Mapping[str, object]]], Path],
    context: dict[str, Any],
    name: str,
    token: str,
) -> None:
    """Given a never-verified entry "<name>" holds token "<token>"."""
    entries = context.setdefault("entries", {})
    entries[name] = {"token": token}
    write_accounts(entries)


@given(parsers.parse('the cached data of account "{account_id}" exists'))
def cached_data_exists(
    configured_data_dir: Path, context: dict[str, Any], account_id: str
) -> None:
    """Given the cached data of account "<account_id>" exists."""
    folder = configured_data_dir / account_id / "2025"
    folder.mkdir(parents=True)
    (folder / "2025_01_input.txt").write_text("made-up input", encoding="utf-8")
    context["cache_before"] = (folder / "2025_01_input.txt").read_bytes()


@given(parsers.parse('Advent of Code now reports that token as "{owner}"'))
def the_site_reports(
    fake_owner_of: OwnerFake, context: dict[str, Any], owner: str
) -> None:
    """Given Advent of Code now reports that token as "<owner>"."""
    token = next(iter(context["entries"].values()))["token"]
    fake_owner_of.owners[token] = owner


@given("another process holds the shared lock")
def another_process_holds_the_lock(
    configured_data_dir: Path,
    request: pytest.FixtureRequest,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Given another process holds the shared lock."""
    monkeypatch.setattr(
        registry, "LOCK_SETTINGS", LockSettings(timeout=0.2, poll_interval=0.01)
    )
    stack = contextlib.ExitStack()
    request.addfinalizer(stack.close)
    stack.enter_context(
        exclusive_lock(
            path=configured_data_dir / ".tokens.lock", settings=LockSettings()
        )
    )


@when("the owner lists the accounts")
def the_owner_lists(context: dict[str, Any]) -> None:
    """When the owner lists the accounts."""
    context["listing"] = list_users()


@when(parsers.parse('the owner aligns "{name}"'))
def the_owner_aligns(
    capture: Callable[[Callable[[], object]], None],
    configured_data_dir: Path,
    context: dict[str, Any],
    name: str,
) -> None:
    """When the owner aligns "<name>"."""
    path = configured_data_dir / "accounts.json"
    context["file_before"] = path.read_bytes() if path.exists() else None
    capture(lambda: align_user_name(name=name))


@when(parsers.parse('the owner checks the token of "{name}"'))
def the_owner_checks(
    capture: Callable[[Callable[[], object]], None], fake_owner_of: OwnerFake, name: str
) -> None:
    """When the owner checks the token of "<name>"."""
    capture(lambda: check_token(name=name, owner_of=fake_owner_of))


@when(parsers.parse('the owner removes "{name}"'))
def the_owner_removes(name: str) -> None:
    """When the owner removes "<name>"."""
    remove_user(name=name)


def summary(context: dict[str, Any], name: str) -> UserSummary:
    """Return the listed summary of ``name`` (listing again when not yet listed)."""
    listing = context.get("listing") or list_users()
    return next(item for item in listing if item.name == name)


@then(
    parsers.parse(
        '"{name}" is shown with the account "{account}" and id "{account_id}"'
    )
)
def is_shown_with(
    context: dict[str, Any], name: str, account: str, account_id: str
) -> None:
    """Then "<name>" is shown with the account "<account>" and id "<account_id>"."""
    item = summary(context, name)
    assert item.account is not None
    assert item.account.describe() == account
    assert item.account.account_id == account_id


@then(parsers.parse('"{name}" is marked as not matching'))
def is_not_matching(context: dict[str, Any], name: str) -> None:
    """Then "<name>" is marked as not matching."""
    context["listing"] = list_users()
    item = summary(context, name)
    assert item.matches_account is False
    assert item.needs_sign_in is False


@then(parsers.parse('"{name}" is shown as needing sign-in'))
def needs_sign_in(context: dict[str, Any], name: str) -> None:
    """Then "<name>" is shown as needing sign-in."""
    item = summary(context, name)
    assert item.needs_sign_in is True
    assert item.matches_account is False
    assert item.account is None


@then("no listed token appears anywhere")
def no_listed_token(context: dict[str, Any]) -> None:
    """Then no listed token appears anywhere."""
    assert "t0k3n0ne0123456789" not in repr(context["listing"])


@then(
    parsers.parse(
        'the entry is now named "{name}" with its token, account and wait limit {limit}'
    )
)
def entry_is_now(
    read_accounts: Callable[[], dict[str, object]],
    context: dict[str, Any],
    name: str,
    limit: str,
) -> None:
    """Then the entry is now named <name> with its token, account and wait limit."""
    entry = read_accounts()[name]
    assert entry["token"].startswith("t0k3n")  # pyrefly: ignore[bad-index]  # read_accounts returns the raw document as dict[str, object]
    assert {"provider", "account_name", "account_id"} <= set(entry)  # pyrefly: ignore[bad-argument-type]  # read_accounts returns the raw document as dict[str, object]
    if limit == "none":
        assert "wait_limit" not in entry  # pyrefly: ignore[not-iterable]  # read_accounts returns the raw document as dict[str, object]
    else:
        assert entry["wait_limit"] == int(limit)  # pyrefly: ignore[bad-index]  # read_accounts returns the raw document as dict[str, object]
    assert context["result"].new == name
    assert context["result"].changed is True


@then(parsers.parse('no entry named "{name}" exists'))
def no_entry_named(read_accounts: Callable[[], dict[str, object]], name: str) -> None:
    """Then no entry named "<name>" exists."""
    assert name not in read_accounts()


@then(parsers.parse('the cached data of account "{account_id}" is unchanged'))
def cached_data_unchanged(
    configured_data_dir: Path, context: dict[str, Any], account_id: str
) -> None:
    """Then the cached data of account "<account_id>" is unchanged."""
    path = configured_data_dir / account_id / "2025" / "2025_01_input.txt"
    assert path.read_bytes() == context["cache_before"]


@then("the answer is that nothing changed")
def nothing_changed_answer(context: dict[str, Any]) -> None:
    """Then the answer is that nothing changed."""
    assert context["result"].changed is False
    assert context["result"].old == context["result"].new


@then("the stored file is exactly as it was")
def stored_file_as_it_was(configured_data_dir: Path, context: dict[str, Any]) -> None:
    """Then the stored file is exactly as it was."""
    assert (configured_data_dir / "accounts.json").read_bytes() == context[
        "file_before"
    ]


@then(parsers.parse('"{name}" is still the local name and is recorded as "{account}"'))
def still_the_name(
    read_accounts: Callable[[], dict[str, object]], name: str, account: str
) -> None:
    """Then "<name>" is still the local name and is recorded as "<account>"."""
    entry = read_accounts()[name]
    assert f"{entry['provider']}/{entry['account_name']}" == account  # pyrefly: ignore[bad-index]  # read_accounts returns the raw document as dict[str, object]


@then(parsers.parse('the account "{name}" is still recorded as "{owner}"'))
def account_still_recorded(
    read_accounts: Callable[[], dict[str, object]], name: str, owner: str
) -> None:
    """Then the account "<name>" is still recorded as "<owner>"."""
    provider, account_name, account_id = owner.split(".")
    entry = read_accounts()[name]
    assert (entry["provider"], entry["account_name"], entry["account_id"]) == (  # pyrefly: ignore[bad-index]  # read_accounts returns the raw document as dict[str, object]
        provider,
        account_name,
        account_id,
    )
