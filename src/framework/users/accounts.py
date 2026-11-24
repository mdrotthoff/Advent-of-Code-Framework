"""The combined account file: every account's token, details and settings in one file.

``aoc-data/accounts.json`` holds, for each local name, the session token, the recorded
Advent of Code account (provider, account name, account id) and the account's own
settings such as ``wait_limit``. One atomic write changes an entry completely, so a
stop between two files can no longer leave a token and its account apart (feature 004,
FR-016). Nothing here prints or logs a token, and a damaged file is reported by name
but never repaired or overwritten (FR-006 of feature 001).
"""

from typing import TYPE_CHECKING, NotRequired, TypedDict, cast

from framework.users.redaction import TOKEN_FILTER
from framework.users.store_core import (
    NAME_PATTERN,
    RECORD_FIELDS,
    AccountRecord,
    JsonStore,
    LockSettings,
    check_record,
)

if TYPE_CHECKING:
    from collections.abc import Mapping
    from pathlib import Path

FILENAME = "accounts.json"
FORMAT = 1
TOP_LEVEL_KEYS = frozenset({"format", "accounts"})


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
    if not is_verified(entry):
        return None
    record: AccountRecord = {
        "provider": entry["provider"],
        "account_name": entry["account_name"],
        "account_id": entry["account_id"],
    }
    if "wait_limit" in entry:
        record["wait_limit"] = entry["wait_limit"]
    return record


class AccountsFile(JsonStore[Entry]):
    """The combined account file in the private ``aoc-data`` folder."""

    def __init__(self, *, directory: Path, lock: LockSettings | None = None) -> None:
        """Describe the file; nothing is read or created yet.

        Args:
            directory: The private ``aoc-data`` folder.
            lock: How to wait for the shared lock; the default waits five seconds.
        """
        super().__init__(directory=directory, filename=FILENAME, lock=lock)

    def _document(self, data: Mapping[str, Entry]) -> object:
        """Wrap the entries with the format number."""
        return {"format": FORMAT, "accounts": dict(data)}

    def _validate(self, raw: dict[str, object]) -> dict[str, Entry]:
        """Check the document and return its entries with unknown keys kept."""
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

    def _check_entry(self, *, name: str, value: object) -> Entry:
        """Return one entry if it is well formed, else raise the damaged-file error."""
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

    def _require_unique(self, *, entries: Mapping[str, Entry]) -> None:
        """Refuse a file in which two entries share an account id or a token."""
        account_ids: set[str] = set()
        tokens: set[str] = set()
        for entry in entries.values():
            if entry["token"]:
                if entry["token"] in tokens:
                    raise self._damaged()
                tokens.add(entry["token"])
            if is_verified(entry):
                if entry["account_id"] in account_ids:
                    raise self._damaged()
                account_ids.add(entry["account_id"])
