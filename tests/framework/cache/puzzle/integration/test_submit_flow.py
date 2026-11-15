"""Integration tests: ``submit_answer`` against the fake site (FR-007 to FR-017)."""

import itertools
import json
import logging
import threading
from typing import TYPE_CHECKING

import pytest

from framework.cache import puzzle as puzzle_module
from framework.site.errors import SubmissionRequestError, SubmissionTooSoonError
from framework.site.submission import SubmitKind
from framework.users._aocd import DeadTokenError
from framework.users.store import LockSettings

if TYPE_CHECKING:
    from pathlib import Path

YEAR = 2016
DAY = 6
ANSWER = "48151623-secret"  # made-up answer that must never reach a log
GAP = 2.0


@pytest.fixture
def open_puzzle(make_user, account_a):
    """Return a function that builds a puzzle of the first account on the fake site."""

    def build(*, year: int = YEAR, day: int = DAY):
        return make_user(account_a).puzzle(year=year, day=day)

    return build


def request_count(fake_advent) -> int:
    """Count the requests the fake site has received."""
    return len(fake_advent.requests)


def posted_values(fake_advent) -> list[str]:
    """List the answers posted to the fake site, in order."""
    return [p.value for p in fake_advent.posted]


@pytest.mark.integration
@pytest.mark.parametrize(
    ("canned", "expected"),
    [
        ("right", SubmitKind.CORRECT),
        ("high", SubmitKind.WRONG_TOO_HIGH),
        ("low", SubmitKind.WRONG_TOO_LOW),
        ("wrong", SubmitKind.WRONG),
        ("level", SubmitKind.ALREADY_SOLVED),
        ("unrecognised", SubmitKind.UNRECOGNISED),
        ("too_soon", SubmissionTooSoonError),
        ("error", SubmissionRequestError),
        ("dead_token", DeadTokenError),
    ],
)
def test_every_reply_type_maps_to_exactly_one_result_or_error(
    open_puzzle, fake_advent, replies, canned: str, expected: object
) -> None:
    canned_replies = {
        "right": replies.right(),
        "high": replies.wrong(hint="high"),
        "low": replies.wrong(hint="low"),
        "wrong": replies.wrong(),
        "level": replies.level(),
        "unrecognised": replies.unrecognised(),
        "too_soon": replies.too_soon(minutes=1, seconds=30),
        "error": replies.error(503),
        "dead_token": type(replies.right())(200, "[Log In]"),
    }
    puzzle = open_puzzle()
    fake_advent.script_answers(canned_replies[canned])

    if isinstance(expected, SubmitKind):
        assert puzzle.submit_answer(part="a", value=ANSWER).kind is expected
    else:
        with pytest.raises(expected):  # type: ignore[call-overload]
            puzzle.submit_answer(part="a", value=ANSWER)


@pytest.mark.integration
def test_part_two_without_part_one_is_not_open(
    open_puzzle, fake_advent, replies
) -> None:
    puzzle = open_puzzle()
    fake_advent.script_answers(replies.level())

    assert puzzle.submit_answer(part="b", value=ANSWER).kind is SubmitKind.NOT_OPEN


@pytest.mark.integration
def test_resubmitting_a_judged_value_makes_no_request(
    open_puzzle, fake_advent, replies
) -> None:
    puzzle = open_puzzle()
    fake_advent.script_answers(replies.wrong(hint="low"), replies.right())
    puzzle.submit_answer(part="a", value="10")
    puzzle.submit_answer(part="a", value="20")
    before = request_count(fake_advent)

    outcomes = [
        puzzle.submit_answer(part="a", value=value)
        for value in ("10", "20", "9", "21", "abc")
    ]

    assert [o.kind for o in outcomes] == [
        SubmitKind.KNOWN_WRONG,
        SubmitKind.KNOWN_RIGHT,
        SubmitKind.KNOWN_WRONG,
        SubmitKind.KNOWN_WRONG,
        SubmitKind.KNOWN_WRONG,
    ]
    assert request_count(fake_advent) == before
    assert posted_values(fake_advent) == ["10", "20"]


@pytest.mark.integration
def test_a_new_puzzle_object_sees_the_memory_of_an_earlier_one(
    open_puzzle, fake_advent, replies
) -> None:
    fake_advent.script_answers(replies.right())
    open_puzzle().submit_answer(part="a", value=ANSWER)
    before = request_count(fake_advent)

    again = open_puzzle().submit_answer(part="a", value=ANSWER)

    assert again.kind is SubmitKind.KNOWN_RIGHT
    assert request_count(fake_advent) == before


