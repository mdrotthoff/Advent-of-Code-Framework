"""The combined account file: every account's token, details and settings in one file.

``aoc-data/accounts.json`` holds, for each local name, the session token, the recorded
Advent of Code account (provider, account name, account id) and the account's own
settings such as ``wait_limit``. One atomic write changes an entry completely, so a
stop between two files can no longer leave a token and its account apart (feature 004,
FR-016). Nothing here prints or logs a token, and a damaged file is reported by name
but never repaired or overwritten (FR-006 of feature 001).
"""

from __future__ import annotations

# Standard libraries
import contextlib
import logging
import threading
from typing import TYPE_CHECKING, NotRequired, TypedDict, cast

# Third-party packages
# None
# Local application
from aoc_framework.users.errors import (
    AccountAlreadyRegisteredError,
    DamagedTokenFileError,
    DuplicateTokenError,
    LockTimeoutError,
)
from aoc_framework.users.legacy import LegacyAccounts, LegacyTokens
from aoc_framework.users.redaction import TOKEN_FILTER
from aoc_framework.users.store_core import (
    ACCOUNTS_FILENAME,
    NAME_PATTERN,
    RECORD_FIELDS,
    TOKENS_FILENAME,
    AccountRecord,
    JsonStore,
    LockSettings,
    check_record,
)

if TYPE_CHECKING:
    from collections.abc import Generator, Mapping
    from pathlib import Path

logger = logging.getLogger(__name__)

FILENAME = "accounts.json"
FORMAT = 1
TOP_LEVEL_KEYS = frozenset({"format", "accounts"})
LEGACY_FILES = f"{TOKENS_FILENAME} and {ACCOUNTS_FILENAME}"


class Entry(TypedDict):
    """One stored account: its token and, once verified, its recorded account.

    The three account fields appear together or not at all (none means the entry needs
    a sign-in). Any other key found in the file is kept unchanged when it is rewritten.
    """

    token: str
    provider: NotRequired[str]
    account_name: NotRequired[str]
    account_id: NotRequired[str]
    wait_limit: NotRequired[object]


def is_verified(entry: Entry) -> bool:
    """Return whether the entry has a recorded Advent of Code account."""
    return set(entry) >= RECORD_FIELDS


def account_of(entry: Entry) -> AccountRecord | None:
    """Return the entry's recorded account (with ``wait_limit`` if set), or ``None``."""
    if not is_verified(entry=entry):
        return None
    record: AccountRecord = {
        "provider": entry["provider"],
        "account_name": entry["account_name"],
        "account_id": entry["account_id"],
    }
    if "wait_limit" in entry:
        record["wait_limit"] = entry["wait_limit"]
    return record


def require_unused_token(entries: Mapping[str, Entry], name: str, token: str) -> None:
    """Refuse a non-empty token that another entry already holds.

    Raises:
        DuplicateTokenError: If an entry other than ``name`` holds ``token``.
    """
    if not token:
        return
    for other, entry in entries.items():
        if other != name and entry["token"] == token:
            raise DuplicateTokenError(name=name, other=other)


def require_free_account(
    entries: Mapping[str, Entry], name: str, account_id: str
) -> None:
    """Refuse an account that an entry other than ``name`` already holds.

    Raises:
        AccountAlreadyRegisteredError: If another entry has this account id.
    """
    for other, entry in sorted(entries.items()):
        record = account_of(entry=entry)
        if other != name and record is not None and record["account_id"] == account_id:
            raise AccountAlreadyRegisteredError(name=name, existing=other)


def build_entries(
    tokens: Mapping[str, str], records: Mapping[str, AccountRecord]
) -> dict[str, Entry]:
    """Merge the old token map and account records into combined entries.

    Every name in ``tokens`` becomes an entry (an empty token stays an entry that needs
    a sign-in); a name's account record supplies its account fields and ``wait_limit``.
    A record with no token entry was never listed and is not carried.
    """
    return {
        name: cast("Entry", {"token": token, **records.get(name, {})})
        for name, token in tokens.items()
    }


