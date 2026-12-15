"""Unit tests for the assisted-login flow with a fake browser (FR-011, FR-013..016)."""

from __future__ import annotations

# Standard libraries
import logging
from typing import TYPE_CHECKING

# Third-party packages
import pytest

# Local application
from aoc_framework.users.acquire import LOGIN_URL, refresh_token
from aoc_framework.users.errors import (
    AccountMismatchError,
    BrowserClosedError,
    ExpiredTokenError,
    LoginTimeoutError,
)
from aoc_framework.users.registry import add_user
from aoc_framework.users.store import AccountStore, TokenStore

if TYPE_CHECKING:
    from pathlib import Path

    from aoc_framework.users.models import AccountDetails
    from tests.support.fake_owner import OwnerFake
    from tests.support.users_cli import FakeDriverFactory, FakeSleep

OLD_TOKEN = "0ld0ld0ld0ld0ld0"
NEW_TOKEN = "n3wn3wn3wn3wn3wn"
OCTOCAT = "github.octocat.111"


@pytest.fixture
def alex(
    configured_data_dir: Path, fake_owner_of: OwnerFake, request: pytest.FixtureRequest
) -> Path:
    """Register alex (old token) and teach the owner lookup about the new token."""
    request.getfixturevalue("terminal")
    add_user(name="alex", token=OLD_TOKEN)
    fake_owner_of.owners[NEW_TOKEN] = OCTOCAT
    return configured_data_dir


def run(
    *,
    factory: FakeDriverFactory,
    sleep: FakeSleep,
    owner_of: OwnerFake,
    login_timeout: float = 300.0,
    poll_interval: float = 1.0,
) -> AccountDetails:
    """Run ``refresh_token`` for alex with every collaborator faked."""
    return refresh_token(
        name="alex",
        driver_factory=factory,
        sleep=sleep,
        owner_of=owner_of,
        login_timeout=login_timeout,
        poll_interval=poll_interval,
    )


def stored_token(*, directory: Path) -> str:
    """Return alex's stored token."""
    return TokenStore(directory=directory).token_for(name="alex")


@pytest.mark.unit
def test_the_login_page_is_opened_and_the_token_is_stored(
    alex: Path,
    fake_driver_factory: FakeDriverFactory,
    fake_sleep: FakeSleep,
    fake_owner_of: OwnerFake,
) -> None:
    """Show that the login page is opened and the token is stored."""
    # Arrange
    driver = fake_driver_factory.sign_in(token=NEW_TOKEN)

    # Act
    details = run(factory=fake_driver_factory, sleep=fake_sleep, owner_of=fake_owner_of)

    # Assert
    assert driver.visited == ["https://adventofcode.com/auth/login"]
    assert LOGIN_URL == "https://adventofcode.com/auth/login"
    assert stored_token(directory=alex) == NEW_TOKEN
    assert details.describe() == "github/octocat"
    assert fake_sleep.waits == []


@pytest.mark.unit
@pytest.mark.usefixtures("alex")
def test_the_wait_ends_when_the_cookie_appears_and_honours_the_interval(
    fake_driver_factory: FakeDriverFactory,
    fake_sleep: FakeSleep,
    fake_owner_of: OwnerFake,
) -> None:
    """Show that the wait ends when the cookie appears and honours the interval."""
    # Arrange
    driver = fake_driver_factory.sign_in(token=NEW_TOKEN, polls_before_cookie=3)

    # Act
    run(
        factory=fake_driver_factory,
        sleep=fake_sleep,
        owner_of=fake_owner_of,
        poll_interval=0.5,
    )

    # Assert
    assert fake_sleep.waits == [0.5, 0.5, 0.5]
    assert driver.cookie_requests == ["session"] * 4


