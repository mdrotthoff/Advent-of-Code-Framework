"""Integration tests: the annotations of ``aoc_framework.cache`` resolve at run time.

``inspect.signature`` and ``typing.get_type_hints`` work on every exported function,
constructor and public method, so ``help()``, an editor or a documentation tool never
meets an undefined name (FR-006, SC-003).
"""

from __future__ import annotations

# Standard libraries
from typing import TYPE_CHECKING

# Third-party packages
import pytest

# Local application
# None

if TYPE_CHECKING:
    from types import ModuleType

PACKAGE = "cache"


@pytest.mark.integration
def test_every_public_annotation_resolves(surface: ModuleType) -> None:
    """Show that every public annotation resolves."""
    # Arrange
    entries = surface.public_entries(package=PACKAGE)

    # Act
    problems = [
        problem
        for entry in entries
        if (problem := surface.annotation_problem(entry=entry)) is not None
    ]

    # Assert
    assert len(entries) >= 1
    assert problems == []