class AccountsFile(JsonStore[Entry]):
    """The combined account file in the private ``aoc-data`` folder.

    The first read, when ``accounts.json`` does not exist but an old file does, creates
    it from the old files (feature 004, FR-026); the old files are never changed.
    """

    # Initialization
    def __init__(self, directory: Path, lock: LockSettings | None = None) -> None:
        """Describe the file; nothing is read or created yet.

        Args:
            directory: The private ``aoc-data`` folder.
            lock: How to wait for the shared lock; the default waits five seconds.
        """
        super().__init__(directory=directory, filename=FILENAME, lock=lock)
        self._held = threading.local()  # per thread: is the shared lock held by us?

    # Public methods
    @contextlib.contextmanager
    def locked(self) -> Generator[None]:
        """Hold the shared lock; a read inside the block then migrates without it.

        Yields:
            Nothing; the lock is released when the block exits.

        Raises:
            LockTimeoutError: If the lock could not be taken in time.
        """
        with super().locked():
            depth = getattr(self._held, "depth", 0)
            self._held.depth = depth + 1
            try:
                yield
            finally:
                self._held.depth = depth

    def read(self) -> dict[str, Entry]:
        """Read the entries, creating the file from the old files on the first read.

        Returns:
            The validated entries; empty when no file exists at all.

        Raises:
            DamagedTokenFileError: If the combined file or an old file is damaged.
        """
        if self.path.exists() or not self._old_files_exist():
            return JsonStore.read(self)
        if getattr(self._held, "depth", 0):
            return self._migrate()
        try:
            with self.locked():
                return self._migrate()
        except (LockTimeoutError, OSError):
            return self._use_old_files()

    # Private methods
    def _check_entry(self, name: str, value: object) -> Entry:
        """Return one entry if it is well formed, else raise the damaged-file error.

        Raises:
            DamagedTokenFileError: If the entry is not well formed.
        """
        if NAME_PATTERN.fullmatch(name) is None or not isinstance(value, dict):
            raise self._damaged()
        token = value.get("token")
        if not isinstance(token, str):
            raise self._damaged()
        present = RECORD_FIELDS & set(value)
        if present:
            fields = {
                key: value[key]
                for key in RECORD_FIELDS | {"wait_limit"}
                if key in value
            }
            if present != RECORD_FIELDS or check_record(record=fields) is None:
                raise self._damaged()
        if token:
            TOKEN_FILTER.register(token=token)
        return cast("Entry", dict(value))

    def _document(self, data: Mapping[str, Entry]) -> object:
        """Wrap the entries with the format number."""
        return {"format": FORMAT, "accounts": dict(data)}

    def _migrate(self) -> dict[str, Entry]:
        """Create ``accounts.json`` from the old files; the shared lock is held."""
        if self.path.exists():  # another program migrated while we waited
            return JsonStore.read(self)
        entries = self._old_entries()
        self._require_combinable(entries=entries)
        try:
            self.write(entries)
            written = JsonStore.read(self)
        except (OSError, DamagedTokenFileError):
            self.path.unlink(missing_ok=True)
            return self._warn_and_use(entries=entries)
        if written != entries:
            self.path.unlink(missing_ok=True)
            return self._warn_and_use(entries=entries)
        return written

    def _old_entries(self) -> dict[str, Entry]:
        """Read and validate both old files and merge them."""
        tokens = LegacyTokens(directory=self.directory).read()
        records = LegacyAccounts(directory=self.directory).read()
        return build_entries(tokens=tokens, records=records)

    def _old_files_exist(self) -> bool:
        """Return whether a file of feature 001 is present."""
        return any(
            (self.directory / name).exists()
            for name in (TOKENS_FILENAME, ACCOUNTS_FILENAME)
        )

    def _require_combinable(self, entries: Mapping[str, Entry]) -> None:
        """Refuse old files whose merge would not make a valid combined file.

        Raises:
            DamagedTokenFileError: If the old files cannot be merged into a valid file.
        """
        try:
            self._validate(raw=cast("dict[str, object]", self._document(data=entries)))
        except DamagedTokenFileError:
            raise DamagedTokenFileError(path=LEGACY_FILES) from None

    def _require_unique(self, entries: Mapping[str, Entry]) -> None:
        """Refuse a file in which two entries share an account id or a token.

        Raises:
            DamagedTokenFileError: If two entries share an account id or a token.
        """
        account_ids: set[str] = set()
        tokens: set[str] = set()
        for entry in entries.values():
            if entry["token"]:
                if entry["token"] in tokens:
                    raise self._damaged()
                tokens.add(entry["token"])
            if is_verified(entry=entry):
                if entry["account_id"] in account_ids:
                    raise self._damaged()
                account_ids.add(entry["account_id"])

    def _use_old_files(self) -> dict[str, Entry]:
        """Serve the old files as they are, because the new file cannot be made now."""
        return self._warn_and_use(entries=self._old_entries())

    def _validate(self, raw: dict[str, object]) -> dict[str, Entry]:
        """Check the document and return its entries with unknown keys kept.

        Raises:
            DamagedTokenFileError: If the document or an entry is not valid.
        """
        format_number = raw.get("format")
        entries = raw.get("accounts")
        if (
            set(raw) != TOP_LEVEL_KEYS
            or isinstance(format_number, bool)
            or format_number != FORMAT
            or not isinstance(entries, dict)
        ):
            raise self._damaged()
        checked = {
            name: self._check_entry(name=name, value=value)
            for name, value in entries.items()
        }
        self._require_unique(entries=checked)
        return checked

    @staticmethod
    def _warn_and_use(entries: dict[str, Entry]) -> dict[str, Entry]:
        """Log one warning (naming the file, never a value) and return ``entries``."""
        logger.warning(
            "could not create %s from the old files; using the old files as they "
            "are for now",
            FILENAME,
        )
        return entries
