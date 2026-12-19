"""Unit tests for waiting out a too-soon reply (FR-011, FR-012); no real waiting."""

from __future__ import annotations

# Standard libraries
import json
import logging
from dataclasses import dataclass
from typing import TYPE_CHECKING

# Third-party packages
import pytest

# Local application
from aoc_framework.cache import puzzle as puzzle_module
from aoc_framework.site.errors import SettingsFileDamagedError, SubmissionTooSoonError
from aoc_framework.site.submission import SubmitKind
from aoc_framework.users._aocd import http
from aoc_framework.users.errors import LockTimeoutError

if TYPE_CHECKING:
    from collections.abc import Callable
    from pathlib import Path
    from unittest.mock import MagicMock

    from pytest_mock import MockerFixture

    from aoc_framework.cache import CachedPuzzle
    from tests.support.clocks import FakeSleeper
    from tests.support.fake_site import FakeAccount, ReplyBuilders, SiteReply

YEAR = 2016
DAY = 6
ANSWER = "48151623-secret"  # made-up answer that must never reach a log


@dataclass
class Reply:
    """What ``http.post`` returns: a status and a body."""

    status: int
    data: bytes


@pytest.fixture
def post(mocker: MockerFixture) -> MagicMock:
    """Replace ``http.post`` by a mock; set ``post.side_effect`` per test."""
    return mocker.patch.object(http, "post")


def canned(site_reply: SiteReply) -> Reply:
    """Turn one of the fake site's canned replies into a post response."""
    return Reply(site_reply.status, site_reply.body.encode())


def memory(puzzle: CachedPuzzle) -> list[dict[str, str]]:
    """Read the result memory of a puzzle (empty when none was written)."""
    path = puzzle.submit_results_path
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else []


@pytest.mark.unit
def test_a_wait_within_the_limit_is_slept_once_with_a_margin_and_one_log_line(  # noqa: PLR0913, PLR0917  # many fixtures
    build_puzzle: Callable[..., CachedPuzzle],
    account_a: FakeAccount,
    post: MagicMock,
    replies: ReplyBuilders,
    fake_sleeper: FakeSleeper,
    caplog: pytest.LogCaptureFixture,
) -> None:
    """Show that a wait within the limit is slept once with a margin and a log line."""
    # Arrange
    puzzle = build_puzzle(account_a, year=YEAR, day=DAY)
    post.side_effect = [canned(replies.too_soon(seconds=30)), canned(replies.right())]

    # Act
    with caplog.at_level(logging.INFO):
        result = puzzle.submit_answer(part="a", value=ANSWER, sleep=fake_sleeper)

    # Assert
    assert result.kind is SubmitKind.CORRECT
    assert fake_sleeper.waits == [31.0]
    assert post.call_count == 2
    lines = [r.getMessage() for r in caplog.records if "waiting" in r.getMessage()]
    assert len(lines) == 1
    assert "2016/06" in lines[0]
    assert "part a" in lines[0]
    assert "31" in lines[0]
    assert all(ANSWER not in r.getMessage() for r in caplog.records)
    assert [(r["part"], r["value"]) for r in memory(puzzle)] == [("a", ANSWER)]


@pytest.mark.unit
def test_repeated_waits_stop_when_the_total_would_pass_the_limit(
    build_puzzle: Callable[..., CachedPuzzle],
    account_a: FakeAccount,
    post: MagicMock,
    replies: ReplyBuilders,
    fake_sleeper: FakeSleeper,
) -> None:
    """Show that repeated waits stop when the total would pass the limit."""
    # Arrange
    puzzle = build_puzzle(account_a, year=YEAR, day=DAY)
    post.side_effect = [canned(replies.too_soon(seconds=60))] * 3

    # Act / Assert
    with pytest.raises(SubmissionTooSoonError) as caught:
        puzzle.submit_answer(part="a", value=ANSWER, sleep=fake_sleeper)

    assert (caught.value.remaining, caught.value.limit) == (60, 120)
    assert fake_sleeper.waits == [61.0]  # the second wait (122 in all) did not fit
    assert post.call_count == 2
    assert memory(puzzle) == []


