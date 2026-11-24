"""The account book: change stored accounts, each change in one atomic write.

Every operation reads the combined file, decides, and writes it back once under the
shared lock, so an entry is never left half changed (feature 004, FR-016). A refusal
raises before anything is written, and no result or message shows a token.
"""

from typing import TYPE_CHECKING, cast

from framework.users.accounts import AccountsFile, Entry
from framework.users.errors import NameInUseError, UnknownUserError
from framework.users.redaction import TOKEN_FILTER
from framework.users.registration import (
    Adopt,
    Create,
    Outcome,
    Plan,
    RecordAccount,
    Refuse,
    Registration,
    ReplaceToken,
    plan_registration,
)
from framework.users.store_core import validate_name

if TYPE_CHECKING:
    import contextlib
    from pathlib import Path

    from framework.users.models import AccountDetails
    from framework.users.store_core import LockSettings

ACCOUNT_KEYS = ("provider", "account_name", "account_id")


def _with_account(*, entry: Entry, details: AccountDetails) -> Entry:
    """Return ``entry`` with ``details`` as its account, keeping its settings."""
    kept_limit = {"wait_limit": entry["wait_limit"]} if "wait_limit" in entry else {}
    base = {
        key: value
        for key, value in entry.items()
        if key not in (*ACCOUNT_KEYS, "wait_limit")
    }
    record = details.to_record()
    return cast("Entry", {**base, **record, **kept_limit})


class AccountBook:
    """Operations on the stored accounts that must change several fields at once."""

    def __init__(self, *, directory: Path, lock: LockSettings | None = None) -> None:
        """Describe the book; nothing is read or created yet.

        Args:
            directory: The private ``aoc-data`` folder.
            lock: How to wait for the lock; the default waits five seconds.
        """
        self._file = AccountsFile(directory=directory, lock=lock)

    def __repr__(self) -> str:
        """Show where the book lives, never what it holds."""
        return f"AccountBook(path={str(self._file.path)!r})"

    def locked(self) -> contextlib.AbstractContextManager[None]:
        """Hold the shared exclusive lock (for tests and for callers that combine)."""
        return self._file.locked()

    def register(self, *, details: AccountDetails, token: str) -> Registration:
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

    @staticmethod
    def _apply(
        *,
        plan: Plan,
        entries: dict[str, Entry],
        details: AccountDetails,
        token: str,
    ) -> tuple[str, Outcome]:
        """Change ``entries`` as the plan says (or raise the refusal)."""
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

    def rename(self, *, name: str, new_name: str) -> None:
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

    def remove_entry(self, *, name: str) -> None:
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
