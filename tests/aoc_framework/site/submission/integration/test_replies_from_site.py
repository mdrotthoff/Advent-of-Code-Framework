"""Integration tests: replies as the fake site really sends them, and a real memory."""

from __future__ import annotations

# Standard libraries
import json
from typing import TYPE_CHECKING

# Third-party packages
import pytest
from aocd.utils import http

# Local application
from aoc_framework.site.submission import (
    TOO_SOON,
    SubmitKind,
    classify_reply,
    decide_from_memory,
    parse_wait,
)
from aoc_framework.users._aocd import get_soup

if TYPE_CHECKING:
    from collections.abc import Callable

    from aoc_framework.users.models import AocUser
    from tests.support.fake_site import (
        FakeAccount,
        FakeAdvent,
        ReplyBuilders,
        SiteReply,
    )

YEAR = 2016
DAY = 6
ANSWER_URL = f"https://adventofcode.com/{YEAR}/day/{DAY}/answer"


def reply_text(
    *, account: FakeAccount, fake_advent: FakeAdvent, site_reply: SiteReply
) -> str:
    """Post once to the fake site and return the article text, as the flow reads it."""
    fake_advent.script_answers(site_reply)
    response = http.post(
        ANSWER_URL, token=account.token, fields={"level": "1", "answer": "1"}
    )
    article = get_soup(response.data).article
    return article.text if article is not None else ""


@pytest.mark.integration
@pytest.mark.usefixtures("configured_data_dir")
@pytest.mark.parametrize(
    ("canned", "part", "known", "expected"),
    [
        ("right", "a", False, SubmitKind.CORRECT),
        ("high", "a", False, SubmitKind.WRONG_TOO_HIGH),
        ("low", "a", False, SubmitKind.WRONG_TOO_LOW),
        ("wrong", "a", False, SubmitKind.WRONG),
        ("level", "a", False, SubmitKind.ALREADY_SOLVED),
        ("level", "b", True, SubmitKind.ALREADY_SOLVED),
        ("level", "b", False, SubmitKind.NOT_OPEN),
        ("too_soon", "a", False, TOO_SOON),
        ("unrecognised", "a", False, SubmitKind.UNRECOGNISED),
    ],
)
def test_every_reply_body_of_the_fake_site_is_classified_from_the_response_text(  # noqa: PLR0913, PLR0917  # many fixtures
    fake_advent: FakeAdvent,
    replies: ReplyBuilders,
    account_a: FakeAccount,
    canned: str,
    part: str,
    known: bool,
    expected: object,
) -> None:
    """Show that every reply body of the fake site is classified from its text."""
    # Arrange
    fake_advent.register(account_a)
    site_reply = {
        "right": replies.right(),
        "high": replies.wrong(hint="high"),
        "low": replies.wrong(hint="low"),
        "wrong": replies.wrong(),
        "level": replies.level(),
        "too_soon": replies.too_soon(minutes=1, seconds=30),
        "unrecognised": replies.unrecognised(),
    }[canned]

    # Act
    text = reply_text(account=account_a, fake_advent=fake_advent, site_reply=site_reply)

    # Assert
    assert classify_reply(message=text, part=part, part_one_known=known) == expected  # type: ignore[arg-type]  # a wrong argument on purpose
    if canned == "too_soon":
        assert parse_wait(message=text) == 90


@pytest.mark.integration
def test_the_memory_rules_apply_to_a_real_post_json(
    make_user: Callable[..., AocUser],
    account_a: FakeAccount,
    fake_advent: FakeAdvent,
    replies: ReplyBuilders,
) -> None:
    """Show that the memory rules apply to a real post json."""
    # Arrange
    puzzle = make_user(account_a).puzzle(year=YEAR, day=DAY)
    fake_advent.script_answers(replies.wrong(hint="high"), replies.right())

    # Act
    puzzle.submit_answer(part="a", value="500")  # pyrefly: ignore[missing-attribute]  # make_user returns aocd's Puzzle; the framework's CachedPuzzle adds this method
    puzzle.submit_answer(part="a", value="100")  # pyrefly: ignore[missing-attribute]  # make_user returns aocd's Puzzle; the framework's CachedPuzzle adds this method

    # Assert
    records = json.loads(puzzle.submit_results_path.read_text(encoding="utf-8"))

    bigger = decide_from_memory(
        part="a", value="999", results=records, known_answer=None
    )
    same = decide_from_memory(part="a", value="100", results=records, known_answer=None)
    other = decide_from_memory(
        part="a", value="101", results=records, known_answer=None
    )
    assert bigger is not None
    assert bigger.kind is SubmitKind.KNOWN_WRONG
    assert same is not None
    assert (same.kind, same.previous) == (SubmitKind.KNOWN_RIGHT, SubmitKind.CORRECT)
    assert other is not None
    assert other.kind is SubmitKind.KNOWN_WRONG  # a right answer was found: 100 only
