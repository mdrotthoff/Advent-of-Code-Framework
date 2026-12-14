"""Unit tests for the time the cookie database may make a reader wait."""

from __future__ import annotations

# Standard libraries
from typing import TYPE_CHECKING

# Third-party packages
import pytest

# Local application
from aoc_framework.users import plain_browser

if TYPE_CHECKING:
    import sqlite3
    from pathlib import Path


class EmptyConnection:
    """A database connection that finds no cookie."""

    def execute(self, _sql: str, _parameters: tuple[str, ...]) -> EmptyConnection:
        """Accept the query and answer with no rows."""
        return self

    def fetchone(self) -> None:
        """Return no row."""

    def close(self) -> None:
        """Close nothing."""


@pytest.mark.unit
def test_the_cookie_database_is_opened_with_the_half_second_timeout(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Show that the snapshot is opened with SQLITE_TIMEOUT_SECONDS (0.5)."""
    # Arrange
    (tmp_path / plain_browser.COOKIE_FILE).write_bytes(b"")
    seen: dict[str, float] = {}

    def connect(_database: Path, timeout: float) -> sqlite3.Connection:
        seen["timeout"] = timeout
        return EmptyConnection()  # type: ignore[return-value]  # a fake connection

    monkeypatch.setattr(plain_browser.sqlite3, "connect", connect)

    # Act
    value = plain_browser.read_session_cookie(profile=tmp_path)

    # Assert
    assert value is None
    assert seen == {"timeout": 0.5}
    assert plain_browser.SQLITE_TIMEOUT_SECONDS == 0.5
