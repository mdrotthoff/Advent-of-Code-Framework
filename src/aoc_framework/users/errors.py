"""Error taxonomy for multi-user support.

See ``specs/001-multi-user-support/contracts/errors.md``.

Every error derives from :class:`UserError`. Messages state the user (when known),
the cause, and the fix, and show a token only in its masked form.
"""

from __future__ import annotations

# Standard libraries
from collections.abc import (
    Mapping,  # noqa: TC003  # a public annotation names it
    Sequence,  # noqa: TC003  # a public annotation names it
)
from typing import TYPE_CHECKING

# Third-party packages
# None
# Local application
from aoc_framework.users.redaction import mask_token

if TYPE_CHECKING:
    from collections.abc import Callable


MAX_SHOWN = 24


def shorten(text: str) -> str:
    """Cut ``text`` to a few characters so a long value is never shown in full.

    Args:
        text: The text that may be long (an account id, a setting, anything that could
            be mistaken for or contain a secret).

    Returns:
        ``text`` itself when it has at most 24 characters, otherwise its first 24
        characters followed by ``...``.
    """
    return text if len(text) <= MAX_SHOWN else text[:MAX_SHOWN] + "..."


def _refresh_hint(name: str | None) -> str:
    """Return the text that names the step that signs in again.

    A sign-in that has no local name yet (``name`` is ``None``) is retried with
    ``sign_in()`` (or ``enter_token()`` where there is no browser); a named user is
    refreshed with ``refresh_token``.
    """
    if name is None:
        return "sign_in() or enter_token()"
    return f"refresh_token(name={name!r})"


def _rebuild(
    error_type: Callable[..., UserError], details: Mapping[str, object]
) -> UserError:
    """Recreate an error from its keyword arguments (used when unpickling)."""
    return error_type(**details)


class UserError(Exception):
    """Base class for all multi-user support errors."""

    # Initialization
    def __init__(self, message: str, details: Mapping[str, object]) -> None:
        """Store the message and the keyword arguments needed to rebuild the error.

        Args:
            message: The finished, token-free message.
            details: The keyword arguments the subclass was constructed with.
        """
        super().__init__(message)
        self._details = dict(details)

    # Properties
    @property
    def details(self) -> dict[str, object]:
        """The keyword arguments the error was built with (a copy).

        Returns:
            A new dictionary, so changing it never changes the error.
        """
        return dict(self._details)

    # Dunder methods
    def __reduce__(self) -> tuple[object, ...]:
        """Support pickling although subclasses take keyword-only arguments."""
        return (_rebuild, (type(self), self._details))


class InvalidUserNameError(UserError):
    """A user name is empty, too long, or has characters outside the allowed form."""

    # Initialization
    def __init__(self, name: str, reason: str) -> None:
        """Describe the invalid name and the allowed form.

        Args:
            name: The rejected name.
            reason: Why it was rejected.
        """
        super().__init__(
            f"Invalid user name {name!r}: {reason}. Allowed form: 1 to 32 characters, "
            "starting with a lower-case letter, then lower-case letters, digits, "
            "hyphen, or underscore (pattern ^[a-z][a-z0-9_-]{0,31}$).",
            details={"name": name, "reason": reason},
        )


class UserExistsError(UserError):
    """A user with this name is already registered."""

    # Initialization
    def __init__(self, name: str) -> None:
        """Name the existing user and the way to change its token.

        Args:
            name: The existing user name.
        """
        super().__init__(
            f"User {name!r} already exists; sign in with that account again "
            "(sign_in()) to change its token.",
            details={"name": name},
        )


class UnknownUserError(UserError):
    """No user was named, or the named user is not registered."""

    # Initialization
    def __init__(self, name: str | None, known: Sequence[str]) -> None:
        """List the known users.

        Args:
            name: The unknown name, or ``None``/empty when none was given.
            known: The registered user names.
        """
        listing = (
            f"Known users: {', '.join(known)}." if known else "No users are registered."
        )
        lead = (
            f"Unknown user {name!r}."
            if name
            else "A user name is required; none was given."
        )
        super().__init__(
            f"{lead} {listing}", details={"name": name, "known": list(known)}
        )


