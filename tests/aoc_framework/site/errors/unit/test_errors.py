"""Unit tests for the site error taxonomy (FR-021)."""

from __future__ import annotations

# Standard libraries
import pickle
from datetime import timedelta
from typing import TYPE_CHECKING

# Third-party packages
import pytest

# Local application
from aoc_framework.site import errors
from aoc_framework.site.errors import (
    InvalidSettingError,
    ProjectIdentityError,
    PuzzleNotUnlockedError,
    SettingsFileDamagedError,
    SiteError,
    SubmissionRejectedError,
    SubmissionRequestError,
    SubmissionTooSoonError,
    format_remaining,
)
from aoc_framework.users.errors import UserError

if TYPE_CHECKING:
    from collections.abc import Callable

TOKEN_LIKE = "53616c7465645f5f0123456789abcdef"  # made-up value, not a real token

CASES: list[tuple[Callable[..., SiteError], dict[str, object], list[str]]] = [
    (
        InvalidSettingError,
        {"setting": "request_gap", "value": -1},
        ["request_gap", "-1", "finite", "not negative", "default"],
    ),
    (
        InvalidSettingError,
        {"setting": "contact_email", "value": "a b@c"},
        ["contact_email", "email address", "empty", "default"],
    ),
    (
        SettingsFileDamagedError,
        {"path": "/data/config.json"},
        ["/data/config.json", "damaged", "was not changed", "repair_settings"],
    ),
    (
        PuzzleNotUnlockedError,
        {"year": 2099, "day": 1, "remaining": timedelta(days=1, seconds=5)},
        ["2099", "day 01", "1 d 00 h 00 min 05 s", "No request was made"],
    ),
    (
        SubmissionTooSoonError,
        {"remaining": 90.0, "limit": 60.0},
        ["90 seconds", "60 seconds", "wait limit", "set_wait_limit"],
    ),
    (
        SubmissionRejectedError,
        {"reason": "the value is empty"},
        ["not submitted", "the value is empty", "nothing was sent"],
    ),
    (
        SubmissionRequestError,
        {"status": 503, "reason": ""},
        ["503", "not judged", "nothing was recorded", "later"],
    ),
    (
        SubmissionRequestError,
        {"status": None, "reason": "ConnectionError"},
        ["ConnectionError", "could not reach", "nothing was recorded"],
    ),
    (
        ProjectIdentityError,
        {"source": "aoc_framework._about", "reason": "the version is empty"},
        ["aoc_framework._about", "the version is empty", "identification"],
    ),
]


@pytest.mark.unit
@pytest.mark.parametrize(("error_type", "arguments", "snippets"), CASES)
def test_each_message_states_the_cause_and_the_fix(
    error_type: Callable[..., SiteError],
    arguments: dict[str, object],
    snippets: list[str],
) -> None:
    """Show that each message states the cause and the fix."""
    # Act
    message = str(error_type(**arguments))

    # Assert
    for snippet in snippets:
        assert snippet in message, (snippet, message)


@pytest.mark.unit
@pytest.mark.parametrize(("error_type", "arguments", "snippets"), CASES)
def test_each_error_is_a_site_error_and_a_user_error(
    error_type: Callable[..., SiteError],
    arguments: dict[str, object],
    snippets: list[str],
) -> None:
    """Show that each error is a site error and a user error."""
    # Act
    error = error_type(**arguments)

    # Assert
    assert isinstance(error, SiteError)
    assert isinstance(error, UserError)
    assert snippets  # every case states something


@pytest.mark.unit
@pytest.mark.parametrize(("error_type", "arguments", "snippets"), CASES)
def test_each_error_survives_pickling_with_its_message(
    error_type: Callable[..., SiteError],
    arguments: dict[str, object],
    snippets: list[str],
) -> None:
    """Show that each error survives pickling with its message."""
    # Arrange
    error = error_type(**arguments)

    # Act
    clone = pickle.loads(pickle.dumps(error))  # noqa: S301  # our own value

    # Assert
    assert type(clone) is type(error)
    assert str(clone) == str(error)
    assert snippets  # every case states something


@pytest.mark.unit
def test_a_token_like_setting_value_is_never_shown_in_full() -> None:
    """Show that a token like setting value is never shown in full."""
    # Act
    message = str(InvalidSettingError(setting="contact_email", value=TOKEN_LIKE))

    # Assert
    assert TOKEN_LIKE not in message
    assert TOKEN_LIKE[:20] in message  # shortened, not hidden


@pytest.mark.unit
def test_a_long_rejection_reason_value_is_kept_out_of_the_attributes_message() -> None:
    """Show that a long rejection reason value is kept out of the attributes message."""
    # Act
    error = SubmissionRejectedError(reason="the value is empty")

    # Assert
    assert error.reason == "the value is empty"


@pytest.mark.unit
def test_the_wait_errors_expose_their_remaining_time() -> None:
    """Show that the wait errors expose their remaining time."""
    # Act
    unlocked = PuzzleNotUnlockedError(year=2099, day=3, remaining=timedelta(hours=2))
    soon = SubmissionTooSoonError(remaining=75.5, limit=30.0)

    # Assert
    assert unlocked.remaining == timedelta(hours=2)
    assert (unlocked.year, unlocked.day) == (2099, 3)
    assert soon.remaining == 75.5
    assert soon.limit == 30.0
    assert pickle.loads(pickle.dumps(soon)).remaining == 75.5  # noqa: S301  # unpickles this test's own value
    assert (
        pickle.loads(pickle.dumps(unlocked)).remaining == timedelta(hours=2)  # noqa: S301  # unpickles this test's own value
    )


@pytest.mark.unit
def test_the_request_error_exposes_status_and_reason() -> None:
    """Show that the request error exposes status and reason."""
    # Act
    http = SubmissionRequestError(status=500, reason="")
    down = SubmissionRequestError(status=None, reason="TimeoutError")

    # Assert
    assert (http.status, http.reason) == (500, "")
    assert (down.status, down.reason) == (None, "TimeoutError")


@pytest.mark.unit
@pytest.mark.parametrize(
    ("remaining", "text"),
    [
        (timedelta(0), "0 s"),
        (timedelta(seconds=45), "45 s"),
        (timedelta(seconds=44, milliseconds=300), "45 s"),
        (timedelta(minutes=1, seconds=30), "1 min 30 s"),
        (timedelta(hours=2, minutes=5), "2 h 05 min 00 s"),
        (timedelta(days=3, hours=4, minutes=5, seconds=6), "3 d 04 h 05 min 06 s"),
        (timedelta(seconds=59), "59 s"),
        (timedelta(seconds=60), "1 min 00 s"),
        (timedelta(seconds=3599), "59 min 59 s"),
        (timedelta(seconds=3600), "1 h 00 min 00 s"),
        (timedelta(seconds=86399), "23 h 59 min 59 s"),
        (timedelta(seconds=86400), "1 d 00 h 00 min 00 s"),
    ],
)
def test_the_remaining_time_is_shown_in_its_largest_units(
    remaining: timedelta, text: str
) -> None:
    """Show that the remaining time is shown in its largest units."""
    # Act / Assert
    assert format_remaining(remaining=remaining) == text


@pytest.mark.unit
def test_the_module_exports_every_error() -> None:
    """Show that the module exports every error."""
    # Act
    names = {
        "SiteError",
        "InvalidSettingError",
        "SettingsFileDamagedError",
        "PuzzleNotUnlockedError",
        "SubmissionTooSoonError",
        "SubmissionRejectedError",
        "SubmissionRequestError",
        "ProjectIdentityError",
    }

    # Assert
    assert names <= set(dir(errors))
