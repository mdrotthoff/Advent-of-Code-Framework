"""Integration tests for the fake Advent of Code site, through aocd's real client."""

from __future__ import annotations

# Standard libraries
import time
from typing import TYPE_CHECKING

# Third-party packages
import pytest
from aocd.exceptions import DeadTokenError
from aocd.models import Puzzle, User
from aocd.utils import http

# Local application
# None

if TYPE_CHECKING:
    from tests.support.fake_site import FakeAccount, FakeAdvent, PageBuilders

YEAR = 2016  # a puzzle without special example locators in the parser
DAY = 6


def puzzle_for(account: FakeAccount, *, day: int = DAY) -> Puzzle:
    """Build an aocd puzzle for ``account`` (its files go to the configured folder)."""
    return Puzzle(YEAR, day, user=User(token=account.token))


@pytest.mark.integration
@pytest.mark.usefixtures("configured_data_dir")
def test_each_account_gets_its_own_input_by_session_cookie(
    fake_advent: FakeAdvent, account_a: FakeAccount, account_b: FakeAccount
) -> None:
    """Show that each account gets its own input by session cookie."""
    # Arrange
    fake_advent.register(account_a, account_b)

    # Act / Assert
    assert puzzle_for(account_a).input_data == account_a.input_for(year=YEAR, day=DAY)
    assert puzzle_for(account_b).input_data == account_b.input_for(year=YEAR, day=DAY)
    assert fake_advent.tokens_seen("GET", f"/{YEAR}/day/{DAY}/input") == [
        account_a.token,
        account_b.token,
    ]


@pytest.mark.integration
@pytest.mark.usefixtures("configured_data_dir")
def test_the_page_follows_the_state_set_for_the_account(
    fake_advent: FakeAdvent, account_a: FakeAccount, pages: PageBuilders
) -> None:
    """Show that the page follows the state set for the account."""
    # Arrange
    fake_advent.register(account_a)
    puzzle = puzzle_for(account_a)

    fake_advent.set_state(account_a, year=YEAR, day=DAY, state="part_one_solved")

    # Act
    page = http.get(puzzle.url, token=account_a.token).data.decode()

    # Assert
    assert page == pages.part_one_solved(account_a, year=YEAR, day=DAY)


@pytest.mark.integration
@pytest.mark.usefixtures("configured_data_dir")
def test_a_dead_token_is_refused_by_the_owner_lookup_and_the_statistics(
    fake_advent: FakeAdvent, account_a: FakeAccount
) -> None:
    """Show that a dead token is refused by the owner lookup and the statistics."""
    # Arrange
    fake_advent.register(account_a)

    # Act / Assert
    with pytest.raises(DeadTokenError):
        fake_advent.owner_of("0000dead0000dead")
    with pytest.raises(DeadTokenError):
        User(token="0000dead0000dead").get_stats(YEAR)


@pytest.mark.integration
@pytest.mark.usefixtures("configured_data_dir")
def test_the_owner_lookup_returns_the_owner_string(
    fake_advent: FakeAdvent, account_a: FakeAccount
) -> None:
    """Show that the owner lookup returns the owner string."""
    # Arrange
    fake_advent.register(account_a)

    # Act / Assert
    assert fake_advent.owner_of(account_a.token) == account_a.owner


@pytest.mark.integration
@pytest.mark.usefixtures("configured_data_dir")
def test_the_statistics_page_is_reachable_offline(
    fake_advent: FakeAdvent, account_a: FakeAccount
) -> None:
    """Show that the statistics page is reachable offline."""
    # Arrange
    fake_advent.register(account_a)

    # Act
    stats = User(token=account_a.token).get_stats(YEAR)

    # Assert
    assert set(stats) == {f"{YEAR}/01"}
    assert stats[f"{YEAR}/01"]["a"]["time"] is not None


