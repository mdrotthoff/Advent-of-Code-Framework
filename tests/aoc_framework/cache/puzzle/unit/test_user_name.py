"""Unit tests: the local name a ``CachedPuzzle`` was built with."""

from __future__ import annotations

# Standard libraries
from typing import TYPE_CHECKING

# Third-party packages
import pytest

# Local application
# None

if TYPE_CHECKING:
    from collections.abc import Callable

    from aoc_framework.cache import CachedPuzzle
    from tests.support.fake_site import FakeAccount


@pytest.mark.unit
def test_a_puzzle_built_with_a_name_reports_it(
    build_puzzle: Callable[..., CachedPuzzle], account_a: FakeAccount
) -> None:
    """Show that a puzzle built with a name reports it."""
    # Act
    puzzle = build_puzzle(account_a, name="made-up-name")

    # Assert
    assert puzzle.user_name == "made-up-name"


@pytest.mark.unit
def test_a_puzzle_built_without_a_name_reports_none(
    build_puzzle: Callable[..., CachedPuzzle], account_a: FakeAccount
) -> None:
    """Show that a puzzle built without a name reports none."""
    # Act
    puzzle = build_puzzle(account_a)

    # Assert
    assert puzzle.user_name is None
