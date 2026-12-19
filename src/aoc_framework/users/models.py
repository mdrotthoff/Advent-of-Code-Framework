"""The user model: account details and a user's puzzles.

An :class:`AocUser` is one named Advent of Code account. It builds puzzles for exactly
that user, records which account its token belongs to the first time it is verified, and
never exposes its token (FR-002, FR-003, FR-007, FR-018, FR-020).
"""

from __future__ import annotations

# Standard libraries
import re
from dataclasses import dataclass
from typing import TYPE_CHECKING, Self

# Third-party packages
from urllib3.exceptions import HTTPError

# Local application
from aoc_framework.users._aocd import DeadTokenError, Puzzle, User
from aoc_framework.users.errors import (
    AccountNotRecordedError,
    ExpiredTokenError,
    VerificationUnavailableError,
)
from aoc_framework.users.store import (
    ACCOUNT_ID_PATTERN,
    PROVIDERS,
    AccountRecord,
    AccountStore,
    describe_record,
)

if TYPE_CHECKING:
    from collections.abc import Callable
    from pathlib import Path


type OwnerLookup = Callable[[str], str]

UNKNOWN = "unknown"
UNDETERMINED_ID = "0"
FORBIDDEN_NAME_CHARACTERS = frozenset("/\\\x00")
OWNER_PARTS = re.compile(r"(?P<provider>[^.]*)\.(?P<name>.*)\.(?P<id>[^.]*)", re.DOTALL)


@dataclass(frozen=True)
class AccountDetails:
    """What is known about a user's Advent of Code account (never a token).

    Attributes:
        provider: The sign-in provider (``github``, ``google``, ``reddit``,
            ``twitter``), or ``unknown``.
        account_name: The account name at that provider.
        account_id: The Advent of Code account id; digits only.
    """

    provider: str
    account_name: str
    account_id: str

    # Public methods
    def describe(self) -> str:
        """Return a short description such as ``github/octocat`` (never a token)."""
        return describe_record(record=self.to_record())

    @classmethod
    def from_record(cls, record: AccountRecord) -> Self:
        """Build details from a stored record.

        Args:
            record: A validated account record.

        Returns:
            The equivalent details.
        """
        return cls(
            provider=record["provider"],
            account_name=record["account_name"],
            account_id=record["account_id"],
        )

    @classmethod
    def parse(cls, owner: str) -> Self:
        """Parse aocd's ``"<provider>.<account name>.<account id>"`` owner string.

        The provider is everything before the first dot and the id everything after the
        last dot, so account names may contain dots. Anything that cannot be stored
        safely becomes ``unknown`` (a provider outside the supported set, an empty name
        or one containing a path separator or NUL) or ``0`` (a non-numeric id).

        Args:
            owner: The owner string returned by aocd's owner lookup.

        Returns:
            The parsed details; ``unknown.unknown.0`` when the string is malformed.
        """
        match = OWNER_PARTS.fullmatch(owner)
        if match is None:
            return cls(
                provider=UNKNOWN, account_name=UNKNOWN, account_id=UNDETERMINED_ID
            )
        provider = match["provider"]
        name = match["name"]
        account_id = match["id"]
        if provider not in PROVIDERS:
            provider = UNKNOWN
        if not name or FORBIDDEN_NAME_CHARACTERS & set(name):
            name = UNKNOWN
        if ACCOUNT_ID_PATTERN.fullmatch(account_id) is None:
            account_id = UNDETERMINED_ID
        return cls(provider=provider, account_name=name, account_id=account_id)

    def to_record(self) -> AccountRecord:
        """Return the record form that the account store keeps."""
        return {
            "provider": self.provider,
            "account_name": self.account_name,
            "account_id": self.account_id,
        }

    # Properties
    @property
    def is_determinable(self) -> bool:
        """Whether a real account id is known (so a data folder can be named)."""
        return self.account_id != UNDETERMINED_ID


def verify_token(name: str | None, token: str, owner_of: OwnerLookup) -> AccountDetails:
    """Ask Advent of Code who a token belongs to, turning failures into our errors.

    Args:
        name: The user the token belongs to (used in error messages), or ``None``
            for a sign-in that has no local name yet.
        token: The token to verify.
        owner_of: The owner lookup (aocd's by default; tests pass a fake).

    Returns:
        The account the token belongs to.

    Raises:
        ExpiredTokenError: If Advent of Code reports the token as dead.
        VerificationUnavailableError: If Advent of Code could not be reached.
    """
    try:
        owner = owner_of(token)
    except DeadTokenError as error:
        raise ExpiredTokenError(name=name, token=token) from error
    except (HTTPError, OSError) as error:
        raise VerificationUnavailableError(name=name) from error
    return AccountDetails.parse(owner=owner)