@pytest.mark.integration
def test_the_whole_scenario_leaves_no_token_and_no_answer_in_any_output(
    open_puzzle,
    fake_advent,
    replies,
    capsys,
    caplog: pytest.LogCaptureFixture,
) -> None:
    puzzle = open_puzzle()
    said: list[str] = []
    fake_advent.script_answers(
        replies.wrong(hint="high"),
        replies.wrong(),
        replies.level(),
        replies.unrecognised(),
        replies.too_soon(seconds=30),
        replies.error(500),
        replies.right(),
    )

    with caplog.at_level(logging.DEBUG):
        for number in range(7):
            try:
                result = puzzle.submit_answer(part="a", value=f"{ANSWER}-{number}")
            except (SubmissionTooSoonError, SubmissionRequestError) as error:
                said.append(str(error))
            else:
                said.append(repr(result))
        said.append(repr(puzzle.submit_answer(part="a", value=f"{ANSWER}-6")))
    out = capsys.readouterr()
    said += [record.getMessage() for record in caplog.records] + [out.out, out.err]

    assert out.out == out.err == ""
    assert all(ANSWER not in text for text in said)
    assert all(puzzle.user.token not in text for text in said)


@pytest.mark.integration
def test_only_the_memory_and_the_answer_file_are_written(
    open_puzzle, fake_advent, replies, files_under, configured_data_dir: Path
) -> None:
    puzzle = open_puzzle()
    fake_advent.script_answers(replies.right())
    before = set(files_under(configured_data_dir))

    puzzle.submit_answer(part="a", value=ANSWER)

    new = set(files_under(configured_data_dir)) - before
    assert {path.name for path in new} == {
        f"{YEAR}_0{DAY}_post.json",
        f"{YEAR}_0{DAY}a_answer.txt",
    }
    assert not [p for p in configured_data_dir.rglob("*") if "stat" in p.name]


@pytest.mark.integration
@pytest.mark.parametrize(
    ("year", "day", "stars", "second"),
    [
        (2024, 25, 49, True),
        (2025, 12, 23, True),
        (2024, 25, 48, False),
        (2025, 12, 22, False),
    ],
)
@pytest.mark.usefixtures("real_policy")  # the real gate, with fake time
def test_the_last_day_submits_done_when_one_star_is_missing(  # noqa: PLR0913, PLR0917  # a parametrised case of four values plus fixtures
    open_puzzle,
    account_a,
    fake_advent,
    replies,
    fake_clock,
    year: int,
    day: int,
    stars: int,
    second: bool,
) -> None:
    fake_advent.clock = fake_clock.now
    puzzle = open_puzzle(year=year, day=day)
    fake_advent.set_stars(account_a, year=year, stars=stars)
    fake_advent.script_answers(replies.right(), replies.right())

    result = puzzle.submit_answer(part="a", value=ANSWER)

    assert result.kind is SubmitKind.CORRECT
    if second:
        assert result.second_star is not None
        assert result.second_star.kind is SubmitKind.CORRECT
        assert result.second_star.part == "b"
        assert posted_values(fake_advent) == [ANSWER, "done"]
        assert not puzzle.answer_b_path.exists()  # as aocd: no answer for the last part
    else:
        assert result.second_star is None
        assert result.stars_missing == 1
        assert posted_values(fake_advent) == [ANSWER]
    paths = [r.path for r in fake_advent.requests if "leaderboard" in r.path]
    assert len(paths) == 1
    times = [r.at for r in fake_advent.requests if r.path != "/settings"]
    assert len(times) >= 2
    assert all(b - a >= GAP for a, b in itertools.pairwise(times))


@pytest.mark.integration
def test_on_other_days_no_statistics_are_requested(
    open_puzzle, fake_advent, replies
) -> None:
    puzzle = open_puzzle(year=2024, day=24)
    fake_advent.script_answers(replies.right())

    result = puzzle.submit_answer(part="a", value=ANSWER)

    assert (result.second_star, result.stars_missing) == (None, None)
    assert not [r for r in fake_advent.requests if "leaderboard" in r.path]


@pytest.mark.integration
def test_two_threads_submitting_different_values_both_land_in_the_memory(
    open_puzzle, fake_advent, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(
        puzzle_module,
        "LOCK_SETTINGS",
        LockSettings(sleep=lambda _s: None, poll_interval=0),
    )
    for day in range(1, 21):
        first, second = open_puzzle(day=day), open_puzzle(day=day)
        barrier = threading.Barrier(2)

        def submit(puzzle, value: str, *, gate: threading.Barrier = barrier) -> None:
            gate.wait()
            puzzle.submit_answer(part="a", value=value)

        threads = [
            threading.Thread(target=submit, args=(first, "111")),
            threading.Thread(target=submit, args=(second, "222")),
        ]
        for thread in threads:
            thread.start()
        for thread in threads:
            thread.join()

        records = json.loads(first.submit_results_path.read_text(encoding="utf-8"))
        assert sorted(r["value"] for r in records) == ["111", "222"]
    assert len(fake_advent.posted) == 40
