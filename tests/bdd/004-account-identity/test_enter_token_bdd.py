"""BDD: manual token entry (US3, FR-013 to FR-015)."""

# Standard libraries
import logging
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
from aoc_framework.users.manual import enter_token
from aoc_framework.users.registration import Registration
from tests.support.fake_owner import (
    OwnerFake,  # pytest-bdd reads annotations at run time
)
from tests.support.users_cli import (
    FakePrompt,  # pytest-bdd reads annotations at run time
)

pytestmark = pytest.mark.bdd

scenarios("enter_token.feature")


@given("an interactive terminal with a display")
def an_interactive_terminal_with_a_display(terminal: None) -> None:
    """Given an interactive terminal with a display."""
    assert terminal is None


@given("there is no interactive terminal")
def there_is_no_interactive_terminal(set_tty: Callable[[bool], None]) -> None:
    """Given there is no interactive terminal."""
    set_tty(False)


@given("Advent of Code cannot be reached")
def advent_of_code_cannot_be_reached(fake_owner_of: OwnerFake) -> None:
    """Given Advent of Code cannot be reached."""
    fake_owner_of.failure = OSError("down")


@given(parsers.parse('Advent of Code knows the token "{token}" as "{owner}"'))
def the_site_knows(fake_owner_of: OwnerFake, token: str, owner: str) -> None:
    """Given Advent of Code knows the token "<token>" as "<owner>"."""
    fake_owner_of.owners[token] = owner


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
    provider, account_name, account_id = owner.split(".")
    entries = context.setdefault("entries", {})
    entries[name] = {
        "token": token,
        "provider": provider,
        "account_name": account_name,
        "account_id": account_id,
    }
    write_accounts(entries)


@when(parsers.parse('the owner enters the token "{token}"'))
def the_owner_enters(
    capture: Callable[[Callable[[], object]], None],
    fake_prompt: Callable[..., FakePrompt],
    fake_owner_of: OwnerFake,
    context: dict[str, Any],
    request: pytest.FixtureRequest,
    token: str,
) -> None:
    """When the owner enters the token "<token>"."""
    caplog = request.getfixturevalue("caplog")
    capsys = request.getfixturevalue("capsys")
    prompt = fake_prompt(token)
    context["prompt"] = prompt
    context["token"] = token.strip()
    with caplog.at_level(logging.DEBUG):
        capture(lambda: enter_token(prompt=prompt, owner_of=fake_owner_of))
    captured = capsys.readouterr()
    context["output"] = captured.out + captured.err + caplog.text


@then(parsers.parse('the account is registered as "{name}"'))
def the_account_is_registered(
    context: dict[str, Any],
    read_accounts: Callable[[], dict[str, object]],
    name: str,
) -> None:
    """Then the account is registered as "<name>"."""
    result = context["result"]
    assert isinstance(result, Registration)
    assert result.name == name
    assert name in read_accounts()


@then(parsers.parse('the result shows only the local name and the account "{account}"'))
def the_result_shows(context: dict[str, Any], account: str) -> None:
    """Then the result shows only the local name and the account "<account>"."""
    result = context["result"]
    assert result.account.describe() == account
    assert context["token"] not in repr(result)


@then("the token was never shown")
def the_token_was_never_shown(context: dict[str, Any]) -> None:
    """Then the token was never shown."""
    token = context["token"]
    assert token not in context["output"]
    error = context.get("error")
    if error is not None:
        assert token not in str(error)
        assert token not in repr(error)
    result = context.get("result")
    if result is not None:
        assert token not in repr(result)


@then(parsers.parse("exactly {count:d} account is stored"))
@then(parsers.parse("exactly {count:d} accounts are stored"))
def exactly_n_accounts(
    read_accounts: Callable[[], dict[str, object]], count: int
) -> None:
    """Then/Then exactly <count> account is stored."""
    assert len(read_accounts()) == count


@then("the prompt was never used")
def the_prompt_was_never_used(context: dict[str, Any]) -> None:
    """Then the prompt was never used."""
    assert context["prompt"].prompts == []
