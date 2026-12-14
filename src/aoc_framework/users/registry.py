"""The user registry: finding, removing, listing, aligning and checking users.

Every function names its user explicitly; nothing here falls back to a default or
ambient user (FR-001, FR-002). Accounts are created by signing in (``sign_in``) or by
entering a token, both of which verify the account first. :func:`add_user` and
:func:`replace_token` are internal: they change an entry without contacting Advent of
Code, so they are not exported from ``aoc_framework.users``; tests and the stores use
them. Only :func:`check_token` and a user's first puzzle contact the site (FR-015).
"""

from __future__ import annotations

# Standard libraries
import contextlib
import shutil
from collections.abc import (
    Generator,  # noqa: TC003  # a public annotation names it
)
from dataclasses import dataclass
from typing import TYPE_CHECKING

# Third-party packages
# None
# Local application
from aoc_framework.users import paths
from aoc_framework.users._aocd import DeadTokenError, aocd_get_owner
from aoc_framework.users.accounts import account_of
from aoc_framework.users.book import AccountBook, derived_name_of
from aoc_framework.users.errors import (
    MissingTokenError,
    NameNotDerivableError,
    NeedsSignInError,
    UnknownUserError,
)
from aoc_framework.users.models import (
    AccountDetails,
    AocUser,
    OwnerLookup,
    verify_token,
)
from aoc_framework.users.registration import (
    AlignResult,  # noqa: TC001  # a public annotation names it
)
from aoc_framework.users.store import (
    ACCOUNT_ID_PATTERN,
    AccountStore,
    LockSettings,
    TokenStore,
    validate_name,
)

if TYPE_CHECKING:
    from collections.abc import Mapping

    from aoc_framework.users.accounts import Entry

# Tests replace this to use a short lock timeout instead of the five-second default.
LOCK_SETTINGS = LockSettings()


@dataclass(frozen=True)
class UserSummary:
    """A registered user as shown by :func:`list_users`; never holds a token.

    Attributes:
        name: The local name.
        account: The recorded account, or ``None`` before the first sign-in.
        needs_sign_in: True for an entry with no verified account.
        matches_account: True when the entry is verified and its name is the one
            derived from its account.
    """

    name: str
    account: AccountDetails | None
    needs_sign_in: bool
    matches_account: bool


def token_store() -> TokenStore:
    """Open the token store in the configured data folder."""
    return TokenStore(directory=paths.data_dir(), lock=LOCK_SETTINGS)


def account_book() -> AccountBook:
    """Open the account book in the configured data folder."""
    return AccountBook(directory=paths.data_dir(), lock=LOCK_SETTINGS)


def account_store() -> AccountStore:
    """Open the account store in the configured data folder."""
    return AccountStore(directory=paths.data_dir(), lock=LOCK_SETTINGS)


def get_user(name: str, owner_of: OwnerLookup = aocd_get_owner) -> AocUser:
    """Return the named user.

    Args:
        name: The user's local name; required, there is no default user.
        owner_of: The owner lookup used to verify the token on first use.

    Returns:
        The user, ready to build puzzles.

    Raises:
        UnknownUserError: If no name was given or the user is not registered.
        InvalidUserNameError: If the name is not allowed.
        MissingTokenError: If the user has no token yet.
    """
    tokens = token_store()
    if not name:
        raise UnknownUserError(name=None, known=tokens.names())
    validate_name(name=name)
    token = tokens.token_for(name=name)
    if not token:
        raise MissingTokenError(name=name)
    return AocUser(name=name, token=token, accounts=account_store(), owner_of=owner_of)


@contextlib.contextmanager
def guard_dead_token(user: AocUser) -> Generator[None]:
    """Report an expired token from aocd as the user's expired-token error.

    Args:
        user: The user whose requests run inside the block.

    Yields:
        Nothing.

    Raises:
        ExpiredTokenError: If aocd reports the token as dead.
    """
    try:
        yield
    except DeadTokenError:
        raise user.expired_error() from None


def add_user(name: str, token: str | None = None) -> None:
    """Register a user, optionally with a token; Advent of Code is not contacted.

    Internal: not part of the public interface (an account is created only after its
    token has been verified, by ``sign_in`` or ``enter_token``).

    Args:
        name: The new user's local name.
        token: The session token, or ``None`` to register the name only.

    Raises:
        InvalidUserNameError: If the name is not allowed.
        UserExistsError: If the name is already registered.
        DuplicateTokenError: If the token belongs to another user.
    """
    token_store().add(name=name, token=token or "")


