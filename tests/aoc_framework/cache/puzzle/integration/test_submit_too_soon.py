"""Integration tests: a too-soon reply, the fake site and the settings (SC-006)."""

import json
import logging
from typing import TYPE_CHECKING

import pytest

from aoc_framework.site.errors import SubmissionTooSoonError
from aoc_framework.site.settings import set_wait_limit
from aoc_framework.site.submission import SubmitKind
from aoc_framework.users.store import TokenStore

if TYPE_CHECKING:
    from pathlib import Path

YEAR = 2016
DAY = 6
ANSWER = "48151623-secret"


@pytest.fixture
def puzzle_of(make_user, configured_data_dir: Path):
    """Return a builder of puzzles for a made-up account, registered by name."""

    def build(account):
        TokenStore(directory=configured_data_dir).add(name=account.name)
        return make_user(account).puzzle(year=YEAR, day=DAY)

    return build


@pytest.mark.integration
def test_a_wait_within_the_limit_ends_correct_after_one_sleep_and_one_message(
    puzzle_of, account_a, fake_advent, replies, caplog: pytest.LogCaptureFixture
) -> None:
    puzzle = puzzle_of(account_a)
    fake_advent.script_answers(replies.too_soon(minutes=1, seconds=30), replies.right())
    sleeps: list[float] = []

    with caplog.at_level(logging.INFO):
        result = puzzle.submit_answer(part="a", value=ANSWER, sleep=sleeps.append)

    assert result.kind is SubmitKind.CORRECT
    assert sleeps == [91.0]
    messages = [r.getMessage() for r in caplog.records if "waiting" in r.getMessage()]
    assert len(messages) == 1
    assert ANSWER not in messages[0]
    assert len(fake_advent.posted) == 2
    records = json.loads(puzzle.submit_results_path.read_text(encoding="utf-8"))
    assert [r["value"] for r in records] == [ANSWER]


@pytest.mark.integration
def test_a_wait_beyond_the_default_limit_ends_with_the_error_after_no_waiting(
    puzzle_of, account_a, fake_advent, replies
) -> None:
    puzzle = puzzle_of(account_a)
    fake_advent.script_answers(replies.too_soon(minutes=5), replies.right())
    sleeps: list[float] = []

    with pytest.raises(SubmissionTooSoonError) as caught:
        puzzle.submit_answer(part="a", value=ANSWER, sleep=sleeps.append)

    assert (caught.value.remaining, caught.value.limit) == (300, 120)
    assert sleeps == []
    assert len(fake_advent.posted) == 1
    assert not puzzle.submit_results_path.exists()


@pytest.mark.integration
def test_an_account_with_a_larger_limit_waits_it_out(
    puzzle_of, account_a, fake_advent, replies
) -> None:
    puzzle = puzzle_of(account_a)
    set_wait_limit(name=account_a.name, seconds=400)
    fake_advent.script_answers(replies.too_soon(minutes=5), replies.right())
    sleeps: list[float] = []

    result = puzzle.submit_answer(part="a", value=ANSWER, sleep=sleeps.append)

    assert result.kind is SubmitKind.CORRECT
    assert sleeps == [301.0]


@pytest.mark.integration
def test_changing_the_limit_applies_to_the_next_call(
    puzzle_of, account_a, fake_advent, replies
) -> None:
    puzzle = puzzle_of(account_a)
    fake_advent.script_answers(
        replies.too_soon(minutes=5), replies.too_soon(minutes=5), replies.right()
    )
    sleeps: list[float] = []
    with pytest.raises(SubmissionTooSoonError):
        puzzle.submit_answer(part="a", value=ANSWER, sleep=sleeps.append)

    set_wait_limit(name=account_a.name, seconds=400)
    result = puzzle.submit_answer(part="a", value=ANSWER, sleep=sleeps.append)

    assert result.kind is SubmitKind.CORRECT
    assert sleeps == [301.0]


@pytest.mark.integration
def test_two_accounts_with_different_limits_behave_independently(
    puzzle_of, account_a, account_b, fake_advent, replies
) -> None:
    first, second = puzzle_of(account_a), puzzle_of(account_b)
    set_wait_limit(name=account_a.name, seconds=400)
    set_wait_limit(name=account_b.name, seconds=10)
    fake_advent.script_answers(
        replies.too_soon(minutes=5),
        replies.right(),
        replies.too_soon(minutes=5),
        replies.right(),
    )
    sleeps: list[float] = []

    waited = first.submit_answer(part="a", value=ANSWER, sleep=sleeps.append)
    with pytest.raises(SubmissionTooSoonError) as caught:
        second.submit_answer(part="a", value=ANSWER, sleep=sleeps.append)

    assert waited.kind is SubmitKind.CORRECT
    assert sleeps == [301.0]
    assert caught.value.limit == 10
