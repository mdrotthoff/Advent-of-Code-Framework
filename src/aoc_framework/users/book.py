"""The account book: change stored accounts, each change in one atomic write.

Every operation reads the combined file, decides, and writes it back once under the
shared lock, so an entry is never left half changed (feature 004, FR-016). A refusal
raises before anything is written, and no result or message shows a token.
"""

from __future__ import annotations

# Standard libraries
from typing import TYPE_CHECKING, cast

# Third-party packages
# None
# Local application
from aoc_framework.users.accounts import (
    AccountsFile,
    Entry,
    account_of,
    require_free_account,
    require_unused_token,
)
from aoc_framework.users.errors import (
    AccountMismatchError,
    NameInUseError,
    NeedsSignInError,
    UnknownUserError,
)
from aoc_framework.users.models import AccountDetails
from aoc_framework.users.naming import derive_name
from aoc_framework.users.redaction import TOKEN_FILTER
from aoc_framework.users.registration import (
    Adopt,
    AlignResult,
    Create,
    Outcome,
    Plan,
    RecordAccount,
    Refuse,
    Registration,
    ReplaceToken,
    plan_registration,
)
from aoc_framework.users.store_core import describe_record, validate_name

if TYPE_CHECKING:
    import contextlib
    from collections.abc import Mapping
    from pathlib import Path

    from aoc_framework.users.store_core import LockSettings

ACCOUNT_KEYS = ("provider", "account_name", "account_id")


def _with_account(entry: Entry, details: AccountDetails) -> Entry:
    """Return ``entry`` with ``details`` as its account, keeping its settings."""
    kept_limit = {"wait_limit": entry["wait_limit"]} if "wait_limit" in entry else {}
    base = {
        key: value
        for key, value in entry.items()
        if key not in (*ACCOUNT_KEYS, "wait_limit")
    }
    record = details.to_record()
    return cast("Entry", {**base, **record, **kept_limit})


def derived_name_of(entries: Mapping[str, Entry], name: str) -> str:
    """Return the name ``derive_name`` gives to the verified entry ``name``.

    The names of the *other* verified accounts count as taken, so an entry that was
    given an id suffix because another account holds the base name still matches.

    Raises:
        NeedsSignInError: If the entry has no verified account.
        NameNotDerivableError: If the entry's provider cannot be used.
    """
    record = account_of(entry=entries[name])
    if record is None:
        raise NeedsSignInError(name=name)
    others = {
        other
        for other, entry in entries.items()
        if other != name and account_of(entry=entry)
    }
    return derive_name(details=AccountDetails.from_record(record=record), taken=others)