def _prime_user_memo(token: str, account_id: str) -> None:
    """Teach aocd which account a token belongs to, so it never looks it up itself.

    aocd keeps a class-level token-to-id memo and otherwise asks Advent of Code (and
    writes the token into a file). The id is used as the folder name for the user's
    cached data.
    """
    memo = getattr(User, "_token2id", None)
    primed = dict(memo) if memo else {}
    primed[token] = account_id
    # By name: aocd types its memo as None, so assigning a dict would not type-check.
    setattr(User, "_token2id", primed)  # noqa: B010  # typed None by aocd


class AocUser:
    """One named Advent of Code user.

    Built by the registry. The token is held privately and never appears in
    ``repr`` or messages.
    """

    __slots__ = ("_accounts", "_owner_of", "_token", "name")

    # Initialization
    def __init__(
        self,
        name: str,
        token: str,
        accounts: AccountStore,
        owner_of: OwnerLookup,
    ) -> None:
        """Create the user.

        Args:
            name: The local user name.
            token: The user's session token.
            accounts: The store that records this user's account.
            owner_of: The owner lookup used to verify the token.
        """
        self.name = name
        self._token = token
        self._accounts = accounts
        self._owner_of = owner_of

    # Public methods
    def expired_error(self) -> ExpiredTokenError:
        """Build the error for this user's expired token (the token is masked)."""
        return ExpiredTokenError(name=self.name, token=self._token)

    def puzzle(self, year: int, day: int) -> Puzzle:
        """Build a puzzle for exactly this user, cached by account and year.

        The first call verifies the token and records the account (one request to
        Advent of Code); later calls use the record. aocd is never asked to look the
        owner up and never falls back to a default user. The returned puzzle keeps its
        files in ``aoc-data/<account id>/<year>/`` (see :mod:`aoc_framework.cache`).

        Args:
            year: The puzzle year.
            day: The puzzle day.

        Returns:
            A ``CachedPuzzle`` (an aocd ``Puzzle``) bound to this user's token.

        Raises:
            ExpiredTokenError: If the token is dead.
            VerificationUnavailableError: If Advent of Code could not be reached.
            AccountNotRecordedError: If the account cannot be determined.
        """
        # Imported here, not at the top: the cache package imports this one (R-07).
        from aoc_framework.cache import CachedPuzzle, CacheLayout  # noqa: PLC0415  # R-07

        account = self._ensure_account()
        _prime_user_memo(token=self._token, account_id=account.account_id)
        return CachedPuzzle(
            year=year,
            day=day,
            user=User(token=self._token),
            layout=CacheLayout(
                root=self._accounts.directory, account_id=account.account_id
            ),
            name=self.name,
        )

    # Properties
    @property
    def account(self) -> AccountDetails | None:
        """The recorded account details, or ``None`` before the first verification."""
        record = self._accounts.get(name=self.name)
        return None if record is None else AccountDetails.from_record(record=record)

    @property
    def data_dir(self) -> Path:
        """The folder holding this user's cached puzzle data.

        Raises:
            AccountNotRecordedError: If the account has not been recorded yet.
        """
        account = self.account
        if account is None:
            raise AccountNotRecordedError(name=self.name)
        return self._accounts.directory / account.account_id

    # Private methods
    def _ensure_account(self) -> AccountDetails:
        """Return the recorded account, verifying and recording it on first use.

        Raises:
            AccountNotRecordedError: If the verified account cannot be determined.
        """
        recorded = self.account
        if recorded is not None:
            return recorded
        details = verify_token(
            name=self.name, token=self._token, owner_of=self._owner_of
        )
        if not details.is_determinable:
            raise AccountNotRecordedError(name=self.name)
        self._accounts.record_verified(name=self.name, record=details.to_record())
        return details

    # Dunder methods
    def __repr__(self) -> str:
        """Show only the name, never the token."""
        return f"AocUser(name={self.name!r})"
