"""Assisted login: gather a session token through a real browser window.

The owner signs in to Advent of Code themselves in an ordinary Firefox window with a
new temporary profile (see :mod:`aoc_framework.users.plain_browser`); only the
``session`` cookie is read, verified, and stored (FR-010 to FR-016 of feature 001).
Two explicit entry points use it: :func:`sign_in` creates (or updates) an account under
a name derived from it (feature 004), and :func:`refresh_token` renews the token of a
named user. Nothing here runs unless one of them is called explicitly, and no
browser-automation library is used.
"""

from __future__ import annotations

# Standard libraries
import logging
import os
import sys
import time
from collections.abc import Callable
from typing import TYPE_CHECKING, Protocol

# Third-party packages
# None
# Local application
from aoc_framework.users._aocd import aocd_get_owner
from aoc_framework.users.browser import BrowserGoneError
from aoc_framework.users.errors import (
    AccountNotRecordedError,
    BrowserClosedError,
    LoginTimeoutError,
    NoDisplayError,
    NotInteractiveError,
)
from aoc_framework.users.models import AccountDetails, OwnerLookup, verify_token
from aoc_framework.users.plain_browser import plain_firefox_factory
from aoc_framework.users.redaction import TOKEN_FILTER
from aoc_framework.users.registration import (
    Registration,  # noqa: TC001  # a public annotation names it
)
from aoc_framework.users.registry import account_book, token_store
from aoc_framework.users.store import validate_name

if TYPE_CHECKING:
    from collections.abc import Mapping


LOGIN_URL = "https://adventofcode.com/auth/login"
SESSION_COOKIE = "session"
DEFAULT_LOGIN_TIMEOUT = 300.0
DEFAULT_POLL_INTERVAL = 1.0

logger = logging.getLogger(__name__)


class DriverSession(Protocol):
    """The few browser operations the login flow needs."""

    # Public methods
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


def require_terminal(operation: str) -> None:
    """Refuse to run without an interactive terminal (never automatic, FR-012).

    Args:
        operation: The public operation that was called, named in the error.

    Raises:
        NotInteractiveError: If standard input is not an interactive terminal.
    """
    stdin = sys.stdin
    if stdin is None or not stdin.isatty():
        raise NotInteractiveError(operation=operation)


def _require_display(operation: str) -> None:
    """Refuse to run without a display on which a browser window can open.

    Args:
        operation: The public operation that was called, named in the error.

    Raises:
        NoDisplayError: If neither ``DISPLAY`` nor ``WAYLAND_DISPLAY`` is set.
    """
    if not (os.environ.get("DISPLAY") or os.environ.get("WAYLAND_DISPLAY")):
        raise NoDisplayError(operation=operation)


def _wait_for_session(
    driver: DriverSession,
    name: str | None,
    login_timeout: float,
    poll_interval: float,
    sleep: Callable[[float], None],
) -> str:
    """Poll for the ``session`` cookie until it appears or the time runs out.

    Waiting time is counted from the poll intervals rather than a clock, so the loop is
    deterministic and tests need no real waiting.

    Raises:
        BrowserClosedError: If the window was closed before the cookie appeared.
        LoginTimeoutError: If no cookie appeared within the login time.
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


def _opening_line(name: str | None, seconds: float) -> str:
    """Say which window is opening and what the owner should do in it."""
    who = "a new sign-in" if name is None else f"user {name!r}"
    return (
        f"Opening an ordinary Firefox window for {who} (this window is "
        "not automated). Sign in to Advent of Code with any provider; the window "
        "closes by itself once you are signed in. "
        f"Waiting up to {seconds:g} seconds.\n"
    )


def _close(driver: DriverSession) -> None:
    """Close the browser; a failure here must never hide the real outcome."""
    try:
        driver.quit()
    except Exception:  # noqa: BLE001  # closing is best effort, see above
        logger.debug("the browser did not close cleanly")


def _preconditions(operation: str) -> None:
    """Refuse to run unless a person is at an interactive terminal with a display.

    Args:
        operation: The public operation that was called, named in the error.
    """
    require_terminal(operation=operation)
    _require_display(operation=operation)


def collect_session(
    name: str | None,
    driver_factory: DriverFactory,
    sleep: Callable[[float], None],
    login_timeout: float,
    poll_interval: float,
) -> str:
    """Open the sign-in window, wait for the session cookie, and close the window.

    Args:
        name: The user being refreshed, or ``None`` for a sign-in without a name.
        driver_factory: Starts the browser.
        sleep: Waits between checks.
        login_timeout: Seconds to wait for the owner to sign in.
        poll_interval: Seconds between checks for the session cookie.

    Returns:
        The session token, already registered for redaction. The window is closed.

    Raises:
        LoginTimeoutError: If the owner did not sign in in time.
        BrowserClosedError: If the owner closed the window first.
    """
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
    finally:
        _close(driver=driver)
    return token


def sign_in(
    login_timeout: float = DEFAULT_LOGIN_TIMEOUT,
    poll_interval: float = DEFAULT_POLL_INTERVAL,
    driver_factory: DriverFactory = plain_firefox_factory,
    sleep: Callable[[float], None] = time.sleep,
    owner_of: OwnerLookup = aocd_get_owner,
) -> Registration:
    """Sign in through a browser window and register the account, naming it for you.

    No name is typed: the session is verified with Advent of Code first, and the
    account is then created under ``<provider>-<account name>``. An account that is
    already registered gets its token replaced under its existing name.

    Args:
        login_timeout: Seconds to wait for the owner to sign in.
        poll_interval: Seconds between checks for the session cookie.
        driver_factory: Starts the browser. The default opens an ordinary Firefox
            window, so every provider including Google works; tests pass a fake.
        sleep: Waits between checks (replaced by a fake in tests).
        owner_of: The owner lookup used to verify the token.

    Returns:
        The local name used, the account, and what was done; never the token.

    Raises:
        NotInteractiveError: If there is no interactive terminal.
        NoDisplayError: If there is no display.
        LoginTimeoutError: If the owner did not sign in in time.
        BrowserClosedError: If the owner closed the window first.
        ExpiredTokenError: If the token is dead.
        VerificationUnavailableError: If Advent of Code could not be reached.
        AccountNotRecordedError: If the account cannot be determined.
        NameNotDerivableError: If the provider is not supported.
        DuplicateTokenError: If another entry holds the token.
        NameInUseError: If an entry without a verified account uses the name.
    """
    _preconditions(operation="sign_in")
    token = collect_session(
        name=None,
        driver_factory=driver_factory,
        sleep=sleep,
        login_timeout=login_timeout,
        poll_interval=poll_interval,
    )
    details = verify_token(name=None, token=token, owner_of=owner_of)
    if not details.is_determinable:
        raise AccountNotRecordedError(name=None)
    return account_book().register(details=details, token=token)


def refresh_token(  # noqa: PLR0913  # every collaborator is injectable for tests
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
    _preconditions(operation="refresh_token")
    validate_name(name=name)
    token_store().token_for(name=name)  # fails for an unknown user before any browser
    token = collect_session(
        name=name,
        driver_factory=driver_factory,
        sleep=sleep,
        login_timeout=login_timeout,
        poll_interval=poll_interval,
    )
    details = verify_token(name=name, token=token, owner_of=owner_of)
    if not details.is_determinable:
        raise AccountNotRecordedError(name=name)
    # Every refusal happens before anything is written, and the token and the account
    # are stored together in one write.
    account_book().refresh(
        name=name,
        details=details,
        token=token,
        allow_owner_change=allow_owner_change,
    )
    return details
