"""Local storage for user tokens and recorded account details.

Two small JSON files live in the private ``aoc-data/`` folder: ``tokens.json`` (name to
token, aocd-compatible) and ``users.json`` (name to recorded account details, never a
token). Both are written atomically under one exclusive lock, with owner-only
permissions, and a damaged file is reported but never overwritten (FR-004 to FR-006,
FR-009, FR-020).

The shared building blocks (name rules, the lock, :class:`JsonStore`, the account
record checks) live in :mod:`framework.users.store_core` and are re-exported here, so
existing imports from this module keep working.
"""

from typing import TYPE_CHECKING, cast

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


class TokenStore(JsonStore[str]):
    """User names mapped to session tokens, in ``tokens.json``.

    An empty-string token means "registered without a token yet". Every token this
    store reads or writes is registered with the log redaction filter.
    """

    def __init__(self, *, directory: Path, lock: LockSettings | None = None) -> None:
        """Describe the token store.

        Args:
            directory: The private ``aoc-data`` folder.
            lock: How to wait for the lock; the default waits five seconds.
        """
        super().__init__(directory=directory, filename=TOKENS_FILENAME, lock=lock)

    def _validate(self, raw: dict[str, object]) -> dict[str, str]:
        """Require valid names mapped to string tokens, and mask those tokens."""
        tokens: dict[str, str] = {}
        for name, token in raw.items():
            if NAME_PATTERN.fullmatch(name) is None or not isinstance(token, str):
                raise self._damaged()
            tokens[name] = token
            if token:
                TOKEN_FILTER.register(token=token)
        return tokens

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
            tokens = self.read()
            if name in tokens:
                raise UserExistsError(name=name)
            self._require_unused(tokens=tokens, name=name, token=token)
            tokens[name] = token
            self.write(tokens)

    def replace(self, *, name: str, token: str) -> None:
        """Change a registered user's token.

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
            tokens = self.read()
            if name not in tokens:
                raise UnknownUserError(name=name, known=sorted(tokens))
            self._require_unused(tokens=tokens, name=name, token=token)
            tokens[name] = token
            self.write(tokens)

    def check_available(self, *, name: str, token: str) -> None:
        """Check that no other user holds ``token``, without changing anything.

        Args:
            name: The user the token is meant for.
            token: The token to check; an empty token is always available.

        Raises:
            DuplicateTokenError: If the token belongs to another user.
        """
        self._require_unused(tokens=self.read(), name=name, token=token)

    def remove(self, *, name: str) -> None:
        """Unregister a user's token entry.

        Args:
            name: The user name.

        Raises:
            UnknownUserError: If the user is not registered.
        """
        with self.locked():
            tokens = self.read()
            if name not in tokens:
                raise UnknownUserError(name=name, known=sorted(tokens))
            del tokens[name]
            self.write(tokens)

    @staticmethod
    def _require_unused(*, tokens: Mapping[str, str], name: str, token: str) -> None:
        """Refuse a non-empty token that another user already holds."""
        if not token:
            return
        for other, existing in tokens.items():
            if other != name and existing == token:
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


class AccountStore(JsonStore[AccountRecord]):
    """User names mapped to recorded account details, in ``users.json``."""

    def __init__(self, *, directory: Path, lock: LockSettings | None = None) -> None:
        """Describe the account store.

        Args:
            directory: The private ``aoc-data`` folder.
            lock: How to wait for the lock; the default waits five seconds.
        """
        super().__init__(directory=directory, filename=ACCOUNTS_FILENAME, lock=lock)

    def _validate(self, raw: dict[str, object]) -> dict[str, AccountRecord]:
        """Require valid names mapped to well-formed account records."""
        records: dict[str, AccountRecord] = {}
        for name, value in raw.items():
            record = check_record(record=value)
            if NAME_PATTERN.fullmatch(name) is None or record is None:
                raise self._damaged()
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

        Args:
            name: The user name.
            record: The account details to store.

        Raises:
            InvalidUserNameError: If the name is not allowed (nothing is touched).
            ValueError: If ``record`` is not a well-formed account record.
        """
        validate_name(name=name)
        checked = check_record(record=record)
        if checked is None:
            message = f"invalid account record for {name!r}"
            raise ValueError(message)
        with self.locked():
            records = self.read()
            records[name] = _keeping_settings(new=checked, old=records.get(name))
            self.write(records)

    def set_wait_limit(self, *, name: str, seconds: float | None) -> None:
        """Set, replace, or clear (``None``) one account's own wait limit.

        Every other field of the record and every other account stays as it is. The
        check and the write run under one lock.

        Args:
            name: The user name.
            seconds: The wait limit in seconds, or ``None`` to remove the field.

        Raises:
            AccountNotRecordedError: If the user has no recorded account.
            DamagedTokenFileError: If the file is damaged (it is left untouched).
        """
        with self.locked():
            records = self.read()
            record = records.get(name)
            if record is None:
                raise AccountNotRecordedError(name=name)
            kept = {k: v for k, v in record.items() if k != "wait_limit"}
            if seconds is not None:
                kept["wait_limit"] = seconds
            records[name] = cast("AccountRecord", kept)
            self.write(records)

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
        account name) just updates the details.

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
            records = self.read()
            for other, existing in sorted(records.items()):
                if other != name and existing["account_id"] == checked["account_id"]:
                    raise AccountAlreadyRegisteredError(name=name, existing=other)
            recorded = records.get(name)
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
            records[name] = _keeping_settings(new=checked, old=recorded)
            self.write(records)

    def remove(self, *, name: str) -> None:
        """Forget a user's account details; does nothing if none are recorded.

        Args:
            name: The user name.
        """
        with self.locked():
            records = self.read()
            if name not in records:
                return
            del records[name]
            self.write(records)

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
