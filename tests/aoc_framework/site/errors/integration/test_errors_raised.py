"""Integration tests: each error of the contract comes from its real code path."""

from __future__ import annotations

# Standard libraries
import datetime as dt
from typing import TYPE_CHECKING

# Third-party packages
import pytest

# Local application
from aoc_framework import _about
from aoc_framework.site.errors import (
    InvalidSettingError,
    PuzzleNotUnlockedError,
    SettingsFileDamagedError,
    SubmissionRejectedError,
    SubmissionRequestError,
    SubmissionTooSoonError,
)
from aoc_framework.site.identity import ProjectIdentityError, user_agent
from aoc_framework.site.settings import set_request_gap

if TYPE_CHECKING:
    from collections.abc import Callable
    from pathlib import Path

    from time_machine import TimeMachineFixture

    from aoc_framework.cache import CachedPuzzle
    from tests.support.fake_site import FakeAccount, FakeAdvent, ReplyBuilders

YEAR = 2016
DAY = 6
ANSWER = "48151623-secret"  # made-up answer that must never appear in a message


def messages_hold_no_secret(*, error: Exception, token: str) -> None:
    """Check that an error message shows neither the token nor the answer."""
    text = str(error)
    assert token not in text
    assert ANSWER not in text


@pytest.mark.integration
@pytest.mark.usefixtures("configured_data_dir")
def test_an_invalid_setting_comes_from_a_setter(account_a: FakeAccount) -> None:
    """Show that an invalid setting comes from a setter."""
    # Act / Assert
    with pytest.raises(InvalidSettingError) as caught:
        set_request_gap(seconds=-1)

    assert caught.value.setting == "request_gap"
    assert "request_gap" in str(caught.value)
    assert "not negative" in str(caught.value)
    messages_hold_no_secret(error=caught.value, token=account_a.token)


@pytest.mark.integration
def test_a_damaged_settings_file_comes_from_a_setter_and_is_left_alone(
    configured_data_dir: Path,
) -> None:
    """Show that a damaged settings file comes from a setter and is left alone."""
    # Arrange
    path = configured_data_dir / "config.json"
    path.write_text("{broken", encoding="utf-8")

    # Act / Assert
    with pytest.raises(SettingsFileDamagedError) as caught:
        set_request_gap(seconds=1)

    assert "config.json" in str(caught.value)
    assert "Run repair_settings" in str(caught.value)
    assert path.read_text(encoding="utf-8") == "{broken"


@pytest.mark.integration
def test_a_locked_puzzle_comes_from_the_guard_naming_the_time_left(
    open_puzzle: Callable[..., CachedPuzzle],
    account_a: FakeAccount,
    time_machine: TimeMachineFixture,
) -> None:
    """Show that a locked puzzle comes from the guard naming the time left."""
    # Arrange
    opening = dt.datetime(2025, 12, 3, 5, 0, tzinfo=dt.UTC)
    time_machine.move_to(opening - dt.timedelta(hours=2, minutes=5), tick=False)
    puzzle = open_puzzle(year=2025, day=3)

    # Act / Assert
    with pytest.raises(PuzzleNotUnlockedError) as caught:
        puzzle.submit_answer(part="a", value=ANSWER)

    assert caught.value.remaining == dt.timedelta(hours=2, minutes=5)
    assert "2025 day 03" in str(caught.value)
    assert "2 h 05 min 00 s" in str(caught.value)
    messages_hold_no_secret(error=caught.value, token=account_a.token)


@pytest.mark.integration
def test_too_soon_comes_from_the_flow_with_the_wait_and_the_limit(
    open_puzzle: Callable[..., CachedPuzzle],
    account_a: FakeAccount,
    fake_advent: FakeAdvent,
    replies: ReplyBuilders,
) -> None:
    """Show that too soon comes from the flow with the wait and the limit."""
    # Arrange
    puzzle = open_puzzle()
    fake_advent.script_answers(replies.too_soon(minutes=5))
    sleeps: list[float] = []

    # Act / Assert
    with pytest.raises(SubmissionTooSoonError) as caught:
        puzzle.submit_answer(part="a", value=ANSWER, sleep=sleeps.append)

    assert (caught.value.remaining, caught.value.limit) == (300, 120)
    assert "300 seconds" in str(caught.value)
    assert "set_wait_limit" in str(caught.value)
    assert sleeps == []
    messages_hold_no_secret(error=caught.value, token=account_a.token)


@pytest.mark.integration
def test_a_rejected_value_comes_from_the_flow_before_any_request(
    open_puzzle: Callable[..., CachedPuzzle],
    account_a: FakeAccount,
    fake_advent: FakeAdvent,
) -> None:
    """Show that a rejected value comes from the flow before any request."""
    # Arrange
    puzzle = open_puzzle()
    before = len(fake_advent.requests)

    # Act / Assert
    with pytest.raises(SubmissionRejectedError) as caught:
        puzzle.submit_answer(part="a", value="")

    assert "nothing was sent to the site" in str(caught.value)
    assert len(fake_advent.requests) == before
    messages_hold_no_secret(error=caught.value, token=account_a.token)


@pytest.mark.integration
def test_a_failed_request_comes_from_the_flow_and_records_nothing(
    open_puzzle: Callable[..., CachedPuzzle],
    account_a: FakeAccount,
    fake_advent: FakeAdvent,
    replies: ReplyBuilders,
) -> None:
    """Show that a failed request comes from the flow and records nothing."""
    # Arrange
    puzzle = open_puzzle()
    fake_advent.script_answers(replies.error(503))

    # Act / Assert
    with pytest.raises(SubmissionRequestError) as caught:
        puzzle.submit_answer(part="a", value=ANSWER)

    assert caught.value.status == 503
    assert "HTTP status 503" in str(caught.value)
    assert "nothing was recorded" in str(caught.value)
    assert not puzzle.submit_results_path.exists()
    messages_hold_no_secret(error=caught.value, token=account_a.token)


@pytest.mark.integration
def test_an_unusable_package_version_gives_the_identity_error(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Show that an unusable package version gives the identity error."""
    # Arrange
    monkeypatch.setattr(_about, "VERSION", "1 (x)")

    # Act / Assert
    with pytest.raises(ProjectIdentityError) as caught:
        user_agent(contact_email="me@example.org")

    assert "version" in str(caught.value)
    assert "aoc_framework._about" in str(caught.value)
