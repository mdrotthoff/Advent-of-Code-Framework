"""Local storage for user tokens and recorded account details.

Tokens and recorded account details live in one combined file in the private
``aoc-data/`` folder, ``accounts.json`` (see :mod:`framework.users.accounts`).
:class:`TokenStore` and :class:`AccountStore` are two views over it: the first sees the
names and tokens, the second the recorded accounts and their own settings. Every
change is one read-modify-write under the shared lock and one atomic write, and a
damaged file is reported but never overwritten (FR-004 to FR-006, FR-009, FR-020 of
feature 001; FR-016 of feature 004).

The shared building blocks (name rules, the lock, :class:`JsonStore`, the account
record checks) live in :mod:`framework.users.store_core` and are re-exported here, so
existing imports from this module keep working.
"""

from typing import TYPE_CHECKING, cast

from framework.users.accounts import AccountsFile, Entry, account_of, is_verified
from framework.users.errors import (
    AccountAlreadyRegisteredError,
    AccountMismatchError,
    AccountNotRecordedError,
    DuplicateTokenError,
    UnknownUserError,
    UserExistsError,
)
from framework.users.redaction import TOKEN_FILTER
from framework.users.store_core import (
    ACCOUNT_ID_PATTERN,
    ACCOUNTS_FILENAME,
    DEFAULT_LOCK_TIMEOUT,
    DEFAULT_POLL_INTERVAL,
    LOCK_FILENAME,
    MAX_NAME_LENGTH,
    NAME_PATTERN,
    OPTIONAL_RECORD_FIELDS,
    PROVIDERS,
    RECORD_FIELDS,
    TOKENS_FILENAME,
    AccountRecord,
    JsonStore,
    LockSettings,
    check_record,
    describe_record,
    exclusive_lock,
    validate_name,
)

if TYPE_CHECKING:
    import contextlib
    from collections.abc import Mapping
    from pathlib import Path

__all__ = [
    "ACCOUNTS_FILENAME",
    "ACCOUNT_ID_PATTERN",
    "DEFAULT_LOCK_TIMEOUT",
    "DEFAULT_POLL_INTERVAL",
    "LOCK_FILENAME",
    "MAX_NAME_LENGTH",
    "NAME_PATTERN",
    "OPTIONAL_RECORD_FIELDS",
    "PROVIDERS",
    "RECORD_FIELDS",
    "TOKENS_FILENAME",
    "AccountRecord",
    "AccountStore",
    "JsonStore",
    "LockSettings",
    "TokenStore",
    "check_record",
    "describe_record",
    "exclusive_lock",
    "validate_name",
]


ACCOUNT_KEYS = ("provider", "account_name", "account_id", "wait_limit")


class _AccountsView:
    """What the two views share: the combined file and the shared lock."""

    def __init__(self, *, directory: Path, lock: LockSettings | None = None) -> None:
        """Describe the view; nothing is read or created yet.

        Args:
            directory: The private ``aoc-data`` folder.
            lock: How to wait for the lock; the default waits five seconds.
        """
        self._file = AccountsFile(directory=directory, lock=lock)

    def __repr__(self) -> str:
        """Show where the view lives, never what it contains."""
        return f"{type(self).__name__}(path={str(self.path)!r})"

    @property
    def directory(self) -> Path:
        """The private data folder."""
        return self._file.directory

    @property
    def path(self) -> Path:
        """The combined file this view reads and writes."""
        return self._file.path

    def locked(self) -> contextlib.AbstractContextManager[None]:
        """Hold the shared exclusive lock for a read-modify-write."""
        return self._file.locked()


def _without_account(entry: Entry) -> dict[str, object]:
    """Return a copy of ``entry`` without its account fields and its wait limit."""
    return {key: value for key, value in entry.items() if key not in ACCOUNT_KEYS}