class AccountBook:
    """Operations on the stored accounts that must change several fields at once."""

    # Initialization
    def __init__(self, directory: Path, lock: LockSettings | None = None) -> None:
        """Describe the book; nothing is read or created yet.

        Args:
            directory: The private ``aoc-data`` folder.
            lock: How to wait for the lock; the default waits five seconds.
        """
        self._file = AccountsFile(directory=directory, lock=lock)

    # Public methods
    def align(self, name: str) -> AlignResult:
        """Rename one entry to the name derived from its account, in one write.

        Args:
            name: The entry to align.

        Returns:
            The old and the new name, and whether anything changed.

        Raises:
            UnknownUserError: If ``name`` is not stored (the known names are listed).
            NeedsSignInError: If the entry has no verified account.
            NameNotDerivableError: If the provider cannot be used.
            NameInUseError: If an entry without a verified account uses the new name.
            LockTimeoutError: If the shared lock was not free in time.
        """
        with self._file.locked():
            entries = self._file.read()
            if name not in entries:
                raise UnknownUserError(name=name, known=sorted(entries))
            derived = derived_name_of(entries=entries, name=name)
            if derived == name:
                return AlignResult(old=name, new=name, changed=False)
            if derived in entries:
                raise NameInUseError(name=derived)
            entries[derived] = entries.pop(name)
            self._file.write(entries)
        return AlignResult(old=name, new=derived, changed=True)

    def entries(self) -> dict[str, Entry]:
        """Return a snapshot of every stored entry; nothing is written.

        Raises:
            DamagedTokenFileError: If the stored file is damaged.
        """
        return self._file.read()

    def locked(self) -> contextlib.AbstractContextManager[None]:
        """Hold the shared exclusive lock (for tests and for callers that combine)."""
        return self._file.locked()

    def refresh(
        self,
        name: str,
        details: AccountDetails,
        token: str,
        allow_owner_change: bool = False,
    ) -> None:
        """Store a refreshed token and its verified account for one user, in one write.

        The checks run in the order the refresh always used: a token held by another
        entry, an account held by another name, then a different recorded account. For
        an entry that was never verified the account is recorded under its own name.

        Args:
            name: The user being refreshed.
            details: The verified account of the new token.
            token: The new, verified token.
            allow_owner_change: Permit a different account than the recorded one.

        Raises:
            UnknownUserError: If ``name`` is not stored.
            DuplicateTokenError: If another entry holds the token.
            AccountAlreadyRegisteredError: If another name holds the account.
            AccountMismatchError: If the recorded account differs and a change was
                not allowed.
        """
        TOKEN_FILTER.register(token=token)
        with self._file.locked():
            entries = self._file.read()
            if name not in entries:
                raise UnknownUserError(name=name, known=sorted(entries))
            require_unused_token(entries=entries, name=name, token=token)
            require_free_account(
                entries=entries, name=name, account_id=details.account_id
            )
            recorded = account_of(entry=entries[name])
            if (
                recorded is not None
                and recorded["account_id"] != details.account_id
                and not allow_owner_change
            ):
                raise AccountMismatchError(
                    name=name,
                    recorded=describe_record(record=recorded),
                    found=details.describe(),
                )
            replaced = cast("Entry", {**entries[name], "token": token})
            entries[name] = _with_account(entry=replaced, details=details)
            self._file.write(entries)

    def register(self, details: AccountDetails, token: str) -> Registration:
        """Register a verified account and its token in one write.

        Args:
            details: The verified account.
            token: The verified token.

        Returns:
            The local name used and what was done.

        Raises:
            NameNotDerivableError: If the provider is not supported.
            DuplicateTokenError: If another entry holds the token.
            NameInUseError: If an entry without a verified account uses the name.
            LockTimeoutError: If the shared lock was not free in time.
            DamagedTokenFileError: If the stored file is damaged.
        """
        TOKEN_FILTER.register(token=token)
        with self._file.locked():
            entries = self._file.read()
            plan = plan_registration(entries=entries, details=details, token=token)
            name, outcome = self._apply(
                plan=plan, entries=entries, details=details, token=token
            )
            self._file.write(entries)
        return Registration(name=name, account=details, outcome=outcome)

    def remove_entry(self, name: str) -> None:
        """Delete a whole entry: its token, account and settings go together.

        Args:
            name: The entry to delete.

        Raises:
            UnknownUserError: If ``name`` is not stored (the known names are listed).
        """
        with self._file.locked():
            entries = self._file.read()
            if name not in entries:
                raise UnknownUserError(name=name, known=sorted(entries))
            del entries[name]
            self._file.write(entries)

    def rename(self, name: str, new_name: str) -> None:
        """Move a whole entry (token, account, settings) to another local name.

        Args:
            name: The entry to move.
            new_name: The new, valid, unused name.

        Raises:
            UnknownUserError: If ``name`` is not stored (the known names are listed).
            InvalidUserNameError: If ``new_name`` is not allowed.
            NameInUseError: If an entry named ``new_name`` exists.
        """
        validate_name(name=new_name)
        with self._file.locked():
            entries = self._file.read()
            if name not in entries:
                raise UnknownUserError(name=name, known=sorted(entries))
            if new_name in entries:
                raise NameInUseError(name=new_name)
            entries[new_name] = entries.pop(name)
            self._file.write(entries)

    # Private methods
    @staticmethod
    def _apply(
        plan: Plan,
        entries: dict[str, Entry],
        details: AccountDetails,
        token: str,
    ) -> tuple[str, Outcome]:
        """Change ``entries`` as the plan says (or raise the refusal).

        Raises:
            UserError: The refused plan's error (``DuplicateTokenError``,
                ``NameInUseError`` or ``NameNotDerivableError``).
        """
        match plan:
            case Refuse(error=error):
                raise error
            case Create(name=name):
                entries[name] = _with_account(entry={"token": token}, details=details)
                return name, Outcome.CREATED
            case ReplaceToken(name=name):
                replaced = cast("Entry", {**entries[name], "token": token})
                entries[name] = _with_account(entry=replaced, details=details)
                return name, Outcome.TOKEN_REPLACED
            case Adopt(old_name=old, new_name=new):
                moved = entries.pop(old)
                entries[new] = _with_account(entry=moved, details=details)
                return new, Outcome.ADOPTED
            case RecordAccount(name=name):
                entries[name] = _with_account(entry=entries[name], details=details)
                return name, Outcome.ADOPTED
        raise AssertionError(plan)  # pragma: no cover  # every plan kind is handled

    # Dunder methods
    def __repr__(self) -> str:
        """Show where the book lives, never what it holds."""
        return f"AccountBook(path={str(self._file.path)!r})"
