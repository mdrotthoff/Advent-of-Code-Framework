"""BDD: sign in creates the account under a derived name (US1, FR-009 to FR-015)."""

import pytest
from pytest_bdd import given, parsers, scenarios, then, when

from aoc_framework.users.acquire import sign_in
from aoc_framework.users.registration import Registration
from aoc_framework.users.registry import check_token

pytestmark = pytest.mark.bdd

scenarios("features/sign_in.feature")


@given("an interactive terminal with a display")
def an_interactive_terminal_with_a_display(terminal) -> None:
    assert terminal is None


@given(
    parsers.parse('the owner signs in with token "{token}" which belongs to "{owner}"')
)
def the_owner_signs_in_with(fake_driver_factory, fake_owner_of, token, owner) -> None:
    fake_driver_factory.sign_in(token=token, polls_before_cookie=2)
    fake_owner_of.owners[token] = owner


@given("the owner never signs in")
def the_owner_never_signs_in(fake_driver_factory) -> None:
    fake_driver_factory.sign_in(token=None)


@given("the owner closes the browser before signing in")
def the_owner_closes_the_browser(fake_driver_factory) -> None:
    fake_driver_factory.sign_in(token=None, gone=True)


@given("there is no interactive terminal")
def there_is_no_interactive_terminal(set_tty) -> None:
    set_tty(False)


@given("there is no display")
def there_is_no_display(monkeypatch) -> None:
    monkeypatch.delenv("DISPLAY", raising=False)
    monkeypatch.delenv("WAYLAND_DISPLAY", raising=False)


@given(
    parsers.parse('the account "{name}" holds token "{token}" recorded as "{owner}"')
)
def an_account_holds_a_token(
    configured_data_dir, write_accounts, context, name, token, owner
) -> None:
    provider, account_name, account_id = owner.split(".")
    entries = context.setdefault("entries", {})
    entries[name] = {
        "token": token,
        "provider": provider,
        "account_name": account_name,
        "account_id": account_id,
    }
    write_accounts(entries)


@given(parsers.parse('a never-verified entry "{name}" holds token "{token}"'))
def a_never_verified_entry(write_accounts, context, name: str, token: str) -> None:
    entries = context.setdefault("entries", {})
    entries[name] = {"token": token}
    write_accounts(entries)


@when("the owner signs in")
def the_owner_signs_in_step(
    capture, fake_driver_factory, fake_sleep, fake_owner_of, request
) -> None:
    capsys = request.getfixturevalue("capsys")
    capture(
        lambda: sign_in(
            driver_factory=fake_driver_factory,
            sleep=fake_sleep,
            owner_of=fake_owner_of,
        )
    )
    captured = capsys.readouterr()
    request.getfixturevalue("context")["output"] = captured.out + captured.err


@when(parsers.parse('the owner checks the token of "{name}"'))
def the_owner_checks_the_token(capture, fake_owner_of, name: str) -> None:
    capture(lambda: check_token(name=name, owner_of=fake_owner_of))


@then(parsers.parse('the account is created as "{name}"'))
@then(parsers.parse('the account is registered as "{name}"'))
def the_account_is_named(context, read_accounts, name: str) -> None:
    result = context["result"]
    assert isinstance(result, Registration)
    assert result.name == name
    assert name in read_accounts()


@then(
    parsers.parse(
        'the entry "{name}" holds the token "{token}" and the account "{account}"'
    )
)
def the_entry_holds(read_accounts, name: str, token: str, account: str) -> None:
    entry = read_accounts()[name]
    assert entry["token"] == token
    assert f"{entry['provider']}/{entry['account_name']}" == account


@then("the result shows no token")
def the_result_shows_no_token(context, fake_driver_factory) -> None:
    token = fake_driver_factory.driver.token
    assert token not in repr(context["result"])
    assert token not in context["output"]


@then(parsers.parse('the account "{name}" is still recorded as "{owner}"'))
def the_account_is_still(read_accounts, name: str, owner: str) -> None:
    provider, account_name, account_id = owner.split(".")
    entry = read_accounts()[name]
    assert (entry["provider"], entry["account_name"], entry["account_id"]) == (
        provider,
        account_name,
        account_id,
    )


@then(parsers.parse('the token of "{name}" is "{token}"'))
def the_token_is(read_accounts, name: str, token: str) -> None:
    assert read_accounts()[name]["token"] == token


@then(parsers.parse("exactly {count:d} account is stored"))
@then(parsers.parse("exactly {count:d} accounts are stored"))
def exactly_n_accounts(read_accounts, count: int) -> None:
    assert len(read_accounts()) == count


@then(parsers.parse('no entry named "{name}" exists'))
def no_entry_named(read_accounts, name: str) -> None:
    assert name not in read_accounts()


@then("the browser was closed")
def the_browser_was_closed(fake_driver_factory) -> None:
    assert fake_driver_factory.driver.quit_calls == 1


@then("no browser was started")
def no_browser_was_started(fake_driver_factory) -> None:
    assert fake_driver_factory.calls == 0