class TokenStore(_AccountsView):
    """User names mapped to session tokens (a view over ``accounts.json``).

    An empty-string token means "registered without a token yet". Every token this
    store reads or writes is registered with the log redaction filter.
    """

    def read(self) -> dict[str, str]:
        """Return every name with its token (empty when it has none)."""
        return {name: entry["token"] for name, entry in self._file.read().items()}

    def names(self) -> list[str]:
        """Return the registered user names, sorted."""
        return sorted(self.read())

    def token_for(self, *, name: str) -> str:
        """Return a user's token.

        Args:
            name: The user name.

        Returns:
            The stored token, which is empty when the user has none yet.

        Raises:
            UnknownUserError: If the user is not registered.
        """
        tokens = self.read()
        if name not in tokens:
            raise UnknownUserError(name=name, known=sorted(tokens))
        return tokens[name]

    def add(self, *, name: str, token: str = "") -> None:
        """Register a new user, optionally with a token.

        Args:
            name: The new user name.
            token: The user's token; empty registers the user without one.

        Raises:
            InvalidUserNameError: If the name is not allowed (nothing is touched).
            UserExistsError: If the name is already registered.
            DuplicateTokenError: If the token belongs to another user.
        """
        validate_name(name=name)
        if token:
            TOKEN_FILTER.register(token=token)
        with self.locked():
            entries = self._file.read()
            if name in entries:
                raise UserExistsError(name=name)
            self._require_unused(entries=entries, name=name, token=token)
            entries[name] = {"token": token}
            self._file.write(entries)

    def replace(self, *, name: str, token: str) -> None:
        """Change a registered user's token, keeping its account and settings.

        Args:
            name: The user name.
            token: The new, non-empty token.

        Raises:
            ValueError: If ``token`` is empty.
            InvalidUserNameError: If the name is not allowed (nothing is touched).
            UnknownUserError: If the user is not registered.
            DuplicateTokenError: If the token belongs to another user.
        """
        if not token:
            message = "token must not be empty; use refresh_token to obtain one"
            raise ValueError(message)
        validate_name(name=name)
        TOKEN_FILTER.register(token=token)
        with self.locked():
            entries = self._file.read()
            if name not in entries:
                raise UnknownUserError(name=name, known=sorted(entries))
            self._require_unused(entries=entries, name=name, token=token)
            entries[name] = cast("Entry", {**entries[name], "token": token})
            self._file.write(entries)

    def check_available(self, *, name: str, token: str) -> None:
        """Check that no other user holds ``token``, without changing anything.

        Args:
            name: The user the token is meant for.
            token: The token to check; an empty token is always available.

        Raises:
            DuplicateTokenError: If the token belongs to another user.
        """
        self._require_unused(entries=self._file.read(), name=name, token=token)

    def remove(self, *, name: str) -> None:
        """Unregister a user: its token, its account and its settings go together.

        Args:
            name: The user name.

        Raises:
            UnknownUserError: If the user is not registered.
        """
        with self.locked():
            entries = self._file.read()
            if name not in entries:
                raise UnknownUserError(name=name, known=sorted(entries))
            del entries[name]
            self._file.write(entries)

    @staticmethod
    def _require_unused(*, entries: Mapping[str, Entry], name: str, token: str) -> None:
        """Refuse a non-empty token that another user already holds."""
        if not token:
            return
        for other, entry in entries.items():
            if other != name and entry["token"] == token:
                raise DuplicateTokenError(name=name, other=other)


def _keeping_settings(
    *, new: AccountRecord, old: AccountRecord | None
) -> AccountRecord:
    """Carry an account's settings over to the record that replaces ``old``.

    Settings such as ``wait_limit`` belong to the account, not to the recorded
    account details, so replacing the details must not lose them. A record that
    brings its own value keeps it.
    """
    if old is not None and "wait_limit" in old and "wait_limit" not in new:
        return {**new, "wait_limit": old["wait_limit"]}
    return new


def _with_account(*, entry: Entry | None, record: AccountRecord) -> Entry:
    """Return ``entry`` (or a token-less one) with ``record`` as its account."""
    base = _without_account(entry) if entry is not None else {"token": ""}
    return cast("Entry", {**base, **record})


