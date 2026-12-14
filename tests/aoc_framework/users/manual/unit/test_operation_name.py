"""Unit tests: ``enter_token`` names itself in its terminal error (FR-011)."""

from __future__ import annotations

# Standard libraries
from typing import TYPE_CHECKING

# Third-party packages
import pytest

# Local application
from aoc_framework.users.errors import NotInteractiveError
from aoc_framework.users.registration import Outcome

if TYPE_CHECKING:
    from collections.abc import Callable

    from tests.support.entry_kit import EntryKit

TOKEN = "n3wn3wn3wn3wn3wn"
OCTOCAT = "github.octocat.111"


@pytest.mark.unit
def test_no_terminal_names_the_operation_and_nothing_is_asked(
    entry: EntryKit, set_tty: Callable[[bool], None]
) -> None:
    """Show that no terminal names the operation and nothing is asked."""
    # Arrange
    set_tty(False)

    # Act / Assert
    with pytest.raises(NotInteractiveError) as caught:
        entry.enter(TOKEN)

    assert "enter_token" in str(caught.value)
    assert "here-document" in str(caught.value)
    assert caught.value.details == {"operation": "enter_token"}
    assert entry.prompt.prompts == []


@pytest.mark.unit
def test_no_display_is_not_an_error_because_no_browser_opens(
    entry: EntryKit, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Show that no display is not an error because no browser opens."""
    # Arrange
    monkeypatch.delenv("DISPLAY", raising=False)
    monkeypatch.delenv("WAYLAND_DISPLAY", raising=False)
    entry.knows(TOKEN, OCTOCAT)

    # Act
    result = entry.enter(TOKEN)

    # Assert
    assert result.outcome == Outcome.CREATED