class DuplicateTokenError(UserError):
    """The token is already registered under a different user name."""

    # Initialization
    def __init__(self, name: str, other: str) -> None:
        """Name the user that already holds the token.

        Args:
            name: The user the token was meant for.
            other: The user that already has it.
        """
        super().__init__(
            f"The token for {name!r} is already registered under {other!r}; two names "
            "cannot share one account.",
            details={"name": name, "other": other},
        )


class MissingTokenError(UserError):
    """A registered user has no token."""

    # Initialization
    def __init__(self, name: str) -> None:
        """Name the user and the refresh step.

        Args:
            name: The user without a token.
        """
        super().__init__(
            f"User {name!r} has no token. Run {_refresh_hint(name=name)} to sign in "
            "and store one.",
            details={"name": name},
        )


class ExpiredTokenError(UserError):
    """Advent of Code reports the user's token as expired or invalid."""

    # Initialization
    def __init__(self, name: str | None, token: str) -> None:
        """Name the user, show the masked token, and name the refresh step.

        Args:
            name: The user whose token expired, or ``None`` during a sign-in that
                has no local name yet.
            token: The expired token; only its masked form is shown.
        """
        masked = mask_token(token=token)
        if name is None:
            message = (
                f"Advent of Code did not accept the token {masked} (it is expired or "
                f"invalid); nothing was stored. Run {_refresh_hint(name=name)} again."
            )
        else:
            message = (
                f"The token {masked} for user {name!r} has expired. Run "
                f"{_refresh_hint(name=name)} to sign in again."
            )
        super().__init__(message, details={"name": name, "token": token})


class AccountNotRecordedError(UserError):
    """The user's Advent of Code account has not been recorded yet."""

    # Initialization
    def __init__(self, name: str | None) -> None:
        """Name the user and the ways to record the account.

        Args:
            name: The user whose account is unknown, or ``None`` during a sign-in
                that has no local name yet.
        """
        if name is None:
            message = (
                "The account behind this sign-in could not be determined; nothing "
                f"was stored. Run {_refresh_hint(name=name)} again later."
            )
        else:
            message = (
                f"The account for user {name!r} has not been recorded yet; run "
                f"check_token(name={name!r}) or fetch a puzzle first."
            )
        super().__init__(message, details={"name": name})


class AccountMismatchError(UserError):
    """A refreshed token belongs to a different Advent of Code account."""

    # Initialization
    def __init__(self, name: str, recorded: str, found: str) -> None:
        """Name both accounts and the override.

        Args:
            name: The user being refreshed.
            recorded: A description of the recorded account (provider and name).
            found: A description of the account that signed in.
        """
        super().__init__(
            f"The new token belongs to {found} but user {name!r} is recorded as "
            f"{recorded}; nothing was stored. Pass allow_owner_change=True to switch "
            "accounts.",
            details={"name": name, "recorded": recorded, "found": found},
        )


class DamagedTokenFileError(UserError):
    """A token or account file is empty, unreadable, or malformed."""

    # Initialization
    def __init__(self, path: str) -> None:
        """Name the file without revealing its contents.

        Args:
            path: The damaged file.
        """
        super().__init__(
            f"{path} is empty, unreadable, or malformed and was left unchanged; "
            "inspect, repair, or remove it yourself.",
            details={"path": path},
        )


class LockTimeoutError(UserError):
    """The exclusive lock on the account files could not be taken in time."""

    # Initialization
    def __init__(self, path: str, seconds: float) -> None:
        """Say how long was waited and that nothing changed.

        Args:
            path: The lock file.
            seconds: How long the lock was awaited.
        """
        super().__init__(
            f"Could not lock {path} within {seconds:g} seconds; another process may be "
            "changing it. Nothing was changed; try again.",
            details={"path": path, "seconds": seconds},
        )


