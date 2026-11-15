"""Unit tests for ``CachedPuzzle.submit_answer`` with ``http.post`` mocked."""

import datetime as dt
import json
import logging
import stat
import webbrowser
from dataclasses import dataclass
from typing import TYPE_CHECKING

import pytest
import urllib3
from aocd.models import Puzzle

from framework.site.errors import (
    PuzzleNotUnlockedError,
    SubmissionRejectedError,
    SubmissionRequestError,
    SubmissionTooSoonError,
)
from framework.site.submission import SubmitKind
from framework.users._aocd import DeadTokenError, http

if TYPE_CHECKING:
    from pathlib import Path

YEAR = 2016
DAY = 6
ANSWER = "48151623-secret"  # made-up answer that must never reach a log
OTHER = "162342-other"


@dataclass
class Reply:
    """What ``http.post`` returns: a status and a body."""

    status: int
    data: bytes


@pytest.fixture
def post(mocker):
    """Replace ``http.post`` by a mock; set ``post.return_value`` per test."""
    return mocker.patch.object(http, "post")


@pytest.fixture
def puzzle(build_puzzle, account_a):
    """Return a puzzle for the first made-up account (no network involved)."""
    return build_puzzle(account_a, year=YEAR, day=DAY)


def reply(*, site_reply) -> Reply:
    """Turn one of the fake site's canned replies into a post response."""
    return Reply(site_reply.status, site_reply.body.encode())


def memory(puzzle) -> list[dict[str, str]]:
    """Read the result memory of a puzzle (empty when none was written)."""
    path = puzzle.submit_results_path
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else []


@pytest.mark.unit
@pytest.mark.parametrize(
    ("canned", "kind"),
    [
        ("right", SubmitKind.CORRECT),
        ("high", SubmitKind.WRONG_TOO_HIGH),
        ("low", SubmitKind.WRONG_TOO_LOW),
        ("wrong", SubmitKind.WRONG),
        ("level", SubmitKind.ALREADY_SOLVED),
    ],
)
def test_a_judged_reply_gives_its_kind_and_is_recorded_once(
    puzzle, post, replies, canned: str, kind: SubmitKind
) -> None:
    site = {
        "right": replies.right(),
        "high": replies.wrong(hint="high"),
        "low": replies.wrong(hint="low"),
        "wrong": replies.wrong(),
        "level": replies.level(),
    }[canned]
    post.return_value = reply(site_reply=site)

    result = puzzle.submit_answer(part="a", value=ANSWER)

    assert (result.kind, result.part) == (kind, "a")
    assert result.message
    assert [(r["part"], r["value"]) for r in memory(puzzle)] == [("a", ANSWER)]
    assert post.call_count == 1


@pytest.mark.unit
def test_the_post_goes_to_the_submit_address_with_the_level_and_the_answer(
    puzzle, post, replies
) -> None:
    post.return_value = reply(site_reply=replies.wrong())

    puzzle.submit_answer(part="b", value=OTHER)

    args, kwargs = post.call_args
    assert args == (puzzle.submit_url,)
    assert kwargs == {
        "token": puzzle.user.token,
        "fields": {"level": "2", "answer": OTHER},
    }


@pytest.mark.unit
@pytest.mark.parametrize("given_part", ["A", "a", 1, "1"])
def test_the_part_and_the_value_are_normalised(
    puzzle, post, replies, given_part: object
) -> None:
    post.return_value = reply(site_reply=replies.wrong())

    puzzle.submit_answer(part=given_part, value=12)

    assert post.call_args.kwargs["fields"] == {"level": "1", "answer": "12"}


@pytest.mark.unit
def test_a_correct_answer_is_saved_privately_and_never_through_aocds_saver(
    puzzle, post, replies, mocker
) -> None:
    post.return_value = reply(site_reply=replies.right())
    saver = mocker.patch.object(Puzzle, "_save_correct_answer")
    old_submit = mocker.patch.object(Puzzle, "_submit")
    browser = mocker.patch.object(webbrowser, "open")

    puzzle.submit_answer(part="a", value=ANSWER)

    assert puzzle.answer_a_path.read_text(encoding="utf-8") == ANSWER
    assert stat.S_IMODE(puzzle.answer_a_path.stat().st_mode) == 0o600
    assert stat.S_IMODE(puzzle.submit_results_path.stat().st_mode) == 0o600
    saver.assert_not_called()
    old_submit.assert_not_called()
    browser.assert_not_called()