@pytest.mark.unit
def test_a_wait_beyond_the_limit_raises_at_once_without_sleeping(
    build_puzzle: Callable[..., CachedPuzzle],
    account_a: FakeAccount,
    post: MagicMock,
    replies: ReplyBuilders,
    fake_sleeper: FakeSleeper,
) -> None:
    """Show that a wait beyond the limit raises at once without sleeping."""
    # Arrange
    puzzle = build_puzzle(account_a, year=YEAR, day=DAY)
    post.return_value = canned(replies.too_soon(minutes=5))

    # Act / Assert
    with pytest.raises(SubmissionTooSoonError) as caught:
        puzzle.submit_answer(part="a", value=ANSWER, sleep=fake_sleeper)

    assert (caught.value.remaining, caught.value.limit) == (300, 120)
    assert fake_sleeper.waits == []
    assert post.call_count == 1
    assert ANSWER not in str(caught.value)


@pytest.mark.unit
def test_a_limit_of_zero_raises_on_the_first_too_soon_reply(  # noqa: PLR0913, PLR0917  # many fixtures
    build_puzzle: Callable[..., CachedPuzzle],
    account_a: FakeAccount,
    post: MagicMock,
    replies: ReplyBuilders,
    fake_sleeper: FakeSleeper,
    write_config: Callable[..., Path],
    configured_data_dir: Path,
) -> None:
    """Show that a limit of zero raises on the first too soon reply."""
    # Arrange
    write_config(configured_data_dir, default_wait_limit=0)
    puzzle = build_puzzle(account_a, year=YEAR, day=DAY)
    post.return_value = canned(replies.too_soon(seconds=1))

    # Act / Assert
    with pytest.raises(SubmissionTooSoonError) as caught:
        puzzle.submit_answer(part="a", value=ANSWER, sleep=fake_sleeper)

    assert caught.value.limit == 0
    assert fake_sleeper.waits == []


@pytest.mark.unit
@pytest.mark.parametrize(
    ("config_limit", "account_limit", "name", "expected"),
    [
        (None, None, "casey", 120.0),
        (500, None, "casey", 500.0),
        (500, 400, "casey", 400.0),
        (500, 400, None, 500.0),
        (None, 400, None, 120.0),
    ],
)
def test_the_limit_is_the_accounts_own_then_the_default_then_120(  # noqa: PLR0913, PLR0917  # many fixtures
    build_puzzle: Callable[..., CachedPuzzle],
    account_a: FakeAccount,
    post: MagicMock,
    replies: ReplyBuilders,
    fake_sleeper: FakeSleeper,
    write_config: Callable[..., Path],
    write_account: Callable[..., Path],
    configured_data_dir: Path,
    config_limit: float | None,
    account_limit: float | None,
    name: str | None,
    expected: float,
) -> None:
    """Show that the limit is the account's own, then the default, then 120."""
    # Arrange
    if config_limit is not None:
        write_config(configured_data_dir, default_wait_limit=config_limit)
    write_account(
        configured_data_dir, "casey", account_a.account_id, wait_limit=account_limit
    )
    puzzle = build_puzzle(account_a, year=YEAR, day=DAY, name=name)
    post.return_value = canned(replies.too_soon(minutes=100))

    # Act / Assert
    with pytest.raises(SubmissionTooSoonError) as caught:
        puzzle.submit_answer(part="a", value=ANSWER, sleep=fake_sleeper)

    assert caught.value.limit == expected