class NotInteractiveError(UserError):
    """An operation that asks the owner something was started without a terminal."""

    # Initialization
    def __init__(self, operation: str) -> None:
        """Name the operation and explain that a terminal is required.

        Args:
            operation: The public operation that was called (``sign_in``,
                ``enter_token`` or ``refresh_token``).
        """
        super().__init__(
            f"{operation} needs an interactive terminal. A here-document or a pipe "
            "replaces standard input, so run it from a terminal session where you "
            "can type.",
            details={"operation": operation},
        )


class NoDisplayError(UserError):
    """An operation that opens a browser window was started without a display."""

    # Initialization
    def __init__(self, operation: str) -> None:
        """Name the operation and explain that a display is required.

        Args:
            operation: The public operation that was called (``sign_in`` or
                ``refresh_token``).
        """
        super().__init__(
            f"{operation} needs a display (DISPLAY or WAYLAND_DISPLAY is not set); "
            "run it from a desktop session.",
            details={"operation": operation},
        )


class LoginTimeoutError(UserError):
    """The owner did not sign in within the allowed time."""

    # Initialization
    def __init__(self, name: str | None, seconds: float) -> None:
        """Say how long was waited and that nothing was stored.

        Args:
            name: The user being refreshed, or ``None`` for a sign-in without a name.
            seconds: How long the sign-in was awaited.
        """
        who = "" if name is None else f" for {name!r}"
        super().__init__(
            f"No sign-in{who} within {seconds:g} seconds; nothing was stored. "
            f"Run {_refresh_hint(name=name)} again.",
            details={"name": name, "seconds": seconds},
        )


class BrowserStartError(UserError):
    """The browser could not be started."""

    # Initialization
    def __init__(self, detail: str) -> None:
        """Say what failed and that nothing was stored.

        Args:
            detail: What went wrong when starting the browser.
        """
        super().__init__(
            f"The browser could not be started: {detail}. Check that Firefox is "
            "installed and a display is available; nothing was stored. To choose the "
            "browser yourself, pass driver_factory=functools.partial("
            "plain_firefox_factory, firefox=...).",
            details={"detail": detail},
        )


class BrowserClosedError(UserError):
    """The owner closed the browser before signing in."""

    # Initialization
    def __init__(self, name: str | None) -> None:
        """Say that nothing was stored and how to retry.

        Args:
            name: The user being refreshed, or ``None`` for a sign-in without a name.
        """
        who = "" if name is None else f" for {name!r}"
        super().__init__(
            f"The browser was closed before sign-in finished{who}; nothing was "
            f"stored. Run {_refresh_hint(name=name)} again.",
            details={"name": name},
        )


class VerificationUnavailableError(UserError):
    """Advent of Code could not be reached while verifying a token."""

    # Initialization
    def __init__(self, name: str | None) -> None:
        """Say that nothing was stored or recorded.

        Args:
            name: The user whose token was being verified, or ``None`` for a
                sign-in without a name.
        """
        who = "" if name is None else f" for {name!r}"
        super().__init__(
            f"Advent of Code could not be reached while verifying the token{who}; "
            "nothing was stored or recorded. Check the connection and try again.",
            details={"name": name},
        )


class AccountAlreadyRegisteredError(UserError):
    """The verified account already belongs to a different local user."""

    # Initialization
    def __init__(self, name: str, existing: str) -> None:
        """Name the existing user and say that nothing was stored.

        Args:
            name: The user the token was meant for.
            existing: The user that already holds the account.
        """
        super().__init__(
            f"That account is already registered as user {existing!r}; nothing was "
            f"stored for {name!r}.",
            details={"name": name, "existing": existing},
        )


class NameNotDerivableError(UserError):
    """No local name can be derived because the sign-in provider is not supported."""

    # Initialization
    def __init__(self, provider: str) -> None:
        """Name the provider that was found and the supported ones.

        Args:
            provider: The provider reported for the account (may be ``unknown``).
        """
        super().__init__(
            f"The sign-in provider {shorten(text=provider)!r} is not supported, so no "
            "local name can be derived; nothing was stored. Sign in with github, "
            "google, twitter or reddit.",
            details={"provider": provider},
        )