class AccountStore(_AccountsView):
    """User names mapped to recorded account details (a view over ``accounts.json``).

    Only entries with a recorded account are seen; a record carries the account's
    own settings such as ``wait_limit``.
    """

    @staticmethod
    def _require_free_account(
        *, entries: Mapping[str, Entry], name: str, record: AccountRecord
    ) -> None:
        """Refuse an account that another entry holds (one account, one name)."""
        for other, existing in sorted(entries.items()):
            other_account = account_of(existing)
            if (
                other != name
                and other_account is not None
                and other_account["account_id"] == record["account_id"]
            ):
                raise AccountAlreadyRegisteredError(name=name, existing=other)

    def read(self) -> dict[str, AccountRecord]:
        """Return the recorded account of every entry that has one."""
        records: dict[str, AccountRecord] = {}
        for name, entry in self._file.read().items():
            record = account_of(entry)
            if record is not None:
                records[name] = record
        return records

    def names(self) -> list[str]:
        """Return the names that have a recorded account, sorted."""
        return sorted(self.read())

    def get(self, *, name: str) -> AccountRecord | None:
        """Return a user's recorded account.

        Args:
            name: The user name.

        Returns:
            The record, or ``None`` when no account is recorded yet.
        """
        return self.read().get(name)

    def set(self, *, name: str, record: AccountRecord) -> None:
        """Record (or replace) a user's account details.

        An entry that does not exist yet is created without a token.

        Args:
            name: The user name.
            record: The account details to store.

        Raises:
            InvalidUserNameError: If the name is not allowed (nothing is touched).
            ValueError: If ``record`` is not a well-formed account record.
            AccountAlreadyRegisteredError: If another user already holds the account.
        """
        validate_name(name=name)
        checked = check_record(record=record)
        if checked is None:
            message = f"invalid account record for {name!r}"
            raise ValueError(message)
        with self.locked():
            entries = self._file.read()
            self._require_free_account(entries=entries, name=name, record=checked)
            entry = entries.get(name)
            kept = _keeping_settings(
                new=checked, old=None if entry is None else account_of(entry)
            )
            entries[name] = _with_account(entry=entry, record=kept)
            self._file.write(entries)

    def set_wait_limit(self, *, name: str, seconds: float | None) -> None:
        """Set, replace, or clear (``None``) one account's own wait limit.

        Every other field of the entry and every other account stays as it is. The
        check and the write run under one lock.

        Args:
            name: The user name.
            seconds: The wait limit in seconds, or ``None`` to remove the field.

        Raises:
            AccountNotRecordedError: If the user has no recorded account.
            DamagedTokenFileError: If the file is damaged (it is left untouched).
        """
        with self.locked():
            entries = self._file.read()
            entry = entries.get(name)
            if entry is None or not is_verified(entry):
                raise AccountNotRecordedError(name=name)
            kept = {key: value for key, value in entry.items() if key != "wait_limit"}
            if seconds is not None:
                kept["wait_limit"] = seconds
            entries[name] = cast("Entry", kept)
            self._file.write(entries)

    def record_verified(
        self,
        *,
        name: str,
        record: AccountRecord,
        allow_owner_change: bool = False,
    ) -> None:
        """Record the account a verified token belongs to, applying the account rules.

        The whole check-and-write runs under one lock, so two processes can never both
        claim the same account. Recording the same account again (even under a new
        account name) just updates the details. An entry that does not exist yet is
        created without a token.

        Args:
            name: The user the verified token belongs to.
            record: The verified account details.
            allow_owner_change: Permit replacing a different, previously recorded
                account for this user.

        Raises:
            InvalidUserNameError: If the name is not allowed (nothing is touched).
            ValueError: If ``record`` is not a well-formed account record.
            AccountAlreadyRegisteredError: If another user already holds the account.
            AccountMismatchError: If the user has a different recorded account and
                ``allow_owner_change`` is false.
        """
        validate_name(name=name)
        checked = check_record(record=record)
        if checked is None:
            message = f"invalid account record for {name!r}"
            raise ValueError(message)
        with self.locked():
            entries = self._file.read()
            self._require_free_account(entries=entries, name=name, record=checked)
            entry = entries.get(name)
            recorded = None if entry is None else account_of(entry)
            if (
                recorded is not None
                and recorded["account_id"] != checked["account_id"]
                and not allow_owner_change
            ):
                raise AccountMismatchError(
                    name=name,
                    recorded=describe_record(record=recorded),
                    found=describe_record(record=checked),
                )
            kept = _keeping_settings(new=checked, old=recorded)
            entries[name] = _with_account(entry=entry, record=kept)
            self._file.write(entries)

    def remove(self, *, name: str) -> None:
        """Forget a user's account details; does nothing if none are recorded.

        The user's token stays.

        Args:
            name: The user name.
        """
        with self.locked():
            entries = self._file.read()
            entry = entries.get(name)
            if entry is None or not is_verified(entry):
                return
            entries[name] = cast("Entry", _without_account(entry))
            self._file.write(entries)

    def name_for_account(self, *, account_id: str) -> str | None:
        """Find which user holds an account.

        Args:
            account_id: The Advent of Code account id.

        Returns:
            The user name whose recorded account has this id, or ``None``.
        """
        for name, record in sorted(self.read().items()):
            if record["account_id"] == account_id:
                return name
        return None