@pytest.mark.integration
@pytest.mark.usefixtures("configured_data_dir")
def test_many_requests_are_not_slowed_by_the_upstream_rate_limiter(
    fake_advent: FakeAdvent, account_a: FakeAccount
) -> None:
    """Show that many requests are not slowed by the upstream rate limiter."""
    # Arrange
    fake_advent.register(account_a)
    started = time.monotonic()

    # Act
    for _ in range(60):
        http.get(f"https://adventofcode.com/{YEAR}/day/{DAY}", token=account_a.token)

    # Assert
    assert time.monotonic() - started < 3
    assert fake_advent.count("GET", f"/{YEAR}/day/{DAY}") == 60


@pytest.mark.integration
@pytest.mark.usefixtures("configured_data_dir")
def test_a_right_answer_advances_the_state_and_a_wrong_one_does_not(
    fake_advent: FakeAdvent, account_a: FakeAccount
) -> None:
    """Show that a right answer advances the state and a wrong one does not."""
    # Arrange
    fake_advent.register(account_a)
    puzzle = puzzle_for(account_a)

    # Act
    puzzle._submit(value="wrong", part="a", reopen=False, quiet=True)  # noqa: SLF001

    # Assert
    assert fake_advent.state(account_a, year=YEAR, day=DAY) == "initial"

    puzzle._submit(  # noqa: SLF001
        value=account_a.answer_for(year=YEAR, day=DAY, part="a"),
        part="a",
        reopen=False,
        quiet=True,
    )

    assert fake_advent.state(account_a, year=YEAR, day=DAY) == "part_one_solved"
    assert fake_advent.count("POST", f"/{YEAR}/day/{DAY}/answer") == 2


@pytest.mark.integration
@pytest.mark.usefixtures("configured_data_dir")
def test_a_browser_is_never_opened(
    fake_advent: FakeAdvent, account_a: FakeAccount
) -> None:
    """Show that a browser is never opened."""
    # Arrange
    fake_advent.register(account_a)
    puzzle = puzzle_for(account_a)

    # Act
    puzzle._submit(  # noqa: SLF001
        value=account_a.answer_for(year=YEAR, day=DAY, part="a"),
        part="a",
        reopen=True,
        quiet=True,
    )

    # Assert
    assert fake_advent.browser_urls == [puzzle.url + "#part2"]


@pytest.mark.integration
@pytest.mark.usefixtures("configured_data_dir")
def test_the_solved_page_is_saved_by_aocd_when_an_answer_is_looked_up(
    fake_advent: FakeAdvent, account_a: FakeAccount
) -> None:
    """Show that the solved page is saved by aocd when an answer is looked up."""
    # Arrange
    fake_advent.register(account_a)
    fake_advent.set_state(account_a, year=YEAR, day=DAY, state="part_one_solved")
    puzzle = puzzle_for(account_a)

    # Act / Assert
    assert puzzle.answer_a == account_a.answer_for(year=YEAR, day=DAY, part="a")
    assert puzzle.prose1_path.is_file()


@pytest.mark.integration
@pytest.mark.usefixtures("configured_data_dir")
def test_a_locked_puzzle_replies_404_on_every_route_but_is_still_recorded(
    fake_advent: FakeAdvent, account_a: FakeAccount
) -> None:
    """Show that a locked puzzle replies 404 on every route but is still recorded."""
    # Arrange
    fake_advent.register(account_a)
    fake_advent.lock(year=YEAR, day=DAY)
    base = f"https://adventofcode.com/{YEAR}/day/{DAY}"

    # Act
    statuses = [
        http.get(base, token=account_a.token).status,
        http.get(f"{base}/input", token=account_a.token).status,
        http.post(
            f"{base}/answer",
            token=account_a.token,
            fields={"level": "1", "answer": "1"},
        ).status,
        http.get(
            f"https://adventofcode.com/{YEAR}/day/{DAY + 1}", token=account_a.token
        ).status,
    ]

    # Assert
    assert statuses == [404, 404, 404, 200]
    assert len(fake_advent.requests) == 4
    assert fake_advent.posted == []