@pytest.mark.unit
@pytest.mark.usefixtures("alex")
def test_only_the_session_cookie_is_ever_read(
    fake_driver_factory: FakeDriverFactory,
    fake_sleep: FakeSleep,
    fake_owner_of: OwnerFake,
) -> None:
    """Show that only the session cookie is ever read."""
    # Arrange
    driver = fake_driver_factory.sign_in(token=NEW_TOKEN, polls_before_cookie=2)

    # Act
    run(factory=fake_driver_factory, sleep=fake_sleep, owner_of=fake_owner_of)

    # FakeDriver.get_cookies raises AssertionError, so getting here proves no use.

    # Assert
    assert set(driver.cookie_requests) == {"session"}


@pytest.mark.unit
def test_the_default_timeout_is_three_hundred_seconds(
    alex: Path,
    fake_driver_factory: FakeDriverFactory,
    fake_sleep: FakeSleep,
    fake_owner_of: OwnerFake,
) -> None:
    """Show that the default timeout is three hundred seconds."""
    # Arrange
    fake_driver_factory.sign_in(token=None)

    # Act / Assert
    with pytest.raises(LoginTimeoutError) as raised:
        run(factory=fake_driver_factory, sleep=fake_sleep, owner_of=fake_owner_of)

    assert sum(fake_sleep.waits) == 300.0
    assert "300" in str(raised.value)
    assert stored_token(directory=alex) == OLD_TOKEN


@pytest.mark.unit
def test_a_short_timeout_raises_and_stores_nothing(
    alex: Path,
    fake_driver_factory: FakeDriverFactory,
    fake_sleep: FakeSleep,
    fake_owner_of: OwnerFake,
) -> None:
    """Show that a short timeout raises and stores nothing."""
    # Arrange
    driver = fake_driver_factory.sign_in(token=None)

    # Act / Assert
    with pytest.raises(LoginTimeoutError):
        run(
            factory=fake_driver_factory,
            sleep=fake_sleep,
            owner_of=fake_owner_of,
            login_timeout=3.0,
            poll_interval=1.0,
        )

    assert fake_sleep.waits == [1.0, 1.0, 1.0]
    assert driver.quit_calls == 1
    assert fake_owner_of.calls == []
    assert stored_token(directory=alex) == OLD_TOKEN


@pytest.mark.unit
def test_a_browser_closed_by_the_owner_ends_the_refresh_at_once(
    alex: Path,
    fake_driver_factory: FakeDriverFactory,
    fake_sleep: FakeSleep,
    fake_owner_of: OwnerFake,
) -> None:
    """Show that a browser closed by the owner ends the refresh at once."""
    # Arrange
    driver = fake_driver_factory.sign_in(token=None, gone=True)

    # Act / Assert
    with pytest.raises(BrowserClosedError):
        run(factory=fake_driver_factory, sleep=fake_sleep, owner_of=fake_owner_of)

    assert fake_sleep.waits == []
    assert driver.quit_calls == 1
    assert stored_token(directory=alex) == OLD_TOKEN


@pytest.mark.unit
@pytest.mark.usefixtures("alex")
def test_the_browser_is_closed_on_success(
    fake_driver_factory: FakeDriverFactory,
    fake_sleep: FakeSleep,
    fake_owner_of: OwnerFake,
) -> None:
    """Show that the browser is closed on success."""
    # Arrange
    driver = fake_driver_factory.sign_in(token=NEW_TOKEN)

    # Act
    run(factory=fake_driver_factory, sleep=fake_sleep, owner_of=fake_owner_of)

    # Assert
    assert driver.quit_calls == 1


@pytest.mark.unit
def test_the_browser_is_closed_when_the_account_does_not_match(
    alex: Path,
    fake_driver_factory: FakeDriverFactory,
    fake_sleep: FakeSleep,
    fake_owner_of: OwnerFake,
) -> None:
    """Show that the browser is closed when the account does not match."""
    # Arrange
    AccountStore(directory=alex).record_verified(
        name="alex",
        record={"provider": "google", "account_name": "sam", "account_id": "222"},
    )
    driver = fake_driver_factory.sign_in(token=NEW_TOKEN)

    # Act / Assert
    with pytest.raises(AccountMismatchError):
        run(factory=fake_driver_factory, sleep=fake_sleep, owner_of=fake_owner_of)

    assert driver.quit_calls == 1
    assert stored_token(directory=alex) == OLD_TOKEN


