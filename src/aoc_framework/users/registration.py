"""Decide how a verified account is registered (feature 004, FR-005 to FR-011).

:func:`plan_registration` is a pure function: given the stored entries, the verified
account and its token it returns what to do, or why it is refused, and never touches a
file. :class:`aoc_framework.users.book.AccountBook` applies the result in one atomic
write. Nothing here holds a token in a result.
"""

from __future__ import annotations

# Standard libraries
from dataclasses import dataclass
from enum import StrEnum, auto
from typing import TYPE_CHECKING

# Third-party packages
# None
# Local application
from aoc_framework.users.accounts import Entry, account_of, is_verified
from aoc_framework.users.errors import (
    DuplicateTokenError,
    NameInUseError,
    NameNotDerivableError,
    UserError,
)
from aoc_framework.users.models import (
    AccountDetails,  # noqa: TC001  # a public annotation names it
)
from aoc_framework.users.naming import SUPPORTED_PROVIDERS, derive_name

if TYPE_CHECKING:
    from collections.abc import Mapping


@dataclass(frozen=True)
class Create:
    """Add a new entry under ``name`` with the token and the account."""

    name: str


@dataclass(frozen=True)
class ReplaceToken:
    """Replace the token of the entry that already holds the account."""

    name: str


@dataclass(frozen=True)
class Adopt:
    """Rename a never-verified entry that holds the token and record the account."""

    old_name: str
    new_name: str


@dataclass(frozen=True)
class RecordAccount:
    """Record the account on a never-verified entry that already has the right name."""

    name: str


@dataclass(frozen=True)
class Refuse:
    """Store nothing and raise ``error``."""

    error: UserError


type Plan = Create | ReplaceToken | Adopt | RecordAccount | Refuse


class Outcome(StrEnum):
    """What a registration did, for the owner."""

    CREATED = auto()
    TOKEN_REPLACED = auto()
    ADOPTED = auto()


@dataclass(frozen=True)
class Registration:
    """The result of ``sign_in`` or ``enter_token``; it never holds a token.

    Attributes:
        name: The local name the account is stored under.
        account: The account that was verified.
        outcome: What was done: ``created``, ``token_replaced`` or ``adopted``.
    """

    name: str
    account: AccountDetails
    outcome: Outcome


@dataclass(frozen=True)
class AlignResult:
    """The result of ``align_user_name``.

    Attributes:
        old: The local name before the call.
        new: The local name derived from the account.
        changed: Whether the entry was renamed.
    """

    old: str
    new: str
    changed: bool


def _holder_of_token(entries: Mapping[str, Entry], token: str) -> str | None:
    """Return the entry that holds ``token``; an empty token is never held."""
    if not token:
        return None
    for name, entry in entries.items():
        if entry["token"] == token:
            return name
    return None


def _holder_of_account(entries: Mapping[str, Entry], account_id: str) -> str | None:
    """Return the entry whose recorded account has ``account_id``."""
    for name, entry in entries.items():
        record = account_of(entry=entry)
        if record is not None and record["account_id"] == account_id:
            return name
    return None


def _plan_new_account(
    entries: Mapping[str, Entry],
    details: AccountDetails,
    token_holder: str | None,
) -> Plan:
    """Plan for an account that no entry holds yet."""
    verified = {name for name, entry in entries.items() if is_verified(entry=entry)}
    derived = derive_name(details=details, taken=verified)
    if token_holder is not None and token_holder in verified:
        return Refuse(error=DuplicateTokenError(name=derived, other=token_holder))
    if token_holder == derived:
        return RecordAccount(name=derived)
    if derived in entries:
        return Refuse(error=NameInUseError(name=derived))
    if token_holder is not None:
        return Adopt(old_name=token_holder, new_name=derived)
    return Create(name=derived)


def plan_registration(
    entries: Mapping[str, Entry], details: AccountDetails, token: str
) -> Plan:
    """Decide how to register a verified account and its token.

    Args:
        entries: The stored entries; never changed.
        details: The verified account (a real account id).
        token: The verified token; an empty token is never held by any entry.

    Returns:
        What to do: create, replace the token, adopt a never-verified entry that
        holds the token, record the account on such an entry, or refuse.
    """
    if details.provider not in SUPPORTED_PROVIDERS:
        return Refuse(error=NameNotDerivableError(provider=details.provider))
    token_holder = _holder_of_token(entries=entries, token=token)
    account_holder = _holder_of_account(entries=entries, account_id=details.account_id)
    if account_holder is None:
        return _plan_new_account(
            entries=entries, details=details, token_holder=token_holder
        )
    if token_holder in (None, account_holder):
        return ReplaceToken(name=account_holder)
    return Refuse(
        error=DuplicateTokenError(name=account_holder, other=str(token_holder))
    )
