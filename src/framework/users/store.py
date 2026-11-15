"""Local storage for user tokens and recorded account details.

Two small JSON files live in the private ``aoc-data/`` folder: ``tokens.json`` (name to
token, aocd-compatible) and ``users.json`` (name to recorded account details, never a
token). Both are written atomically under one exclusive lock, with owner-only
permissions, and a damaged file is reported but never overwritten (FR-004 to FR-006,
FR-009, FR-020).
"""

import contextlib
import fcntl
import json
import os
import re
import time
from dataclasses import dataclass
from typing import TYPE_CHECKING, NotRequired, TypedDict, cast

from framework.private_files import (
    PRIVATE_FILE_MODE,
    ensure_private_dir,
    write_private_atomic,
)
from framework.users.errors import (
    AccountAlreadyRegisteredError,
    AccountMismatchError,
    AccountNotRecordedError,
    DamagedTokenFileError,
    DuplicateTokenError,
    InvalidUserNameError,
    LockTimeoutError,
    UnknownUserError,
    UserExistsError,
)
from framework.users.redaction import TOKEN_FILTER

if TYPE_CHECKING:
    from collections.abc import Callable, Generator, Mapping
    from pathlib import Path

TOKENS_FILENAME = "tokens.json"
ACCOUNTS_FILENAME = "users.json"
LOCK_FILENAME = ".tokens.lock"
MAX_NAME_LENGTH = 32
NAME_PATTERN = re.compile(r"[a-z][a-z0-9_-]{0,31}")
ACCOUNT_ID_PATTERN = re.compile(r"[0-9]+", re.ASCII)
PROVIDERS = frozenset({"github", "google", "twitter", "reddit", "unknown"})
RECORD_FIELDS = frozenset({"provider", "account_name", "account_id"})
OPTIONAL_RECORD_FIELDS = frozenset({"wait_limit"})
DEFAULT_LOCK_TIMEOUT = 5.0
DEFAULT_POLL_INTERVAL = 0.05


def validate_name(*, name: str) -> str:
    """Check a user name against the allowed form.

    The form is ``^[a-z][a-z0-9_-]{0,31}$``: 1 to 32 characters, starting with a
    lower-case letter, then lower-case letters, digits, hyphen, or underscore. Names
    are never converted (upper case is rejected, not lower-cased).

    Args:
        name: The proposed user name.

    Returns:
        ``name`` unchanged.

    Raises:
        InvalidUserNameError: If the name does not match the allowed form.
    """
    reason = None
    if not name:
        reason = "the name is empty"
    elif len(name) > MAX_NAME_LENGTH:
        reason = f"the name has {len(name)} characters (maximum {MAX_NAME_LENGTH})"
    elif any(character.isupper() for character in name):
        reason = "upper-case letters are not allowed"
    elif not ("a" <= name[0] <= "z"):
        reason = "the name must start with a lower-case letter"
    elif NAME_PATTERN.fullmatch(name) is None:
        reason = "the name contains a character that is not allowed"
    if reason is not None:
        raise InvalidUserNameError(name=name, reason=reason)
    return name


@dataclass(frozen=True)
class LockSettings:
    """How long to wait for the exclusive lock, and how to measure and wait.

    The clock and sleep functions are injectable so tests never wait for real.
    """

    timeout: float = DEFAULT_LOCK_TIMEOUT
    poll_interval: float = DEFAULT_POLL_INTERVAL
    clock: Callable[[], float] = time.monotonic
    sleep: Callable[[float], None] = time.sleep


@contextlib.contextmanager
def exclusive_lock(*, path: Path, settings: LockSettings) -> Generator[None]:
    """Hold an exclusive lock on ``path`` for the duration of the block.

    Args:
        path: The lock file; created owner-only (with its folder) if missing.
        settings: How long to wait for the lock.

    Yields:
        Nothing; the lock is held until the block exits, normally or by an error.

    Raises:
        LockTimeoutError: If the lock could not be taken within ``settings.timeout``.
    """
    ensure_private_dir(path=path.parent)
    descriptor = os.open(path, os.O_RDWR | os.O_CREAT, PRIVATE_FILE_MODE)
    try:
        os.fchmod(descriptor, PRIVATE_FILE_MODE)
        deadline = settings.clock() + settings.timeout
        while True:
            try:
                fcntl.flock(descriptor, fcntl.LOCK_EX | fcntl.LOCK_NB)
            except BlockingIOError:
                if settings.clock() >= deadline:
                    raise LockTimeoutError(
                        path=str(path), seconds=settings.timeout
                    ) from None
                settings.sleep(settings.poll_interval)
            else:
                break
        yield
    finally:
        os.close(descriptor)