@pytest.mark.unit
def test_the_browser_is_closed_when_the_token_is_dead(
    alex: Path,
    fake_driver_factory: FakeDriverFactory,
    fake_sleep: FakeSleep,
    fake_owner_of: OwnerFake,
) -> None:
    """Show that the browser is closed when the token is dead."""
    # Arrange
    driver = fake_driver_factory.sign_in(token="dead0000dead0000")

    # Act / Assert
    with pytest.raises(ExpiredTokenError):
        run(factory=fake_driver_factory, sleep=fake_sleep, owner_of=fake_owner_of)

    assert driver.quit_calls == 1
    assert stored_token(directory=alex) == OLD_TOKEN


@pytest.mark.unit
@pytest.mark.usefixtures("alex")
def test_the_browser_is_closed_on_an_unexpected_error(
    fake_driver_factory: FakeDriverFactory,
    fake_sleep: FakeSleep,
    fake_owner_of: OwnerFake,
) -> None:
    """Show that the browser is closed on an unexpected error."""
    # Arrange
    driver = fake_driver_factory.sign_in(token=NEW_TOKEN)
    fake_owner_of.failure = RuntimeError("unexpected")

    # Act / Assert
    with pytest.raises(RuntimeError, match="unexpected"):
        run(factory=fake_driver_factory, sleep=fake_sleep, owner_of=fake_owner_of)

    assert driver.quit_calls == 1


@pytest.mark.unit
@pytest.mark.usefixtures("alex")
def test_a_failure_while_closing_never_hides_the_real_error(
    fake_driver_factory: FakeDriverFactory,
    fake_sleep: FakeSleep,
    fake_owner_of: OwnerFake,
) -> None:
    """Show that a failure while closing never hides the real error."""
    # Arrange
    fake_driver_factory.sign_in(
        token="dead0000dead0000", quit_error=OSError("already gone")
    )

    # Act / Assert
    with pytest.raises(ExpiredTokenError):
        run(factory=fake_driver_factory, sleep=fake_sleep, owner_of=fake_owner_of)


@pytest.mark.unit
def test_a_failure_while_closing_after_success_is_not_an_error(
    alex: Path,
    fake_driver_factory: FakeDriverFactory,
    fake_sleep: FakeSleep,
    fake_owner_of: OwnerFake,
) -> None:
    """Show that a failure while closing after success is not an error."""
    # Arrange
    fake_driver_factory.sign_in(token=NEW_TOKEN, quit_error=OSError("already gone"))

    # Act
    run(factory=fake_driver_factory, sleep=fake_sleep, owner_of=fake_owner_of)

    # Assert
    assert stored_token(directory=alex) == NEW_TOKEN


@pytest.mark.unit
@pytest.mark.usefixtures("alex")
@pytest.mark.parametrize("outcome", ["success", "timeout", "dead", "closed"])
def test_the_token_never_appears_in_output_logs_or_errors(  # noqa: PLR0913, PLR0917  # fixtures
    fake_driver_factory: FakeDriverFactory,
    fake_sleep: FakeSleep,
    fake_owner_of: OwnerFake,
    capsys: pytest.CaptureFixture[str],
    caplog: pytest.LogCaptureFixture,
    outcome: str,
) -> None:
    """Show that the token never appears in output logs or errors."""
    # Arrange
    caplog.set_level(logging.DEBUG)
    token = {"success": NEW_TOKEN, "dead": "dead0000dead0000"}.get(outcome)
    fake_driver_factory.sign_in(token=token, gone=outcome == "closed")
    texts: list[str] = []

    # Act
    try:
        run(
            factory=fake_driver_factory,
            sleep=fake_sleep,
            owner_of=fake_owner_of,
            login_timeout=2.0,
        )
    except Exception as error:  # noqa: BLE001  # any refusal is inspected below
        texts.append(str(error))
        texts.append(repr(error))

    # Assert
    captured = capsys.readouterr()
    for secret in (NEW_TOKEN, "dead0000dead0000", OLD_TOKEN):
        assert secret not in captured.out + captured.err + caplog.text
        assert all(secret not in text for text in texts)


