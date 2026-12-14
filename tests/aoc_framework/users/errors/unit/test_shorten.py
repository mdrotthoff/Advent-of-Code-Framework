"""Unit tests for ``shorten``: a long value is never shown in full."""

# Standard libraries
# None

# Third-party packages
import pytest

# Local application
from aoc_framework.users.errors import shorten


@pytest.mark.unit
def test_short_text_is_kept_whole() -> None:
    """Show that short text is kept whole."""
    # Act / Assert
    assert shorten(text="abc") == "abc"
    assert shorten(text="x" * 24) == "x" * 24


@pytest.mark.unit
def test_long_text_is_cut_at_24_characters_with_an_ellipsis() -> None:
    """Show that long text is cut at 24 characters with an ellipsis."""
    # Act
    cut = shorten(text="y" * 40)

    # Assert
    assert cut == "y" * 24 + "..."
    assert len(cut) == 27