class JsonStore[ValueT]:
    """A JSON object stored in one owner-only file, replaced atomically.

    Subclasses validate the decoded contents by overriding :meth:`_validate`. Mutating
    methods in subclasses wrap their read-modify-write in :meth:`locked`.
    """

    def __init__(
        self, *, directory: Path, filename: str, lock: LockSettings | None = None
    ) -> None:
        """Describe the store; nothing is created or read yet.

        Args:
            directory: The private folder holding the file and the lock file.
            filename: The file name inside ``directory``.
            lock: How to wait for the lock; the default waits five seconds.
        """
        self.directory = directory
        self.filename = filename
        self._lock = lock if lock is not None else LockSettings()

    @property
    def path(self) -> Path:
        """The file this store reads and writes."""
        return self.directory / self.filename

    def __repr__(self) -> str:
        """Show where the store lives, never what it contains."""
        return f"{type(self).__name__}(path={str(self.path)!r})"

    def _damaged(self) -> DamagedTokenFileError:
        """Build the error for an unusable file."""
        return DamagedTokenFileError(path=str(self.path))

    def _validate(self, raw: dict[str, object]) -> dict[str, ValueT]:
        """Check the decoded object and return it with its proper value type.

        Args:
            raw: The decoded JSON object.

        Returns:
            The validated contents.

        Raises:
            DamagedTokenFileError: If the contents are not acceptable.
        """
        return cast("dict[str, ValueT]", raw)

    def read(self) -> dict[str, ValueT]:
        """Read the file.

        Returns:
            The validated contents; empty when the file does not exist.

        Raises:
            DamagedTokenFileError: If the file is empty, unreadable, not valid JSON,
                not a JSON object, or fails validation. The file is left untouched.
        """
        try:
            text = self.path.read_text(encoding="utf-8")
        except FileNotFoundError:
            return {}
        except (OSError, UnicodeDecodeError) as error:
            raise self._damaged() from error
        if not text.strip():
            raise self._damaged()
        try:
            raw = json.loads(text)
        except json.JSONDecodeError as error:
            raise self._damaged() from error
        if not isinstance(raw, dict):
            raise self._damaged()
        return self._validate(raw)

    def write(self, data: Mapping[str, ValueT]) -> None:
        """Replace the file atomically with ``data``.

        The new contents go to a temporary owner-only file in the same folder, are
        flushed to disk, and then renamed over the target, so a crash never leaves a
        partly written file. The folder is created or tightened to owner-only.

        Args:
            data: The new contents.
        """
        ensure_private_dir(path=self.directory)
        text = json.dumps(data, indent=2, sort_keys=True) + "\n"
        write_private_atomic(path=self.path, text=text)

    @contextlib.contextmanager
    def locked(self) -> Generator[None]:
        """Hold the shared exclusive lock for a read-modify-write.

        Yields:
            Nothing; the lock is released when the block exits.

        Raises:
            LockTimeoutError: If the lock could not be taken in time.
        """
        with exclusive_lock(path=self.directory / LOCK_FILENAME, settings=self._lock):
            yield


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


class AccountRecord(TypedDict):
    """What is recorded about a user's Advent of Code account (never a token)."""

    provider: str
    account_name: str
    account_id: str
    wait_limit: NotRequired[object]  # an account setting; its validity is checked by
    # the site settings reader, so a bad value never makes the whole file damaged


def describe_record(*, record: AccountRecord) -> str:
    """Return a short human description of an account, never including a token.

    Args:
        record: The account details.

    Returns:
        The provider and account name, such as ``github/octocat``.
    """
    return f"{record['provider']}/{record['account_name']}"


def _check_record(*, record: object) -> AccountRecord | None:
    """Return ``record`` as an :class:`AccountRecord`, or ``None`` if it is invalid."""
    if not isinstance(record, dict):
        return None
    fields = set(record)
    if not RECORD_FIELDS <= fields <= RECORD_FIELDS | OPTIONAL_RECORD_FIELDS:
        return None
    provider = record["provider"]
    account_name = record["account_name"]
    account_id = record["account_id"]
    if not all(
        isinstance(value, str) for value in (provider, account_name, account_id)
    ):
        return None
    if (
        provider not in PROVIDERS
        or not account_name
        or ACCOUNT_ID_PATTERN.fullmatch(account_id) is None
    ):
        return None
    checked: AccountRecord = {
        "provider": provider,
        "account_name": account_name,
        "account_id": account_id,
    }
    if "wait_limit" in record:
        checked["wait_limit"] = record["wait_limit"]
    return checked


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
            record = _check_record(record=value)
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
        checked = _check_record(record=record)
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
        checked = _check_record(record=record)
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
