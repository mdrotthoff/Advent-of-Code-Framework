"""Self-tests of the fake site's scripted submission replies (feature 003)."""

# Standard libraries
import re
from collections.abc import Callable
from typing import Literal

# Third-party packages
import pytest

# Local application
from tests.support.fake_site import ReplyBuilders

RIGHT = "That's the right answer!"
WRONG = "That's not the right answer"
LEVEL = "You don't seem to be solving the right level"
ALREADY = "Did you already complete it"
TOO_SOON = "You gave an answer too recently"


@pytest.mark.unit
@pytest.mark.parametrize(
    "name", ["right", "wrong", "wrong_high", "wrong_low", "level", "unrecognised"]
)
def test_every_html_reply_is_a_valid_document_with_one_article(
    replies: ReplyBuilders, assert_valid_html: Callable[[str], None], name: str
) -> None:
    """Show that every html reply is a valid document with one article."""
    # Act
    reply = {
        "right": replies.right(),
        "wrong": replies.wrong(),
        "wrong_high": replies.wrong(hint="high"),
        "wrong_low": replies.wrong(hint="low"),
        "level": replies.level(),
        "unrecognised": replies.unrecognised(),
    }[name]

    # Assert
    assert reply.status == 200
    assert_valid_html(reply.body)
    assert reply.body.count("<article>") == 1


@pytest.mark.unit
def test_the_right_and_wrong_replies_use_the_site_wording(
    replies: ReplyBuilders,
) -> None:
    """Show that the right and wrong replies use the site wording."""
    # Act / Assert
    assert RIGHT in replies.right().body
    assert WRONG in replies.wrong().body
    assert "your answer is too high" not in replies.wrong().body
    assert "your answer is too low" not in replies.wrong().body


@pytest.mark.unit
@pytest.mark.parametrize(("hint", "phrase"), [("high", "too high"), ("low", "too low")])
def test_a_hinted_wrong_reply_carries_the_hint(
    replies: ReplyBuilders, hint: Literal["high", "low"], phrase: str
) -> None:
    """Show that a hinted wrong reply carries the hint."""
    # Act
    body = replies.wrong(hint=hint).body

    # Assert
    assert WRONG in body
    assert f"your answer is {phrase}" in body


@pytest.mark.unit
def test_the_level_reply_is_the_single_wording_for_already_solved_and_not_open(
    replies: ReplyBuilders,
) -> None:
    """Show that the level reply is one wording for already solved and not open."""
    # Act
    body = replies.level().body

    # Assert
    assert LEVEL in body
    assert ALREADY in body


@pytest.mark.unit
@pytest.mark.parametrize(
    ("minutes", "seconds", "wording"),
    [(1, 30, "You have 1m 30s left to wait."), (0, 45, "You have 45s left to wait.")],
)
def test_the_too_soon_reply_states_the_wait_in_the_sites_form(
    replies: ReplyBuilders, minutes: int, seconds: int, wording: str
) -> None:
    """Show that the too soon reply states the wait in the sites form."""
    # Act
    body = replies.too_soon(minutes=minutes, seconds=seconds).body

    # Assert
    assert TOO_SOON in body
    assert wording in body
    assert re.search(r"You have (?:(\d+)m )?(\d+)s left to wait", body)


@pytest.mark.unit
def test_the_unrecognised_reply_matches_no_known_wording(
    replies: ReplyBuilders,
) -> None:
    """Show that the unrecognised reply matches no known wording."""
    # Act
    body = replies.unrecognised().body

    # Assert
    for phrase in (RIGHT, WRONG, LEVEL, ALREADY, TOO_SOON):
        assert phrase not in body


@pytest.mark.unit
@pytest.mark.parametrize("status", [500, 503, 404])
def test_an_error_reply_has_that_status_and_no_article(
    replies: ReplyBuilders, status: int
) -> None:
    """Show that an error reply has that status and no article."""
    # Act
    reply = replies.error(status)

    # Assert
    assert reply.status == status
    assert "<article>" not in reply.body
