"""BDD: assisted login with a fake browser (US3-1, US3-3..US3-8, FR-010..FR-016)."""

import pytest
from pytest_bdd import given, parsers, scenarios, then, when

from framework.users.acquire import refresh_token
from framework.users.store import AccountStore, TokenStore

pytestmark = pytest.mark.bdd

scenarios("features/assisted_login.feature")


@given("an interactive terminal with a display")
def an_interactive_terminal_with_a_display(terminal) -> None:
    assert terminal is None


@given(
    parsers.parse('the owner signs in with token "{token}" which belongs to "{owner}"')
)
def the_owner_signs_in(fake_driver_factory, fake_owner_of, token, owner) -> None:
    fake_driver_factory.sign_in(token=token, polls_before_cookie=2)
    fake_owner_of.owners[token] = owner


@given("the owner never signs in")
def the_owner_never_signs_in(fake_driver_factory) -> None:
    fake_driver_factory.sign_in(token=None)


@given("the owner closes the browser before signing in")
def the_owner_closes_the_browser(fake_driver_factory) -> None:
    fake_driver_factory.sign_in(token=None, gone=True)


@given("Advent of Code cannot be reached")
def advent_of_code_cannot_be_reached(fake_owner_of) -> None:
    fake_owner_of.failure = OSError("down")


@given("there is no interactive terminal")
def there_is_no_interactive_terminal(set_tty) -> None:
    set_tty(False)


@given("there is no display")
def there_is_no_display(monkeypatch) -> None:
    monkeypatch.delenv("DISPLAY", raising=False)
    monkeypatch.delenv("WAYLAND_DISPLAY", raising=False)


@given(parsers.parse('"{name}" was previously verified as account "{owner}"'))
def was_previously_verified(configured_data_dir, name: str, owner: str) -> None:
    provider, account_name, account_id = owner.split(".")
    AccountStore(directory=configured_data_dir).record_verified(
        name=name,
        record={
            "provider": provider,
            "account_name": account_name,
            "account_id": account_id,
        },
    )


@when(parsers.parse('the owner refreshes the token for "{name}"'))
def the_owner_refreshes(  # noqa: PLR0913, PLR0917  # steps take many fixtures
    capture, fake_driver_factory, fake_sleep, fake_owner_of, request, name: str
) -> None:
    capsys = request.getfixturevalue("capsys")
    capture(
        lambda: refresh_token(
            name=name,
            driver_factory=fake_driver_factory,
            sleep=fake_sleep,
            owner_of=fake_owner_of,
        )
    )
    # Read the output once here: reading empties the buffer, and several steps use it.
    captured = capsys.readouterr()
    request.getfixturevalue("context")["stderr"] = captured.err
    request.getfixturevalue("context")["output"] = captured.out + captured.err


@when(
    parsers.parse(
        'the owner refreshes the token for "{name}" allowing an account change'
    )
)
def the_owner_refreshes_allowing_change(
    capture, fake_driver_factory, fake_sleep, fake_owner_of, name: str
) -> None:
    capture(
        lambda: refresh_token(
            name=name,
            allow_owner_change=True,
            driver_factory=fake_driver_factory,
            sleep=fake_sleep,
            owner_of=fake_owner_of,
        )
    )


@then(parsers.parse('the token of "{name}" is now "{token}"'))
@then(parsers.parse('the token of "{name}" is "{token}"'))
def the_token_is(configured_data_dir, name: str, token: str) -> None:
    assert TokenStore(directory=configured_data_dir).token_for(name=name) == token


@then(parsers.parse('the account of "{name}" is recorded as "{account}"'))
def the_account_is_recorded(configured_data_dir, name: str, account: str) -> None:
    record = AccountStore(directory=configured_data_dir).get(name=name)
    assert record is not None
    assert f"{record['provider']}/{record['account_name']}" == account


@then("only the session cookie was read")
def only_the_session_cookie_was_read(fake_driver_factory) -> None:
    assert set(fake_driver_factory.driver.cookie_requests) == {"session"}


@then("the browser was closed")
def the_browser_was_closed(fake_driver_factory) -> None:
    assert fake_driver_factory.driver.quit_calls == 1


@then("no browser was started")
def no_browser_was_started(fake_driver_factory) -> None:
    assert fake_driver_factory.calls == 0


@then("the owner was told to sign in with GitHub, Reddit, or Twitter/X")
def the_owner_was_told_the_providers(context) -> None:
    assert "GitHub, Reddit, or Twitter/X" in context["stderr"]


@then("the owner was told that Google refuses automated browsers")
def the_owner_was_told_about_google(context) -> None:
    assert "Google refuses automated browsers" in context["stderr"]


@then("the token was never printed")
def the_token_was_never_printed(context) -> None:
    assert "n3wn3wn3wn3wn3wn" not in context["output"]
