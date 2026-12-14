"""Unit tests for reducing a browser start failure to one short line (issue #3)."""

# Standard libraries
# None

# Third-party packages
import pytest
from hypothesis import given
from hypothesis import strategies as st

# Local application
from aoc_framework.users.browser import summarize_start_failure


@pytest.mark.unit
@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("Cannot open the profile folder", "Cannot open the profile folder"),
        ("\n\n  spaced    out  \n  second", "spaced out second"),
        ("tab\tseparated\r\nlines", "tab separated lines"),
        ("", "unknown error"),
        ("  \n \t \n", "unknown error"),
    ],
)
def test_the_text_becomes_one_line_of_single_spaced_words(
    text: str, expected: str
) -> None:
    """Show that the text becomes one line of single spaced words."""
    # Act / Assert
    assert summarize_start_failure(text=text) == expected


@pytest.mark.unit
def test_a_very_long_line_is_truncated_with_an_ellipsis() -> None:
    """Show that a very long line is truncated with an ellipsis."""
    # Act
    result = summarize_start_failure(text="x" * 500)

    # Assert
    assert len(result) == 200
    assert result.endswith("...")


@pytest.mark.unit
def test_the_limit_can_be_chosen() -> None:
    """Show that the limit can be chosen."""
    # Act / Assert
    assert summarize_start_failure(text="abcdefghij", limit=8) == "abcde..."
    assert summarize_start_failure(text="abcdefgh", limit=8) == "abcdefgh"


@pytest.mark.unit
@given(text=st.text())
def test_the_summary_is_always_one_short_line(text: str) -> None:
    """Show that the summary is always one short line."""
    # Act
    result = summarize_start_failure(text=text)

    # Assert
    assert result
    assert "\n" not in result
    assert "\r" not in result
    assert len(result) <= 200
