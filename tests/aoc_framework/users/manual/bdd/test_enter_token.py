"""BDD: manual token entry (US3, FR-013 to FR-015)."""

import logging

import pytest
from pytest_bdd import given, parsers, scenarios, then, when

from aoc_framework.users.manual import enter_token
from aoc_framework.users.registration import Registration

pytestmark = pytest.mark.bdd

scenarios("features/enter_token.feature")


@given("an interactive terminal with a display")
def an_interactive_terminal_with_a_display(terminal) -> None:
    assert terminal is None


@given("there is no interactive terminal")
def there_is_no_interactive_terminal(set_tty) -> None:
    set_tty(False)


@given("Advent of Code cannot be reached")
def advent_of_code_cannot_be_reached(fake_owner_of) -> None:
    fake_owner_of.failure = OSError("down")


@given(parsers.parse('Advent of Code knows the token "{token}" as "{owner}"'))
def the_site_knows(fake_owner_of, token: str, owner: str) -> None:
    fake_owner_of.owners[token] = owner


@given(
    parsers.parse('the account "{name}" holds token "{token}" recorded as "{owner}"')
)
def an_account(write_accounts, context, name: str, token: str, owner: str) -> None:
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
    capture, fake_prompt, fake_owner_of, context, request, token: str
) -> None:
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
def the_account_is_registered(context, read_accounts, name: str) -> None:
    result = context["result"]
    assert isinstance(result, Registration)
    assert result.name == name
    assert name in read_accounts()


@then(parsers.parse('the result shows only the local name and the account "{account}"'))
def the_result_shows(context, account: str) -> None:
    result = context["result"]
    assert result.account.describe() == account
    assert context["token"] not in repr(result)


@then("the token was never shown")
def the_token_was_never_shown(context) -> None:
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
def exactly_n_accounts(read_accounts, count: int) -> None:
    assert len(read_accounts()) == count


@then("the prompt was never used")
def the_prompt_was_never_used(context) -> None:
    assert context["prompt"].prompts == []
