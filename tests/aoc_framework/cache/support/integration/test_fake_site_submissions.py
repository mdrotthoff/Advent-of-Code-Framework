"""Integration tests of the fake site's submission replies, requests and statistics."""

from __future__ import annotations

# Standard libraries
from typing import TYPE_CHECKING

# Third-party packages
import pytest
from aocd.models import Puzzle, User
from aocd.utils import http

# Local application
# None

if TYPE_CHECKING:
    from urllib3 import BaseHTTPResponse

    from tests.support.fake_site import FakeAccount, FakeAdvent, ReplyBuilders

YEAR = 2016
DAY = 6


def post_answer(
    account: FakeAccount, *, part: str = "a", value: str = "42", day: int = DAY
) -> BaseHTTPResponse:
    """Post an answer through aocd's real client and return the response."""
    puzzle = Puzzle(YEAR, day, user=User(token=account.token))
    level = "1" if part == "a" else "2"
    return http.post(
        puzzle.submit_url, token=account.token, fields={"level": level, "answer": value}
    )


@pytest.mark.integration
@pytest.mark.usefixtures("configured_data_dir")
def test_scripted_replies_are_consumed_in_order_then_the_default_applies(
    fake_advent: FakeAdvent, replies: ReplyBuilders, account_a: FakeAccount
) -> None:
    """Show that scripted replies are consumed in order then the default applies."""
    # Arrange
    fake_advent.register(account_a)
    fake_advent.script_answers(replies.too_soon(seconds=10), replies.wrong(hint="low"))

    # Act
    bodies = [post_answer(account_a).data.decode() for _ in range(3)]

    # Assert
    assert "You gave an answer too recently" in bodies[0]
    assert "your answer is too low" in bodies[1]
    assert "That's not the right answer" in bodies[2]  # the queue is empty: default
    assert "too low" not in bodies[2]


@pytest.mark.integration
@pytest.mark.usefixtures("configured_data_dir")
def test_a_scripted_error_status_reaches_the_client(
    fake_advent: FakeAdvent, replies: ReplyBuilders, account_a: FakeAccount
) -> None:
    """Show that a scripted error status reaches the client."""
    # Arrange
    fake_advent.register(account_a)
    fake_advent.script_answers(replies.error(503))

    # Act / Assert
    assert post_answer(account_a).status == 503


@pytest.mark.integration
@pytest.mark.usefixtures("configured_data_dir")
def test_every_answer_post_is_recorded_with_who_part_and_value(
    fake_advent: FakeAdvent,
    replies: ReplyBuilders,
    account_a: FakeAccount,
    account_b: FakeAccount,
) -> None:
    """Show that every answer post is recorded with who part and value."""
    # Arrange
    fake_advent.register(account_a, account_b)
    fake_advent.script_answers(replies.right())

    post_answer(account_a, part="a", value="11")

    # Act
    post_answer(account_b, part="b", value="22", day=7)

    # Assert
    assert [(p.token, p.year, p.day, p.part, p.value) for p in fake_advent.posted] == [
        (account_a.token, YEAR, DAY, "a", "11"),
        (account_b.token, YEAR, 7, "b", "22"),
    ]


@pytest.mark.integration
@pytest.mark.usefixtures("configured_data_dir")
def test_each_request_records_its_user_agent_and_arrival_time(
    fake_advent: FakeAdvent, account_a: FakeAccount
) -> None:
    """Show that each request records its user agent and arrival time."""
    # Arrange
    fake_advent.register(account_a)
    ticks = iter([1.0, 4.5, 4.75])
    fake_advent.clock = lambda: next(ticks)
    puzzle = Puzzle(YEAR, DAY, user=User(token=account_a.token))

    # Act
    http.get(puzzle.url, token=account_a.token)
    http.get(puzzle.input_data_url, token=account_a.token)
    post_answer(account_a)

    # Assert
    sent = http.pool_manager.headers["User-Agent"]
    assert fake_advent.user_agents() == [sent, sent, sent]
    assert fake_advent.arrival_times() == [1.0, 4.5, 4.75]


def star_count(account: FakeAccount, *, year: int) -> int:
    """Count the stars aocd reads from the fake statistics page."""
    stats = User(token=account.token).get_stats(year)
    return sum(len(parts) for parts in stats.values())


@pytest.mark.integration
@pytest.mark.usefixtures("configured_data_dir")
@pytest.mark.parametrize(
    ("year", "stars"),
    [(2024, 0), (2024, 1), (2024, 5), (2024, 50), (2025, 1), (2025, 7), (2025, 24)],
)
def test_the_statistics_page_shows_exactly_the_chosen_number_of_stars(
    fake_advent: FakeAdvent, account_a: FakeAccount, year: int, stars: int
) -> None:
    """Show that the statistics page shows exactly the chosen number of stars."""
    # Arrange
    fake_advent.register(account_a)
    fake_advent.set_stars(account_a, year=year, stars=stars)

    # Act / Assert
    assert star_count(account_a, year=year) == stars


@pytest.mark.integration
@pytest.mark.usefixtures("configured_data_dir")
def test_without_a_chosen_star_count_the_statistics_page_is_unchanged(
    fake_advent: FakeAdvent, account_a: FakeAccount
) -> None:
    """Show that without a chosen star count the statistics page is unchanged."""
    # Arrange
    fake_advent.register(account_a)

    # Act / Assert
    assert star_count(account_a, year=2024) == 2  # the one-day page
