"""Integration tests: aocd itself reads the cleaned pages (FR-004, FR-021)."""

from __future__ import annotations

# Standard libraries
from typing import TYPE_CHECKING

# Third-party packages
import pytest
from aocd.examples import Example
from aocd.models import Puzzle, User
from aocd.utils import http

# Local application
from aoc_framework.cache.pages import clean_initial_page, sanitise_solved_page

if TYPE_CHECKING:
    from collections.abc import Callable

    from tests.support.fake_site import FakeAccount, FakeAdvent, PageBuilders

YEAR = 2016
DAY = 6


def fetch(puzzle: Puzzle, *, token: str) -> str:
    """Fetch the puzzle's page the way aocd does, through the fake site."""
    return http.get(puzzle.url, token=token).data.decode()


@pytest.mark.integration
@pytest.mark.usefixtures("configured_data_dir")
def test_aocd_reads_title_examples_and_eggs_from_a_cleaned_initial_page(
    fake_advent: FakeAdvent,
    pages: PageBuilders,
    account_a: FakeAccount,
    assert_valid_html: Callable[[str], None],
) -> None:
    """Show that aocd reads title examples and eggs from a cleaned initial page."""
    # Arrange
    fake_advent.register(account_a)
    puzzle = Puzzle(YEAR, DAY, user=User(token=account_a.token))
    raw = fetch(puzzle, token=account_a.token)
    cleaned = clean_initial_page(html=raw, year=YEAR, day=DAY)
    puzzle.prose0_path.parent.mkdir(parents=True, exist_ok=True)
    puzzle.prose0_path.write_text(cleaned, encoding="utf-8")
    example = pages.example(year=YEAR, day=DAY)

    # Act / Assert
    assert puzzle.title == f"Made-up Puzzle {DAY}"
    assert puzzle.examples == [Example(example.input_data, example.answer_a, None)]
    assert puzzle.easter_eggs == []
    assert_valid_html(cleaned)
    assert len(cleaned) < len(raw)
    assert account_a.display_name not in cleaned


@pytest.mark.integration
@pytest.mark.usefixtures("configured_data_dir")
def test_aocd_gets_the_example_not_the_answers_from_a_sanitised_solved_page(
    fake_advent: FakeAdvent, pages: PageBuilders, account_a: FakeAccount
) -> None:
    """Show that aocd gets the example not the answers from a sanitised solved page."""
    # Arrange
    fake_advent.register(account_a)
    fake_advent.set_state(account_a, year=YEAR, day=DAY, state="solved")
    puzzle = Puzzle(YEAR, DAY, user=User(token=account_a.token))
    raw = fetch(puzzle, token=account_a.token)
    sanitised = sanitise_solved_page(html=raw, year=YEAR, day=DAY)
    puzzle.prose2_path.parent.mkdir(parents=True, exist_ok=True)
    puzzle.prose2_path.write_text(sanitised, encoding="utf-8")
    example = pages.example(year=YEAR, day=DAY)

    # Act / Assert
    assert puzzle.examples == [
        Example(example.input_data, example.answer_a, example.answer_b)
    ]
    for part in ("a", "b"):
        assert account_a.answer_for(year=YEAR, day=DAY, part=part) not in sanitised
