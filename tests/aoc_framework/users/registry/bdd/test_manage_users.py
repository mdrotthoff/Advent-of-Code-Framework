"""BDD: managing users safely (US1-3, US1-4, US2-1, US2-1a, US2-3, FR-008/9/20)."""

import pytest
from pytest_bdd import given, parsers, scenarios, then, when

from aoc_framework.users.registry import (
    add_user,
    get_user,
    list_users,
    remove_user,
)
from aoc_framework.users.store import AccountStore

pytestmark = pytest.mark.bdd

scenarios("features/manage_users.feature")

TOKENS = {"alex": "aaaa1111aaaa1111", "sam": "bbbb2222bbbb2222"}
ACCOUNTS = {
    "alex": {"provider": "github", "account_name": "octocat", "account_id": "111"},
    "sam": {"provider": "google", "account_name": "sam", "account_id": "222"},
}


@given(parsers.parse('the token of "{name}" has been verified as account "{owner}"'))
def the_token_has_been_verified(configured_data_dir, name: str, owner: str) -> None:
    provider, account_name, account_id = owner.split(".")
    AccountStore(directory=configured_data_dir).record_verified(
        name=name,
        record={
            "provider": provider,
            "account_name": account_name,
            "account_id": account_id,
        },
    )


@given("two verified users with cached data", target_fixture="folders")
def two_verified_users_with_cached_data(configured_data_dir):
    accounts = AccountStore(directory=configured_data_dir)
    folders = {}
    for name, token in TOKENS.items():
        add_user(name=name, token=token)
        accounts.record_verified(name=name, record=ACCOUNTS[name])
        folder = configured_data_dir / ACCOUNTS[name]["account_id"]
        folder.mkdir()
        (folder / "2025_01_input.txt").write_text(f"{name}-input", encoding="utf-8")
        folders[name] = folder
    return folders


@when(parsers.parse('the owner asks for the user "{name}"'))
def the_owner_asks_for_the_user(capture, fake_owner_of, name: str) -> None:
    capture(lambda: get_user(name=name, owner_of=fake_owner_of))


@when("the owner asks for no user at all")
def the_owner_asks_for_no_user(capture) -> None:
    capture(lambda: get_user(name=""))


@when(parsers.parse('the owner adds the user "{name}" with token "{token}"'))
def the_owner_adds_the_user(capture, name: str, token: str) -> None:
    capture(lambda: add_user(name=name, token=token))


@when("the owner lists the users", target_fixture="listing")
def the_owner_lists_the_users():
    return list_users()


@when(parsers.parse('the owner removes the user "{name}"'))
def the_owner_removes_the_user(name: str) -> None:
    remove_user(name=name)


@when(
    parsers.parse(
        'the owner removes the user "{name}" and asks for the data to be deleted'
    )
)
def the_owner_removes_the_user_and_data(name: str) -> None:
    remove_user(name=name, purge_data=True)


@then(parsers.parse('the user "{name}" is listed'))
def the_user_is_listed(name: str) -> None:
    assert name in [summary.name for summary in list_users()]


@then(parsers.parse('only the user "{name}" is listed'))
def only_the_user_is_listed(name: str) -> None:
    assert [summary.name for summary in list_users()] == [name]


@then("Advent of Code was never contacted")
def advent_of_code_was_never_contacted(fake_owner_of, loopback_advent) -> None:
    assert fake_owner_of.calls == []
    assert loopback_advent.requests == []


@then(
    parsers.parse(
        '"{name}" is shown as provider "{provider}", account name "{account}", '
        'account id "{account_id}"'
    )
)
def is_shown_with_details(listing, name, provider, account, account_id) -> None:
    summary = next(item for item in listing if item.name == name)
    assert summary.account is not None
    assert (
        summary.account.provider,
        summary.account.account_name,
        summary.account.account_id,
    ) == (provider, account, account_id)


@then(parsers.parse('"{name}" is shown as not yet verified'))
def is_shown_as_not_yet_verified(listing, name: str) -> None:
    summary = next(item for item in listing if item.name == name)
    assert summary.account is None


@then("the listing shows no token")
def the_listing_shows_no_token(listing) -> None:
    assert all(token not in repr(listing) for token in TOKENS.values())


@then(parsers.parse('the token of "{name}" is unchanged'))
def the_token_is_unchanged(configured_data_dir, name: str) -> None:
    text = (configured_data_dir / "accounts.json").read_text(encoding="utf-8")
    assert TOKENS[name] in text


@then("the cached data of both users is still there")
def the_cached_data_of_both_is_still_there(folders) -> None:
    assert all((folder / "2025_01_input.txt").exists() for folder in folders.values())


@then(parsers.parse('the cached data of "{name}" is gone'))
def the_cached_data_is_gone(folders, name: str) -> None:
    assert not folders[name].exists()


@then(parsers.parse('the cached data of "{name}" is still there'))
def the_cached_data_is_still_there(folders, name: str) -> None:
    assert (folders[name] / "2025_01_input.txt").exists()
