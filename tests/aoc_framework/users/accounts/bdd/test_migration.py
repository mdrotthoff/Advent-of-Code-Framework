"""BDD: the first read migrates the old files (scenarios 9 and 10, FR-026)."""

import contextlib

import pytest
from pytest_bdd import given, parsers, scenarios, then, when

from aoc_framework.users.accounts import AccountsFile
from aoc_framework.users.store_core import LockSettings, exclusive_lock

pytestmark = pytest.mark.bdd

scenarios("features/migration.feature")

TOKENS = {"alex": "made-up-token-one-0123456789", "sam": "made-up-token-two-0123456789"}
ACCOUNTS = {
    "alex": {
        "provider": "github",
        "account_name": "octocat",
        "account_id": "1001",
        "wait_limit": 90,
    },
    "sam": {"provider": "google", "account_name": "Sam Doe", "account_id": "1002"},
}


@given(
    parsers.parse(
        'the old token file and account file hold the accounts "{one}" and "{two}"'
    )
)
def the_old_files_hold_accounts(legacy_files, context, one: str, two: str) -> None:
    legacy_files.write(tokens=TOKENS, accounts=ACCOUNTS)
    context["before"] = legacy_files.hashes()
    context["names"] = sorted([one, two])


@given("the old token file is damaged")
def the_old_token_file_is_damaged(legacy_files) -> None:
    legacy_files.tokens_path.write_text("{nope", encoding="utf-8")


@given("another process holds the shared lock")
def another_process_holds_the_lock(configured_data_dir, request, context) -> None:
    stack = contextlib.ExitStack()
    request.addfinalizer(stack.close)
    stack.enter_context(
        exclusive_lock(
            path=configured_data_dir / ".tokens.lock", settings=LockSettings()
        )
    )
    context["stack"] = stack


@given("no combined account file exists")
@then("no combined account file exists")
def no_combined_file(configured_data_dir) -> None:
    assert not (configured_data_dir / "accounts.json").exists()


@when("the stored accounts are first read")
def the_accounts_are_first_read(configured_data_dir, capture, context) -> None:
    quick = LockSettings(timeout=0.2, poll_interval=0.01)
    file = AccountsFile(directory=configured_data_dir, lock=quick)
    context["file"] = file
    capture(file.read)


@when("the other process lets go and the accounts are read again")
def the_other_process_lets_go(context, capture) -> None:
    context["stack"].close()
    capture(context["file"].read)


@then(
    parsers.parse('the combined file holds "{one}" and "{two}" with all their details')
)
def the_combined_file_holds(read_accounts, one: str, two: str) -> None:
    entries = read_accounts()
    assert sorted(entries) == sorted([one, two])
    assert entries["alex"]["token"] == TOKENS["alex"]
    assert entries["alex"]["wait_limit"] == 90
    assert entries["sam"]["account_name"] == "Sam Doe"


@then("both old files are unchanged and still exist")
def the_old_files_are_unchanged(legacy_files, context) -> None:
    assert legacy_files.hashes() == context["before"]


@then("later reads use only the combined file")
def later_reads_use_the_combined_file(legacy_files, context) -> None:
    legacy_files.write(tokens={"intruder": "other-made-up-token"})
    assert sorted(context["file"].read()) == context["names"]


@then(parsers.parse('the accounts "{one}" and "{two}" come from the old files'))
def the_accounts_come_from_the_old_files(context, one: str, two: str) -> None:
    assert sorted(context["result"]) == sorted([one, two])