@pytest.mark.unit
def test_the_default_sleeper_is_time_sleep_and_the_argument_replaces_it(  # noqa: PLR0913, PLR0917  # many fixtures
    build_puzzle: Callable[..., CachedPuzzle],
    account_a: FakeAccount,
    post: MagicMock,
    replies: ReplyBuilders,
    fake_sleeper: FakeSleeper,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Show that the default sleeper is `time.sleep` and the argument replaces it."""
    # Arrange
    recorded: list[float] = []
    monkeypatch.setattr("time.sleep", recorded.append)
    puzzle = build_puzzle(account_a, year=YEAR, day=DAY)
    post.side_effect = [
        canned(replies.too_soon(seconds=30)),
        canned(replies.wrong(hint="high")),
        canned(replies.too_soon(seconds=20)),
        canned(replies.wrong(hint="low")),
    ]

    # Act
    puzzle.submit_answer(part="a", value="10")
    puzzle.submit_answer(part="a", value="5", sleep=fake_sleeper)

    # Assert
    assert recorded == [31.0]
    assert fake_sleeper.waits == [21.0]


@pytest.mark.unit
def test_a_call_without_a_too_soon_reply_reads_no_settings_file(
    build_puzzle: Callable[..., CachedPuzzle],
    account_a: FakeAccount,
    post: MagicMock,
    replies: ReplyBuilders,
    configured_data_dir: Path,
) -> None:
    """Show that a call without a too soon reply reads no settings file."""
    # Arrange
    puzzle = build_puzzle(account_a, year=YEAR, day=DAY, name="casey")
    post.return_value = canned(replies.right())

    # Act
    puzzle.submit_answer(part="a", value=ANSWER)

    # Assert
    assert not (configured_data_dir / "config.json").exists()


@pytest.mark.unit
def test_the_last_day_done_submission_waits_through_the_same_sleeper(  # noqa: PLR0913, PLR0917  # many fixtures
    build_puzzle: Callable[..., CachedPuzzle],
    account_a: FakeAccount,
    post: MagicMock,
    replies: ReplyBuilders,
    fake_sleeper: FakeSleeper,
    mocker: MockerFixture,
) -> None:
    """Show that the last day done submission waits through the same sleeper."""
    # Arrange
    puzzle = build_puzzle(account_a, year=2024, day=25)
    stats = {f"2024/{day:02d}": {"a": {}, "b": {}} for day in range(1, 25)}
    stats["2024/25"] = {"a": {}}
    mocker.patch.object(type(puzzle.user), "get_stats", return_value=stats)
    post.side_effect = [
        canned(replies.right()),
        canned(replies.too_soon(seconds=30)),
        canned(replies.right()),
    ]

    # Act
    result = puzzle.submit_answer(part="a", value=ANSWER, sleep=fake_sleeper)

    # Assert
    assert result.second_star is not None
    assert result.second_star.kind is SubmitKind.CORRECT
    assert fake_sleeper.waits == [31.0]


@pytest.mark.unit
def test_a_held_lock_ends_a_judged_submission_with_a_timeout(
    build_puzzle: Callable[..., CachedPuzzle],
    account_a: FakeAccount,
    post: MagicMock,
    replies: ReplyBuilders,
    mocker: MockerFixture,
) -> None:
    """Show that a lock timeout while recording a judged reply reaches the caller."""
    # Arrange
    puzzle = build_puzzle(account_a, year=YEAR, day=DAY)
    post.side_effect = [canned(replies.right())]
    mocker.patch.object(
        puzzle_module,
        "exclusive_lock",
        side_effect=LockTimeoutError(path="the-lock", seconds=1.0),
    )

    # Act / Assert
    with pytest.raises(LockTimeoutError):
        puzzle.submit_answer(part="a", value=ANSWER)

    assert memory(puzzle) == []
    assert not puzzle.answer_a_path.exists()


@pytest.mark.unit
def test_a_damaged_settings_file_stops_a_too_soon_wait_without_sleeping(  # noqa: PLR0913, PLR0917  # many fixtures
    build_puzzle: Callable[..., CachedPuzzle],
    account_a: FakeAccount,
    post: MagicMock,
    replies: ReplyBuilders,
    fake_sleeper: FakeSleeper,
    mocker: MockerFixture,
) -> None:
    """Show that a settings error while finding the wait limit reaches the caller."""
    # Arrange
    puzzle = build_puzzle(account_a, year=YEAR, day=DAY)
    post.side_effect = [canned(replies.too_soon(seconds=30))]
    mocker.patch.object(
        puzzle_module,
        "current_settings",
        side_effect=SettingsFileDamagedError(path="config.json"),
    )

    # Act / Assert
    with pytest.raises(SettingsFileDamagedError):
        puzzle.submit_answer(part="a", value=ANSWER, sleep=fake_sleeper)

    assert fake_sleeper.waits == []
    assert memory(puzzle) == []