@pytest.mark.unit
@pytest.mark.usefixtures("alex")
def test_the_owner_is_told_what_to_do_without_any_token(
    fake_driver_factory: FakeDriverFactory,
    fake_sleep: FakeSleep,
    fake_owner_of: OwnerFake,
    capsys: pytest.CaptureFixture[str],
) -> None:
    """Show that the owner is told what to do without any token."""
    # Arrange
    fake_driver_factory.sign_in(token=NEW_TOKEN)

    # Act
    run(factory=fake_driver_factory, sleep=fake_sleep, owner_of=fake_owner_of)

    # Assert
    message = capsys.readouterr().err
    assert "alex" in message
    assert "sign in" in message.lower()
    assert "any provider" in message
    assert "300 seconds" in message
    assert NEW_TOKEN not in message


@pytest.mark.unit
@pytest.mark.usefixtures("alex")
def test_the_window_is_described_as_not_automated_and_any_provider_works(
    fake_driver_factory: FakeDriverFactory,
    fake_sleep: FakeSleep,
    fake_owner_of: OwnerFake,
    capsys: pytest.CaptureFixture[str],
) -> None:
    """Show that the window is described as not automated and any provider works."""
    # Arrange
    fake_driver_factory.sign_in(token=NEW_TOKEN)

    # Act
    run(factory=fake_driver_factory, sleep=fake_sleep, owner_of=fake_owner_of)

    # Assert
    message = capsys.readouterr().err
    assert "not automated" in message
    assert "any provider" in message
    assert "the window closes by itself" in message
    assert "then close the window" not in message
    assert "Google refuses" not in message
    assert NEW_TOKEN not in message


@pytest.mark.unit
@pytest.mark.usefixtures("alex")
def test_the_failures_carry_no_provider_advice(
    fake_driver_factory: FakeDriverFactory,
    fake_sleep: FakeSleep,
    fake_owner_of: OwnerFake,
) -> None:
    """Show that the failures carry no provider advice."""
    # Arrange
    fake_driver_factory.sign_in(token=None, gone=True)

    # Act / Assert
    with pytest.raises(BrowserClosedError) as closed:
        run(factory=fake_driver_factory, sleep=fake_sleep, owner_of=fake_owner_of)
    fake_driver_factory.sign_in(token=None)
    with pytest.raises(LoginTimeoutError) as timed_out:
        run(
            factory=fake_driver_factory,
            sleep=fake_sleep,
            owner_of=fake_owner_of,
            login_timeout=2.0,
        )

    for error in (closed.value, timed_out.value):
        assert "Google" not in str(error)


@pytest.mark.unit
def test_the_default_browser_is_the_plain_window() -> None:
    """Show that the default browser is the plain window."""
    # Arrange
    import inspect  # noqa: PLC0415  # imported when the test runs

    from aoc_framework.users.plain_browser import plain_firefox_factory  # noqa: PLC0415  # imported when the test runs

    signature = inspect.signature(refresh_token)

    # Act
    default = signature.parameters["driver_factory"].default

    # Assert
    assert default is plain_firefox_factory


@pytest.mark.unit
@pytest.mark.usefixtures("alex")
def test_the_owner_is_told_when_the_window_is_closing_itself(
    fake_driver_factory: FakeDriverFactory,
    fake_sleep: FakeSleep,
    fake_owner_of: OwnerFake,
    capsys: pytest.CaptureFixture[str],
) -> None:
    """Show that the owner is told when the window is closing itself."""
    # Arrange
    fake_driver_factory.sign_in(token=NEW_TOKEN)

    run(factory=fake_driver_factory, sleep=fake_sleep, owner_of=fake_owner_of)

    # Act
    message = capsys.readouterr().err

    # Assert
    assert "Signed in; closing the window." in message
    assert NEW_TOKEN not in message
