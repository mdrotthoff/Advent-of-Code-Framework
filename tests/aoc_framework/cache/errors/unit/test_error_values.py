"""Unit tests: how the cache errors show the values they were given."""

# Standard libraries
from pathlib import Path

# Third-party packages
import pytest

# Local application
from aoc_framework.cache.errors import CacheDirectoryError, InvalidPuzzleDateError
from aoc_framework.users.errors import MAX_SHOWN

LONG_VALUE = "9" * 40  # made-up value, longer than the shown limit


@pytest.mark.unit
def test_a_long_rejected_value_is_shown_shortened() -> None:
    """Show that a long rejected value is shown shortened and never in full."""
    # Arrange
    shown = repr(LONG_VALUE)[:MAX_SHOWN] + "..."

    # Act
    error = InvalidPuzzleDateError(field="year", value=LONG_VALUE)

    # Assert
    assert shown in str(error)
    assert LONG_VALUE not in str(error)


@pytest.mark.unit
def test_a_folder_given_as_a_path_is_kept_as_text_in_the_details() -> None:
    """Show that a folder given as a path is kept as text in the details."""
    # Arrange
    folder = Path("/data/9999/2025")

    # Act
    error = CacheDirectoryError(folder=folder, reason="disk full")

    # Assert
    assert error.details == {"folder": "/data/9999/2025", "reason": "disk full"}
    assert "/data/9999/2025" in str(error)