@pytest.mark.unit
def test_a_wrong_answer_writes_no_answer_file(puzzle, post, replies) -> None:
    post.return_value = reply(site_reply=replies.wrong(hint="low"))

    puzzle.submit_answer(part="a", value=ANSWER)

    assert not puzzle.answer_a_path.exists()


@pytest.mark.unit
def test_an_unrecognised_reply_is_returned_but_not_recorded(
    puzzle, post, replies
) -> None:
    post.return_value = reply(site_reply=replies.unrecognised())

    result = puzzle.submit_answer(part="a", value=ANSWER)

    assert result.kind is SubmitKind.UNRECOGNISED
    assert memory(puzzle) == []


@pytest.mark.unit
def test_part_two_before_part_one_is_known_is_not_open_and_not_recorded(
    puzzle, post, replies
) -> None:
    post.return_value = reply(site_reply=replies.level())

    result = puzzle.submit_answer(part="b", value=ANSWER)

    assert result.kind is SubmitKind.NOT_OPEN
    assert memory(puzzle) == []


@pytest.mark.unit
def test_part_two_with_part_one_known_and_the_level_reply_is_already_solved(
    puzzle, post, replies
) -> None:
    puzzle.answer_a_path.write_text("11", encoding="utf-8")
    post.return_value = reply(site_reply=replies.level())

    result = puzzle.submit_answer(part="b", value=ANSWER)

    assert result.kind is SubmitKind.ALREADY_SOLVED
    assert [r["part"] for r in memory(puzzle)] == ["b"]


@pytest.mark.unit
def test_a_part_two_answer_equal_to_part_one_is_refused_before_any_request(
    puzzle, post
) -> None:
    puzzle.answer_a_path.write_text(ANSWER, encoding="utf-8")

    with pytest.raises(SubmissionRejectedError):
        puzzle.submit_answer(part="b", value=ANSWER)

    post.assert_not_called()


@pytest.mark.unit
@pytest.mark.parametrize("value", ["", None, "None", b""])
def test_a_non_answer_is_refused_before_any_request(puzzle, post, value) -> None:
    with pytest.raises(SubmissionRejectedError):
        puzzle.submit_answer(part="a", value=value)

    post.assert_not_called()


@pytest.mark.unit
def test_the_memory_decides_without_a_request(puzzle, post, replies) -> None:
    post.return_value = reply(site_reply=replies.wrong(hint="high"))
    puzzle.submit_answer(part="a", value="100")
    post.reset_mock()

    again = puzzle.submit_answer(part="a", value="100")
    higher = puzzle.submit_answer(part="a", value="500")

    assert (again.kind, again.previous) == (
        SubmitKind.KNOWN_WRONG,
        SubmitKind.WRONG_TOO_HIGH,
    )
    assert higher.kind is SubmitKind.KNOWN_WRONG
    post.assert_not_called()
    assert len(memory(puzzle)) == 1


@pytest.mark.unit
def test_a_recorded_answer_file_decides_without_a_request(puzzle, post) -> None:
    puzzle.answer_a_path.write_text("77", encoding="utf-8")

    same = puzzle.submit_answer(part="a", value="77")
    other = puzzle.submit_answer(part="a", value="78")

    assert (same.kind, other.kind) == (SubmitKind.KNOWN_RIGHT, SubmitKind.KNOWN_WRONG)
    post.assert_not_called()


@pytest.mark.unit
def test_an_http_error_status_raises_and_records_nothing(
    puzzle, post, files_under, configured_data_dir: Path
) -> None:
    post.return_value = Reply(503, b"oops")
    before = files_under(configured_data_dir)

    with pytest.raises(SubmissionRequestError) as caught:
        puzzle.submit_answer(part="a", value=ANSWER)

    assert caught.value.status == 503
    assert files_under(configured_data_dir) == before
    assert ANSWER not in str(caught.value)


