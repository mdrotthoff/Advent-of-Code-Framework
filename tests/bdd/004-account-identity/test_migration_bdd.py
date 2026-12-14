"""BDD: the first read migrates the old files (scenarios 9 and 10, FR-026)."""

# Standard libraries
import contextlib
from collections.abc import Callable  # pytest-bdd reads annotations at run time
from pathlib import Path  # pytest-bdd reads annotations at run time
from typing import Any

# Third-party packages
import pytest
from pytest_bdd import given, parsers, scenarios, then, when

# Local application
from aoc_framework.users.accounts import AccountsFile
from aoc_framework.users.store_core import LockSettings, exclusive_lock
from tests.support.data_folder import (
    LegacyFiles,  # pytest-bdd reads annotations at run time
)

pytestmark = pytest.mark.bdd

scenarios("migration.feature")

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
def the_old_files_hold_accounts(
    legacy_files: LegacyFiles, context: dict[str, Any], one: str, two: str
) -> None:
    """Given the old token and account files hold <one> and <two>."""
    legacy_files.write(tokens=TOKENS, accounts=ACCOUNTS)
    context["before"] = legacy_files.hashes()
    context["names"] = sorted([one, two])


@given("the old token file is damaged")
def the_old_token_file_is_damaged(legacy_files: LegacyFiles) -> None:
    """Given the old token file is damaged."""
    legacy_files.tokens_path.write_text("{nope", encoding="utf-8")


@given("another process holds the shared lock")
def another_process_holds_the_lock(
    configured_data_dir: Path,
    request: pytest.FixtureRequest,
    context: dict[str, Any],
) -> None:
    """Given another process holds the shared lock."""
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
def no_combined_file(configured_data_dir: Path) -> None:
    """Given/Then no combined account file exists."""
    assert not (configured_data_dir / "accounts.json").exists()


@when("the stored accounts are first read")
def the_accounts_are_first_read(
    configured_data_dir: Path,
    capture: Callable[[Callable[[], object]], None],
    context: dict[str, Any],
) -> None:
    """When the stored accounts are first read."""
    quick = LockSettings(timeout=0.2, poll_interval=0.01)
    file = AccountsFile(directory=configured_data_dir, lock=quick)
    context["file"] = file
    capture(file.read)


@when("the other process lets go and the accounts are read again")
def the_other_process_lets_go(
    context: dict[str, Any], capture: Callable[[Callable[[], object]], None]
) -> None:
    """When the other process lets go and the accounts are read again."""
    context["stack"].close()
    capture(context["file"].read)


@then(
    parsers.parse('the combined file holds "{one}" and "{two}" with all their details')
)
def the_combined_file_holds(
    read_accounts: Callable[[], dict[str, object]], one: str, two: str
) -> None:
    """Then the combined file holds "<one>" and "<two>" with all their details."""
    entries = read_accounts()
    assert sorted(entries) == sorted([one, two])
    assert entries["alex"]["token"] == TOKENS["alex"]  # pyrefly: ignore[bad-index]  # read_accounts returns the raw document as dict[str, object]
    assert entries["alex"]["wait_limit"] == 90  # pyrefly: ignore[bad-index]  # read_accounts returns the raw document as dict[str, object]
    assert entries["sam"]["account_name"] == "Sam Doe"  # pyrefly: ignore[bad-index]  # read_accounts returns the raw document as dict[str, object]


@then("both old files are unchanged and still exist")
def the_old_files_are_unchanged(
    legacy_files: LegacyFiles, context: dict[str, Any]
) -> None:
    """Then both old files are unchanged and still exist."""
    assert legacy_files.hashes() == context["before"]


@then("later reads use only the combined file")
def later_reads_use_the_combined_file(
    legacy_files: LegacyFiles, context: dict[str, Any]
) -> None:
    """Then later reads use only the combined file."""
    legacy_files.write(tokens={"intruder": "other-made-up-token"})
    assert sorted(context["file"].read()) == context["names"]


@then(parsers.parse('the accounts "{one}" and "{two}" come from the old files'))
def the_accounts_come_from_the_old_files(
    context: dict[str, Any], one: str, two: str
) -> None:
    """Then the accounts "<one>" and "<two>" come from the old files."""
    assert sorted(context["result"]) == sorted([one, two])
