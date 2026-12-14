"""Unit tests: edges of the site error texts (negative time, no reply)."""

# Standard libraries
from datetime import timedelta

# Third-party packages
import pytest

# Local application
from aoc_framework.site.errors import SubmissionRequestError, format_remaining


@pytest.mark.unit
def test_a_negative_remaining_time_is_shown_as_zero() -> None:
    """Show that a negative remaining time is shown as zero seconds."""
    # Act / Assert
    assert format_remaining(remaining=timedelta(seconds=-5)) == "0 s"


@pytest.mark.unit
def test_a_failed_connection_without_a_reason_says_no_reply() -> None:
    """Show that a failed connection without a reason says no reply."""
    # Act
    error = SubmissionRequestError(status=None, reason="")

    # Assert
    assert "(no reply)" in str(error)