def replace_token(name: str, token: str) -> None:
    """Replace a user's token, keeping the recorded account; no network access.

    Internal: not part of the public interface (a token is replaced only after it has
    been verified, by ``sign_in``, ``enter_token`` or ``refresh_token``).

    Args:
        name: The user's local name.
        token: The new, non-empty token.

    Raises:
        ValueError: If the token is empty.
        UnknownUserError: If the user is not registered.
        DuplicateTokenError: If the token belongs to another user.
    """
    token_store().replace(name=name, token=token)


def _purge_account_folder(account_id: str) -> None:
    """Delete one account's cached data folder, and nothing else.

    The folder must be a real directory directly inside the data folder; a link or a
    path that would leave it is never followed.
    """
    root = paths.data_dir()
    folder = root / account_id
    safe = (
        ACCOUNT_ID_PATTERN.fullmatch(account_id) is not None
        and folder.is_dir()
        and not folder.is_symlink()
        and folder.resolve().parent == root.resolve()
    )
    if safe:
        shutil.rmtree(folder)


def remove_user(name: str, purge_data: bool = False) -> None:
    """Unregister a user; other users and, by default, cached data are untouched.

    Args:
        name: The user's local name.
        purge_data: Also delete this user's cached data folder.

    Raises:
        UnknownUserError: If the user is not registered (nothing is deleted).
    """
    accounts = account_store()
    record = accounts.get(name=name) if name in token_store().names() else None
    token_store().remove(name=name)
    accounts.remove(name=name)
    if purge_data and record is not None:
        _purge_account_folder(account_id=record["account_id"])


def list_users() -> list[UserSummary]:
    """List the registered users, sorted by name, with their account and name status.

    Nothing is written (apart from the one-time migration of the old files).
    """
    entries = account_book().entries()
    summaries: list[UserSummary] = []
    for name in sorted(entries):
        record = account_of(entry=entries[name])
        details = None if record is None else AccountDetails.from_record(record=record)
        summaries.append(
            UserSummary(
                name=name,
                account=details,
                needs_sign_in=record is None,
                matches_account=_matches(entries=entries, name=name),
            )
        )
    return summaries


def _matches(entries: Mapping[str, Entry], name: str) -> bool:
    """Return whether ``name`` is the name derived from its entry's account."""
    try:
        return derived_name_of(entries=entries, name=name) == name
    except (NeedsSignInError, NameNotDerivableError):
        return False


def align_user_name(name: str) -> AlignResult:
    """Rename a user to the name derived from its account, in one atomic write.

    The token, account, wait limit and cached data stay with the account; only the
    local name changes. Nothing is written when the name already matches.

    Args:
        name: The user's current local name.

    Returns:
        The old and the new name, and whether anything changed.

    Raises:
        UnknownUserError: If no name was given or the user is not registered.
        InvalidUserNameError: If the name is not allowed.
        NeedsSignInError: If the user has no verified account yet.
        NameNotDerivableError: If the account's provider cannot be used.
        NameInUseError: If an entry without a verified account uses the new name.
        LockTimeoutError: If the shared lock was not free in time.
    """
    book = account_book()
    if not name:
        raise UnknownUserError(name=None, known=sorted(book.entries()))
    validate_name(name=name)
    return book.align(name=name)


def check_token(
    name: str,
    owner_of: OwnerLookup = aocd_get_owner,
    allow_owner_change: bool = False,
) -> AccountDetails:
    """Verify a user's token with Advent of Code and record the account (one request).

    Args:
        name: The user's local name.
        owner_of: The owner lookup used for the verification.
        allow_owner_change: Permit the token to belong to a different account than
            the one recorded earlier.

    Returns:
        The account the token belongs to.

    Raises:
        UnknownUserError: If the user is not registered.
        MissingTokenError: If the user has no token.
        ExpiredTokenError: If the token is dead.
        VerificationUnavailableError: If Advent of Code could not be reached.
        AccountMismatchError: If the account differs from the recorded one.
        AccountAlreadyRegisteredError: If another user already holds the account.
    """
    token = token_store().token_for(name=name)
    if not token:
        raise MissingTokenError(name=name)
    details = verify_token(name=name, token=token, owner_of=owner_of)
    if details.is_determinable:
        account_store().record_verified(
            name=name, record=details.to_record(), allow_owner_change=allow_owner_change
        )
    return details
