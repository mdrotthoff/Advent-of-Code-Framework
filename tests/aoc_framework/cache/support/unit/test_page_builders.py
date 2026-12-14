"""Unit tests for the made-up Advent of Code pages used by the cache tests."""

from __future__ import annotations

# Standard libraries
from typing import TYPE_CHECKING

# Third-party packages
import pytest
from aocd.examples import Example, Page
from aocd.exceptions import ExampleParserError
from aocd_example_parser import reference

# Local application
# None

if TYPE_CHECKING:
    from collections.abc import Callable

    from tests.support.fake_site import FakeAccount, PageBuilders

YEAR = 2016  # a puzzle without special example locators in the parser
DAY = 6


@pytest.mark.unit
@pytest.mark.parametrize("state", ["initial", "part_one_solved", "solved"])
def test_every_builder_page_is_valid_html(
    pages: PageBuilders,
    account_a: FakeAccount,
    assert_valid_html: Callable[[str], None],
    state: str,
) -> None:
    """Show that every builder page is valid html."""
    # Act / Assert
    assert_valid_html(getattr(pages, state)(account_a, year=YEAR, day=DAY))


@pytest.mark.unit
def test_the_header_shows_the_account_that_fetched_the_page(
    pages: PageBuilders, account_a: FakeAccount, account_b: FakeAccount
) -> None:
    """Show that the header shows the account that fetched the page."""
    # Act
    page = pages.initial(account_a, year=YEAR, day=DAY)

    # Assert
    assert account_a.display_name in page
    assert account_b.display_name not in page


@pytest.mark.unit
def test_the_states_have_the_articles_and_phrases_aocd_looks_for(
    pages: PageBuilders, account_a: FakeAccount
) -> None:
    """Show that the states have the articles and phrases aocd looks for."""
    # Arrange
    initial = Page.from_raw(pages.initial(account_a, year=YEAR, day=DAY))
    one = pages.part_one_solved(account_a, year=YEAR, day=DAY)

    # Act
    both = pages.solved(account_a, year=YEAR, day=DAY)

    # Assert
    assert initial.article_b is None
    assert (initial.year, initial.day) == (YEAR, DAY)
    assert Page.from_raw(one).article_b is not None
    assert "The first half of this puzzle is complete!" in one
    assert "Both parts of this puzzle are complete!" in both
    assert both.count("Your puzzle answer was") == 2
    assert one.count("Your puzzle answer was") == 1


@pytest.mark.unit
def test_the_example_is_common_to_every_account(
    pages: PageBuilders, account_a: FakeAccount, account_b: FakeAccount
) -> None:
    """Show that the example is common to every account."""
    # Arrange
    first = reference(Page.from_raw(pages.initial(account_a, year=YEAR, day=DAY)), [])
    second = reference(Page.from_raw(pages.initial(account_b, year=YEAR, day=DAY)), [])
    expected = pages.example(year=YEAR, day=DAY)

    # Act / Assert
    assert first == second
    assert first == [Example(expected.input_data, expected.answer_a, None)]


@pytest.mark.unit
def test_a_raw_solved_page_leaks_the_real_answer_to_the_example_parser(
    pages: PageBuilders, account_a: FakeAccount
) -> None:
    """Show that a raw solved page leaks the real answer to the example parser."""
    # This is why solved pages must be sanitised before parsing: the parser takes the
    # last <code> of each article, which on a solved page holds the account's answer.

    # Arrange
    raw = pages.solved(account_a, year=YEAR, day=DAY)

    # Act
    [example] = reference(Page.from_raw(raw), [])

    # Assert
    assert example.answer_a == account_a.answer_for(year=YEAR, day=DAY, part="a")
    assert example.answer_b == account_a.answer_for(year=YEAR, day=DAY, part="b")
    assert example.answer_a != pages.example(year=YEAR, day=DAY).answer_a


@pytest.mark.unit
def test_the_real_input_and_answers_differ_per_account_and_puzzle(
    account_a: FakeAccount, account_b: FakeAccount
) -> None:
    """Show that the real input and answers differ per account and puzzle."""
    # Act / Assert
    assert account_a.input_for(year=YEAR, day=DAY) != account_b.input_for(
        year=YEAR, day=DAY
    )
    assert account_a.input_for(year=YEAR, day=DAY) != account_a.input_for(
        year=YEAR, day=DAY + 1
    )
    assert account_a.answer_for(year=YEAR, day=DAY, part="a") != account_a.answer_for(
        year=YEAR, day=DAY, part="b"
    )


@pytest.mark.unit
def test_a_page_without_a_title_cannot_be_read_by_aocd(
    pages: PageBuilders, account_a: FakeAccount
) -> None:
    """Show that a page without a title cannot be read by aocd."""
    # Act / Assert
    with pytest.raises(ExampleParserError):
        Page.from_raw(pages.without_title(account_a, year=YEAR, day=DAY))


@pytest.mark.unit
@pytest.mark.parametrize(("year", "day"), [(2024, 25), (2025, 12)])
def test_the_final_day_has_one_article_and_one_answer(
    pages: PageBuilders, account_a: FakeAccount, year: int, day: int
) -> None:
    """Show that the final day has one article and one answer."""
    # Act
    solved = pages.solved(account_a, year=year, day=day)

    # Assert
    assert Page.from_raw(solved).article_b is None
    assert solved.count("Your puzzle answer was") == 1