class NeedsSignInError(UserError):
    """An operation needs a verified account and the user has none yet."""

    # Initialization
    def __init__(self, name: str) -> None:
        """Name the user and the sign-in step.

        Args:
            name: The user that has no verified account.
        """
        super().__init__(
            f"User {name!r} has no verified account yet; sign in with sign_in() (or "
            "fetch a puzzle once) first.",
            details={"name": name},
        )


class NameInUseError(UserError):
    """The wanted local name is used by an entry that has no verified account."""

    # Initialization
    def __init__(self, name: str) -> None:
        """Name the entry that uses the name and the fix.

        Args:
            name: The derived name that was wanted; an entry of that name exists.
        """
        super().__init__(
            f"The local name {name!r} is already used by an entry that has no "
            "verified account; nothing was stored. Remove it with "
            f"remove_user(name={name!r}) or sign in to it, then try again.",
            details={"name": name},
        )


class NoTokenEnteredError(UserError):
    """The hidden prompt received an empty value."""

    # Initialization
    def __init__(self) -> None:
        """Say that nothing was entered and nothing was stored."""
        super().__init__(
            "No token was entered; nothing was stored.",
            details={},
        )


class DataFolderNotFoundError(UserError):
    """No data folder was chosen and the source is not a checkout."""

    # Initialization
    def __init__(self) -> None:
        """Say how to choose a data folder; nothing is created."""
        super().__init__(
            "No data folder could be chosen. Call configure_aocd(data_dir=...) or "
            "set the environment variable AOC_FRAMEWORK_DATA_DIR to an absolute "
            "folder path.",
            details={},
        )


# The reasons a chosen folder is refused, in the order they are checked, each with the
# sentence that says how to fix it. No text here contains a tilde: a home-relative
# value is refused as "not an absolute path" and never needs the character.
REJECTION_REASONS: tuple[tuple[str, str], ...] = (
    (
        "not an absolute path (empty, relative or home-relative)",
        "Use an absolute path.",
    ),
    (
        "inside the package folder",
        "Choose a folder outside the installed or source package.",
    ),
    (
        "cannot be examined",
        "Check that the folder exists and that you may read its parents.",
    ),
    ("not a directory", "Choose a folder, not a file."),
    ("not owned by the user", "Choose a folder you own."),
    ("not writable", "Fix the permissions of the folder."),
    (
        "not empty and not a data folder",
        (
            "Use a new or empty folder, or an existing data folder. "
            "If config.json is damaged, run repair_settings."
        ),
    ),
    (
        "different from the folder already configured",
        "Use the folder you configured first, or start a new process.",
    ),
)
SHOWN_FOLDER_LIMIT = 200


def _fix_for(reason: str) -> str:
    """Return the fix sentence of the rejection reason that ``reason`` starts with."""
    return next(
        (fix for text, fix in REJECTION_REASONS if reason.startswith(text)),
        "Choose another folder.",
    )


class DataFolderRejectedError(UserError):
    """A chosen data folder, or the value naming it, cannot be used."""

    # Initialization
    def __init__(self, source: str, folder: str, reason: str) -> None:
        """Name the source of the value, the folder as given, and why it is refused.

        Args:
            source: ``argument`` (an explicit folder) or ``AOC_FRAMEWORK_DATA_DIR``.
            folder: The value as given, a plain text (never a token).
            reason: Why it is refused; starts with one of ``REJECTION_REASONS``.
        """
        shown = (
            folder
            if len(folder) <= SHOWN_FOLDER_LIMIT
            else folder[:SHOWN_FOLDER_LIMIT] + "..."
        )
        super().__init__(
            f"The data folder {shown!r} (from {source}) cannot be used: {reason}. "
            f"{_fix_for(reason=reason)}",
            details={"source": source, "folder": folder, "reason": reason},
        )
