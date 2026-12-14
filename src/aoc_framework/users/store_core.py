"""Shared building blocks for the user stores.

The name rules, the exclusive lock, :class:`JsonStore` (one owner-only JSON file
replaced atomically) and the account record checks live here so that ``store.py`` (the
token and account views) and ``accounts.py`` (the combined account file) can both use
them without importing each other. ``store.py`` re-exports every public name below.
"""

from __future__ import annotations

# Standard libraries
import contextlib
import fcntl
import json
import os
import re
import time
from dataclasses import dataclass
from typing import TYPE_CHECKING, NotRequired, TypedDict, cast

# Third-party packages
# None
# Local application
from aoc_framework.private_files import (
    PRIVATE_FILE_MODE,
    ensure_private_dir,
    write_private_atomic,
)
from aoc_framework.users.errors import (
    DamagedTokenFileError,
    InvalidUserNameError,
    LockTimeoutError,
)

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


def validate_name(name: str) -> str:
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
def exclusive_lock(path: Path, settings: LockSettings) -> Generator[None]:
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

    # Initialization
    def __init__(
        self, directory: Path, filename: str, lock: LockSettings | None = None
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

    # Public methods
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
        return self._validate(raw=raw)

    def write(self, data: Mapping[str, ValueT]) -> None:
        """Replace the file atomically with ``data``.

        The new contents go to a temporary owner-only file in the same folder, are
        flushed to disk, and then renamed over the target, so a crash never leaves a
        partly written file. The folder is created or tightened to owner-only.

        Args:
            data: The new contents.
        """
        ensure_private_dir(path=self.directory)
        text = json.dumps(self._document(data=data), indent=2, sort_keys=True) + "\n"
        write_private_atomic(path=self.path, text=text)

    # Properties
    @property
    def path(self) -> Path:
        """The file this store reads and writes."""
        return self.directory / self.filename

    # Private methods
    def _damaged(self) -> DamagedTokenFileError:
        """Build the error for an unusable file."""
        return DamagedTokenFileError(path=str(self.path))

    def _document(self, data: Mapping[str, ValueT]) -> object:
        """Return what is written to the file for ``data`` (``data`` itself by default).

        A subclass whose file wraps the entries (for example in a format number)
        overrides this, so the atomic write below is not repeated.
        """
        return data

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

    # Dunder methods
    def __repr__(self) -> str:
        """Show where the store lives, never what it contains."""
        return f"{type(self).__name__}(path={str(self.path)!r})"


class AccountRecord(TypedDict):
    """What is recorded about a user's Advent of Code account (never a token)."""

    provider: str
    account_name: str
    account_id: str
    wait_limit: NotRequired[object]  # an account setting; its validity is checked by
    # the site settings reader, so a bad value never makes the whole file damaged


def describe_record(record: AccountRecord) -> str:
    """Return a short human description of an account, never including a token.

    Args:
        record: The account details.

    Returns:
        The provider and account name, such as ``github/octocat``.
    """
    return f"{record['provider']}/{record['account_name']}"


def check_record(record: object) -> AccountRecord | None:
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
