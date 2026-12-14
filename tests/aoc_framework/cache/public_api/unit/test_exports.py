"""Unit tests: the names exported by ``aoc_framework.cache``."""

# Standard libraries
# None

# Third-party packages
import pytest

# Local application
from aoc_framework import cache

EXPECTED = [
    "CacheDirectoryError",
    "CacheError",
    "CacheLayout",
    "CachedPuzzle",
    "InitialPageUnavailableError",
    "InvalidAccountIdError",
    "InvalidPuzzleDateError",
    "PageNotRecognisedError",
    "PuzzlePaths",
]


@pytest.mark.unit
def test_the_package_exports_exactly_the_documented_names() -> None:
    """Show that the package exports exactly the documented names."""
    # Act / Assert
    assert sorted(cache.__all__) == EXPECTED


@pytest.mark.unit
def test_every_exported_name_exists_in_the_package() -> None:
    """Show that every exported name exists in the package."""
    # Act / Assert
    assert all(hasattr(cache, name) for name in cache.__all__)
