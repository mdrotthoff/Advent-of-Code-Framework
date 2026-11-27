"""Integration tests: each error of the contract comes from its real code path."""

import datetime as dt
from typing import TYPE_CHECKING

import pytest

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
    from pathlib import Path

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
def test_an_invalid_setting_comes_from_a_setter(account_a) -> None:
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
    path = configured_data_dir / "config.json"
    path.write_text("{broken", encoding="utf-8")

    with pytest.raises(SettingsFileDamagedError) as caught:
        set_request_gap(seconds=1)

    assert "config.json" in str(caught.value)
    assert "Repair it by hand" in str(caught.value)
    assert path.read_text(encoding="utf-8") == "{broken"


@pytest.mark.integration
def test_a_locked_puzzle_comes_from_the_guard_naming_the_time_left(
    open_puzzle, account_a, time_machine
) -> None:
    opening = dt.datetime(2025, 12, 3, 5, 0, tzinfo=dt.UTC)
    time_machine.move_to(opening - dt.timedelta(hours=2, minutes=5), tick=False)
    puzzle = open_puzzle(year=2025, day=3)

    with pytest.raises(PuzzleNotUnlockedError) as caught:
        puzzle.submit_answer(part="a", value=ANSWER)

    assert caught.value.remaining == dt.timedelta(hours=2, minutes=5)
    assert "2025 day 03" in str(caught.value)
    assert "2 h 05 min 00 s" in str(caught.value)
    messages_hold_no_secret(error=caught.value, token=account_a.token)


@pytest.mark.integration
def test_too_soon_comes_from_the_flow_with_the_wait_and_the_limit(
    open_puzzle, account_a, fake_advent, replies
) -> None:
    puzzle = open_puzzle()
    fake_advent.script_answers(replies.too_soon(minutes=5))
    sleeps: list[float] = []

    with pytest.raises(SubmissionTooSoonError) as caught:
        puzzle.submit_answer(part="a", value=ANSWER, sleep=sleeps.append)

    assert (caught.value.remaining, caught.value.limit) == (300, 120)
    assert "300 seconds" in str(caught.value)
    assert "set_wait_limit" in str(caught.value)
    assert sleeps == []
    messages_hold_no_secret(error=caught.value, token=account_a.token)


@pytest.mark.integration
def test_a_rejected_value_comes_from_the_flow_before_any_request(
    open_puzzle, account_a, fake_advent
) -> None:
    puzzle = open_puzzle()
    before = len(fake_advent.requests)

    with pytest.raises(SubmissionRejectedError) as caught:
        puzzle.submit_answer(part="a", value="")

    assert "nothing was sent to the site" in str(caught.value)
    assert len(fake_advent.requests) == before
    messages_hold_no_secret(error=caught.value, token=account_a.token)


@pytest.mark.integration
def test_a_failed_request_comes_from_the_flow_and_records_nothing(
    open_puzzle, account_a, fake_advent, replies
) -> None:
    puzzle = open_puzzle()
    fake_advent.script_answers(replies.error(503))

    with pytest.raises(SubmissionRequestError) as caught:
        puzzle.submit_answer(part="a", value=ANSWER)

    assert caught.value.status == 503
    assert "HTTP status 503" in str(caught.value)
    assert "nothing was recorded" in str(caught.value)
    assert not puzzle.submit_results_path.exists()
    messages_hold_no_secret(error=caught.value, token=account_a.token)


@pytest.mark.integration
def test_a_project_file_without_a_version_gives_the_identity_error(
    tmp_path: Path,
) -> None:
    (tmp_path / "pyproject.toml").write_text(
        '[project]\nname = "demo"\n', encoding="utf-8"
    )

    with pytest.raises(ProjectIdentityError) as caught:
        user_agent(contact_email="me@example.org", root=tmp_path)

    assert "version" in str(caught.value)
    assert "pyproject.toml" in str(caught.value)
