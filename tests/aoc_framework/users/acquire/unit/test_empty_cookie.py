"""Unit tests for a session cookie that is empty or not text."""

from __future__ import annotations

# Standard libraries
from typing import TYPE_CHECKING

# Third-party packages
import pytest

# Local application
from aoc_framework.users.acquire import collect_session
from aoc_framework.users.redaction import TOKEN_FILTER

if TYPE_CHECKING:
    from collections.abc import Mapping

TOKEN = "made-up-session-token-0123456789"


class ScriptedDriver:
    """A browser stand-in that answers each cookie request from a script."""

    def __init__(self, answers: list[Mapping[str, object] | None]) -> None:
        """Remember the answers, one per request."""
        self.answers = answers
        self.requests = 0

    def get(self, url: str) -> None:
        """Pretend to open the page."""

    def get_cookie(self, name: str) -> Mapping[str, object] | None:
        """Return the next scripted answer."""
        del name  # the script does not depend on the cookie name
        answer = self.answers[self.requests]
        self.requests += 1
        return answer

    def quit(self) -> None:
        """Pretend to close the window."""


@pytest.mark.unit
def test_an_empty_or_non_text_cookie_value_counts_as_not_set() -> None:
    """Show that an empty or non-text value is skipped and polling goes on."""
    # Arrange
    driver = ScriptedDriver(
        [None, {"value": ""}, {"value": 5}, {"name": "session"}, {"value": TOKEN}]
    )
    sleeps: list[float] = []

    # Act
    token = collect_session(
        name=None,
        driver_factory=lambda: driver,
        sleep=sleeps.append,
        login_timeout=30.0,
        poll_interval=1.0,
    )

    # Assert
    TOKEN_FILTER.unregister(token=TOKEN)
    assert token == TOKEN
    assert driver.requests == 5
    assert sleeps == [1.0] * 4
