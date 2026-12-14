"""Unit tests for checking a token is free before it is used (FR-009)."""

from __future__ import annotations

# Standard libraries
from typing import TYPE_CHECKING

# Third-party packages
import pytest

# Local application
from aoc_framework.users.errors import DuplicateTokenError
from aoc_framework.users.store import TokenStore

if TYPE_CHECKING:
    from pathlib import Path

TOKEN = "0123456789abcdef"


@pytest.mark.unit
def test_a_token_held_by_another_user_is_refused_without_changing_anything(
    tmp_path: Path,
) -> None:
    """Show that a token held by another user is refused without changing anything."""
    # Arrange
    store = TokenStore(directory=tmp_path / "aoc-data")
    store.add(name="alex", token=TOKEN)
    before = store.path.read_bytes()

    # Act / Assert
    with pytest.raises(DuplicateTokenError) as raised:
        store.check_available(name="sam", token=TOKEN)

    assert "alex" in str(raised.value)
    assert store.path.read_bytes() == before


@pytest.mark.unit
@pytest.mark.parametrize(
    "name_and_token", [("alex", TOKEN), ("sam", ""), ("sam", "x1")]
)
def test_own_empty_and_unused_tokens_are_available(
    tmp_path: Path, name_and_token: tuple[str, str]
) -> None:
    """Show that own empty and unused tokens are available."""
    # Arrange
    store = TokenStore(directory=tmp_path / "aoc-data")
    store.add(name="alex", token=TOKEN)
    name, token = name_and_token

    # Act / Assert
    store.check_available(name=name, token=token)


@pytest.mark.unit
def test_check_available_on_a_missing_file_is_fine(tmp_path: Path) -> None:
    """Show that check available on a missing file is fine."""
    # Arrange
    store = TokenStore(directory=tmp_path / "aoc-data")

    # Act
    store.check_available(name="alex", token=TOKEN)

    # Assert
    assert not store.path.exists()