@pytest.mark.unit
def test_a_failed_connection_raises_and_records_nothing(
    puzzle, post, files_under, configured_data_dir: Path
) -> None:
    post.side_effect = urllib3.exceptions.ProtocolError("connection reset")
    before = files_under(configured_data_dir)

    with pytest.raises(SubmissionRequestError) as caught:
        puzzle.submit_answer(part="a", value=ANSWER)

    assert caught.value.status is None
    assert caught.value.reason == "ProtocolError"
    assert files_under(configured_data_dir) == before


@pytest.mark.unit
def test_a_dead_token_raises_the_aocd_error_unchanged_and_records_nothing(
    puzzle, post, files_under, configured_data_dir: Path
) -> None:
    post.return_value = Reply(200, b"<html><body>[Log In]</body></html>")
    before = files_under(configured_data_dir)

    with pytest.raises(DeadTokenError) as caught:
        puzzle.submit_answer(part="a", value=ANSWER)

    assert puzzle.user.token not in str(caught.value)
    assert str(caught.value).endswith("is dead")
    assert files_under(configured_data_dir) == before


@pytest.mark.unit
def test_a_too_soon_reply_with_a_wait_raises_at_once_and_is_not_recorded(
    puzzle, post, replies
) -> None:
    post.return_value = reply(site_reply=replies.too_soon(minutes=1, seconds=30))

    with pytest.raises(SubmissionTooSoonError) as caught:
        puzzle.submit_answer(part="a", value=ANSWER)

    assert caught.value.remaining == 90
    assert memory(puzzle) == []


@pytest.mark.unit
def test_nothing_is_printed_and_no_token_or_answer_is_logged(
    puzzle, post, replies, capsys, caplog: pytest.LogCaptureFixture
) -> None:
    said: list[str] = []
    with caplog.at_level(logging.DEBUG):
        for site, part in (
            (replies.wrong(hint="high"), "a"),
            (replies.right(), "a"),
            (replies.level(), "b"),
            (replies.unrecognised(), "b"),
        ):
            post.return_value = reply(site_reply=site)
            result = puzzle.submit_answer(part=part, value=ANSWER + part)
            said.append(repr(result))
        puzzle.submit_answer(part="a", value=ANSWER + "a")  # from the memory
    printed = capsys.readouterr()
    said += [record.getMessage() for record in caplog.records]
    said += [printed.out, printed.err]

    assert printed.out == printed.err == ""
    assert said
    assert all(ANSWER not in text for text in said)
    assert all(puzzle.user.token not in text for text in said)


@pytest.mark.unit
def test_an_error_message_never_holds_the_answer_or_the_token(puzzle, post) -> None:
    post.return_value = Reply(500, b"x")
    caught: list[str] = []

    for value in (ANSWER, OTHER):
        with pytest.raises(SubmissionRequestError) as error:
            puzzle.submit_answer(part="a", value=value)
        caught.append(str(error.value))

    assert all(
        ANSWER not in text and OTHER not in text and puzzle.user.token not in text
        for text in caught
    )


@pytest.mark.unit
def test_the_unlock_guard_runs_before_any_request(
    build_puzzle, account_a, post, time_machine
) -> None:
    opening = dt.datetime(2025, 12, 3, 5, 0, tzinfo=dt.UTC)
    time_machine.move_to(opening - dt.timedelta(hours=1), tick=False)
    locked = build_puzzle(account_a, year=2025, day=3)

    with pytest.raises(PuzzleNotUnlockedError):
        locked.submit_answer(part="a", value=ANSWER)

    post.assert_not_called()


@pytest.mark.unit
def test_a_too_soon_reply_without_a_wait_is_unrecognised_and_not_recorded(
    puzzle, post
) -> None:
    body = "<html><body><article><p>You gave an answer too recently.</p></article>"
    post.return_value = Reply(200, body.encode())

    result = puzzle.submit_answer(part="a", value=ANSWER)

    assert result.kind is SubmitKind.UNRECOGNISED
    assert memory(puzzle) == []
