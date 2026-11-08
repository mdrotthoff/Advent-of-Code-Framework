"""Assisted login: gather a new session token through a real browser window.

The owner signs in to Advent of Code themselves in an ordinary Firefox window with a
new temporary profile (see :mod:`framework.users.plain_browser`); only the ``session``
cookie is read, verified, checked against the user's recorded account, and stored
(FR-010 to FR-016). Nothing here runs unless :func:`refresh_token` is called
explicitly, and no browser-automation library is used.
"""

import logging
import os
import sys
import time
from typing import TYPE_CHECKING, Protocol

from framework.users._aocd import aocd_get_owner
from framework.users.browser import BrowserGoneError
from framework.users.errors import (
    AccountNotRecordedError,
    BrowserClosedError,
    LoginTimeoutError,
    NoDisplayError,
    NotInteractiveError,
)
from framework.users.models import AccountDetails, OwnerLookup, verify_token
from framework.users.plain_browser import plain_firefox_factory
from framework.users.redaction import TOKEN_FILTER
from framework.users.registry import account_store, token_store
from framework.users.store import validate_name

if TYPE_CHECKING:
    from collections.abc import Callable, Mapping

LOGIN_URL = "https://adventofcode.com/auth/login"
SESSION_COOKIE = "session"
DEFAULT_LOGIN_TIMEOUT = 300.0
DEFAULT_POLL_INTERVAL = 1.0

log = logging.getLogger(__name__)


class DriverSession(Protocol):
    """The few browser operations the login flow needs."""

    def get(self, url: str) -> None:
        """Open ``url`` in the browser."""

    def get_cookie(self, name: str) -> Mapping[str, object] | None:
        """Return the named cookie, or ``None`` if it is not set.

        Raises:
            BrowserGoneError: If the browser window has been closed.
        """

    def quit(self) -> None:
        """Close the browser."""


type DriverFactory = Callable[[], DriverSession]


def _require_terminal() -> None:
    """Refuse to run without an interactive terminal (never automatic, FR-012)."""
    stdin = sys.stdin
    if stdin is None or not stdin.isatty():
        raise NotInteractiveError


def _require_display() -> None:
    """Refuse to run without a display on which a browser window can open."""
    if not (os.environ.get("DISPLAY") or os.environ.get("WAYLAND_DISPLAY")):
        raise NoDisplayError


def _wait_for_session(
    *,
    driver: DriverSession,
    name: str,
    login_timeout: float,
    poll_interval: float,
    sleep: Callable[[float], None],
) -> str:
    """Poll for the ``session`` cookie until it appears or the time runs out.

    Waiting time is counted from the poll intervals rather than a clock, so the loop is
    deterministic and tests need no real waiting.
    """
    waited = 0.0
    while True:
        try:
            cookie = driver.get_cookie(SESSION_COOKIE)
        except BrowserGoneError:
            raise BrowserClosedError(name=name) from None
        value = None if cookie is None else cookie.get("value")
        if isinstance(value, str) and value:
            return value
        if waited >= login_timeout:
            raise LoginTimeoutError(name=name, seconds=login_timeout)
        sleep(poll_interval)
        waited += poll_interval


def _opening_line(*, name: str, seconds: float) -> str:
    """Say which window is opening and what the owner should do in it."""
    return (
        f"Opening an ordinary Firefox window for user {name!r} (this window is "
        "not automated). Sign in to Advent of Code with any provider; the window "
        "closes by itself once you are signed in. "
        f"Waiting up to {seconds:g} seconds.\n"
    )


def _close(*, driver: DriverSession) -> None:
    """Close the browser; a failure here must never hide the real outcome."""
    try:
        driver.quit()
    except Exception:  # noqa: BLE001  # closing is best effort, see above
        log.debug("the browser did not close cleanly")


def refresh_token(  # noqa: PLR0913  # every collaborator is injectable for tests
    *,
    name: str,
    allow_owner_change: bool = False,
    login_timeout: float = DEFAULT_LOGIN_TIMEOUT,
    poll_interval: float = DEFAULT_POLL_INTERVAL,
    driver_factory: DriverFactory = plain_firefox_factory,
    sleep: Callable[[float], None] = time.sleep,
    owner_of: OwnerLookup = aocd_get_owner,
) -> AccountDetails:
    """Sign in through a browser window and store the user's new token.

    Args:
        name: The user to refresh.
        allow_owner_change: Permit the new token to belong to a different Advent of
            Code account than the one recorded for this user.
        login_timeout: Seconds to wait for the owner to sign in.
        poll_interval: Seconds between checks for the session cookie.
        driver_factory: Starts the browser. The default, ``plain_firefox_factory``,
            opens an ordinary Firefox window, so every provider including Google
            works; tests pass a fake.
        sleep: Waits between checks (replaced by a fake in tests).
        owner_of: The owner lookup used to verify the token.

    Returns:
        The account the new token belongs to; the token itself is never returned.

    Raises:
        NotInteractiveError: If there is no interactive terminal.
        NoDisplayError: If there is no display.
        InvalidUserNameError: If the name is not allowed.
        UnknownUserError: If the user is not registered.
        LoginTimeoutError: If the owner did not sign in in time.
        BrowserClosedError: If the owner closed the window first.
        ExpiredTokenError: If the new token is dead.
        VerificationUnavailableError: If Advent of Code could not be reached.
        AccountNotRecordedError: If the account cannot be determined.
        AccountMismatchError: If the account differs from the recorded one.
        AccountAlreadyRegisteredError: If another user already holds the account.
        DuplicateTokenError: If another user already holds the token.
    """
    _require_terminal()
    _require_display()
    validate_name(name=name)
    tokens = token_store()
    tokens.token_for(name=name)  # fails for an unknown user before any browser starts
    driver = driver_factory()
    try:
        sys.stderr.write(_opening_line(name=name, seconds=login_timeout))
        driver.get(LOGIN_URL)
        token = _wait_for_session(
            driver=driver,
            name=name,
            login_timeout=login_timeout,
            poll_interval=poll_interval,
            sleep=sleep,
        )
        TOKEN_FILTER.register(token=token)  # before aocd could log it
        sys.stderr.write("Signed in; closing the window.\n")
        details = verify_token(name=name, token=token, owner_of=owner_of)
        if not details.is_determinable:
            raise AccountNotRecordedError(name=name)
        # Every refusal happens before anything is written.
        tokens.check_available(name=name, token=token)
        account_store().record_verified(
            name=name,
            record=details.to_record(),
            allow_owner_change=allow_owner_change,
        )
        tokens.replace(name=name, token=token)
        return details
    finally:
        _close(driver=driver)
