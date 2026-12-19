"""Readers of feature 001's two files: ``tokens.json`` and ``users.json``.

Feature 004 keeps accounts in one combined file
(:mod:`aoc_framework.users.accounts`); these readers validate the two old files exactly
as feature 001 did, so the automatic migration can build the combined file from them
and ``TokenStore`` and ``AccountStore`` can keep their behaviour. Nothing here writes,
repairs or deletes a file.
"""

from __future__ import annotations

# Standard libraries
from typing import TYPE_CHECKING

# Third-party packages
# None
# Local application
from aoc_framework.users.redaction import TOKEN_FILTER
from aoc_framework.users.store_core import (
    ACCOUNTS_FILENAME,
    NAME_PATTERN,
    TOKENS_FILENAME,
    AccountRecord,
    JsonStore,
    LockSettings,
    check_record,
)

if TYPE_CHECKING:
    from pathlib import Path


class LegacyTokens(JsonStore[str]):
    """User names mapped to session tokens, in the old ``tokens.json``.

    An empty-string token means "registered without a token yet". Every token this
    reader reads is registered with the log redaction filter.
    """

    # Initialization
    def __init__(self, directory: Path, lock: LockSettings | None = None) -> None:
        """Describe the token file.

        Args:
            directory: The private ``aoc-data`` folder.
            lock: How to wait for the lock; the default waits five seconds.
        """
        super().__init__(directory=directory, filename=TOKENS_FILENAME, lock=lock)

    # Private methods
    def _validate(self, raw: dict[str, object]) -> dict[str, str]:
        """Require valid names mapped to string tokens, and mask those tokens.

        Raises:
            DamagedTokenFileError: If a name is not valid or a token is not a string.
        """
        tokens: dict[str, str] = {}
        for name, token in raw.items():
            if NAME_PATTERN.fullmatch(name) is None or not isinstance(token, str):
                raise self._damaged()
            tokens[name] = token
            if token:
                TOKEN_FILTER.register(token=token)
        return tokens


class LegacyAccounts(JsonStore[AccountRecord]):
    """User names mapped to recorded account details, in the old ``users.json``."""

    # Initialization
    def __init__(self, directory: Path, lock: LockSettings | None = None) -> None:
        """Describe the account file.

        Args:
            directory: The private ``aoc-data`` folder.
            lock: How to wait for the lock; the default waits five seconds.
        """
        super().__init__(directory=directory, filename=ACCOUNTS_FILENAME, lock=lock)

    # Private methods
    def _validate(self, raw: dict[str, object]) -> dict[str, AccountRecord]:
        """Require valid names mapped to well-formed account records.

        Raises:
            DamagedTokenFileError: If a name or a record is not valid.
        """
        records: dict[str, AccountRecord] = {}
        for name, value in raw.items():
            record = check_record(record=value)
            if NAME_PATTERN.fullmatch(name) is None or record is None:
                raise self._damaged()
            records[name] = record
        return records
