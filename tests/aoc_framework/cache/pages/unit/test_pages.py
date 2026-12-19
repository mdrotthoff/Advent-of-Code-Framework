"""Unit tests for page cleaning: nothing account-specific survives (FR-004, FR-021)."""

from __future__ import annotations

# Standard libraries
import html
from typing import TYPE_CHECKING

# Third-party packages
import pytest
from aocd.examples import Example, Page
from aocd_example_parser import reference
from hypothesis import HealthCheck, given, settings
from hypothesis import strategies as st

# Local application
from aoc_framework.cache.errors import PageNotRecognisedError
from aoc_framework.cache.pages import clean_initial_page, sanitise_solved_page

if TYPE_CHECKING:
    from collections.abc import Callable

    from tests.support.fake_site import FakeAccount, PageBuilders

YEAR = 2016  # a puzzle whose example is read with the parser's default locators
DAY = 6
TITLE = "Day 6 - Advent of Code 2016"
HEAD = (
    '<!DOCTYPE html>\n<html lang="en-us">\n<head>\n<meta charset="utf-8"/>\n'
    f"<title>{TITLE}</title>\n</head>\n<body>\n<main>\n"
)
TAIL = "\n</main>\n</body>\n</html>\n"
SHELL = (
    f"<!DOCTYPE html><html><head><title>{TITLE}</title></head>"
    "<body><main>{articles}</main></body></html>"
)


def shell(articles: str) -> str:
    """Wrap ``articles`` in a minimal page with a readable title."""
    return SHELL.replace("{articles}", articles)


@pytest.mark.unit
def test_cleaning_an_initial_page_gives_the_fixed_template(
    pages: PageBuilders,
    account_a: FakeAccount,
    assert_valid_html: Callable[[str], None],
) -> None:
    """Show that cleaning an initial page gives the fixed template."""
    # Arrange
    raw = pages.initial(account_a, year=YEAR, day=DAY)

    # Act
    cleaned = clean_initial_page(html=raw, year=YEAR, day=DAY)

    # Assert
    assert cleaned.startswith(HEAD + '<article class="day-desc">')
    assert cleaned.endswith("</article>" + TAIL)
    assert cleaned.count("<article") == 1
    assert_valid_html(cleaned)


@pytest.mark.unit
def test_cleaning_keeps_the_puzzle_text_and_drops_everything_about_the_account(
    pages: PageBuilders, account_a: FakeAccount
) -> None:
    """Show that cleaning keeps the puzzle text and drops all account data."""
    # Arrange
    raw = pages.initial(account_a, year=YEAR, day=DAY)
    example = pages.example(year=YEAR, day=DAY)

    # Act
    cleaned = clean_initial_page(html=raw, year=YEAR, day=DAY)

    # Assert
    assert example.input_data in cleaned
    assert example.answer_a in cleaned
    for forbidden in (
        account_a.display_name,
        f"{account_a.stars}*",
        "footer text",
        "sidebar",
        "<form",
        "<header",
        "<nav",
        "get your input",
        "star-count",
    ):
        assert forbidden not in cleaned, forbidden


@pytest.mark.unit
def test_cleaning_is_idempotent(pages: PageBuilders, account_a: FakeAccount) -> None:
    """Show that cleaning is idempotent."""
    # Act
    once = clean_initial_page(
        html=pages.initial(account_a, year=YEAR, day=DAY), year=YEAR, day=DAY
    )

    # Assert
    assert clean_initial_page(html=once, year=YEAR, day=DAY) == once


@pytest.mark.unit
@pytest.mark.parametrize("state", ["part_one_solved", "solved"])
def test_a_solved_page_loses_every_answer_paragraph(
    pages: PageBuilders,
    account_a: FakeAccount,
    assert_valid_html: Callable[[str], None],
    state: str,
) -> None:
    """Show that a solved page loses every answer paragraph."""
    # Arrange
    raw = getattr(pages, state)(account_a, year=YEAR, day=DAY)

    # Act
    sanitised = sanitise_solved_page(html=raw, year=YEAR, day=DAY)

    # Assert
    assert "Your puzzle answer was" not in sanitised
    for part in ("a", "b"):
        assert account_a.answer_for(year=YEAR, day=DAY, part=part) not in sanitised
    assert sanitised.count("<article") == 2  # both parts are kept
    assert account_a.display_name not in sanitised
    assert_valid_html(sanitised)


@pytest.mark.unit
@pytest.mark.parametrize("state", ["part_one_solved", "solved"])
def test_the_example_parser_gets_the_example_not_the_real_answers(
    pages: PageBuilders, account_a: FakeAccount, state: str
) -> None:
    """Show that the example parser gets the example not the real answers."""
    # Arrange
    raw = getattr(pages, state)(account_a, year=YEAR, day=DAY)
    example = pages.example(year=YEAR, day=DAY)

    # Act
    sanitised = sanitise_solved_page(html=raw, year=YEAR, day=DAY)

    # Assert
    assert reference(Page.from_raw(sanitised), []) == [
        Example(example.input_data, example.answer_a, example.answer_b)
    ]


@pytest.mark.unit
def test_cleaning_an_initial_page_with_one_article_keeps_only_that_article() -> None:
    """Show that an initial page with one article gives a document with one article."""
    # Arrange
    raw = shell(articles="<article><p>Only part one.</p></article>")

    # Act
    cleaned = clean_initial_page(html=raw, year=YEAR, day=DAY)

    # Assert
    assert cleaned == f"{HEAD}<article><p>Only part one.</p></article>{TAIL}"


@pytest.mark.unit
@pytest.mark.parametrize(("year", "day"), [(2024, 25), (2025, 12)])
def test_a_final_day_keeps_its_single_article(
    pages: PageBuilders, account_a: FakeAccount, year: int, day: int
) -> None:
    """Show that a final day keeps its single article."""
    # Arrange
    raw = pages.solved(account_a, year=year, day=day)

    # Act
    sanitised = sanitise_solved_page(html=raw, year=year, day=day)

    # Assert
    assert sanitised.count("<article") == 1
    assert "Your puzzle answer was" not in sanitised
    assert account_a.answer_for(year=year, day=day, part="a") not in sanitised


@pytest.mark.unit
def test_the_title_is_rebuilt_from_the_requested_puzzle(
    pages: PageBuilders, account_a: FakeAccount
) -> None:
    """Show that the title is rebuilt from the requested puzzle."""
    # Act
    cleaned = clean_initial_page(
        html=pages.initial(account_a, year=YEAR, day=DAY), year=YEAR, day=DAY
    )

    # Assert
    assert f"<title>{TITLE}</title>" in cleaned


def unreadable_pages(pages: PageBuilders, account: FakeAccount) -> dict[str, str]:
    """Return pages that cannot be turned into a cached page, by description."""
    return {
        "empty": "",
        "no title": "<html><body><article><p>x</p></article></body></html>",
        "title of another puzzle": pages.initial(account, year=YEAR, day=DAY + 1),
        "another puzzle's site title": pages.without_title(account, year=YEAR, day=DAY),
        "no article": shell(""),
        "three articles": shell("<article>a</article>" * 3),
    }


@pytest.mark.unit
@pytest.mark.parametrize(
    "description",
    [
        "empty",
        "no title",
        "title of another puzzle",
        "another puzzle's site title",
        "no article",
        "three articles",
    ],
)
@pytest.mark.parametrize("function", [clean_initial_page, sanitise_solved_page])
def test_an_unreadable_page_names_the_puzzle_and_quotes_nothing(
    pages: PageBuilders,
    account_a: FakeAccount,
    description: str,
    function: Callable[..., str],
) -> None:
    """Show that an unreadable page names the puzzle and quotes nothing."""
    # Arrange
    raw = unreadable_pages(pages, account_a)[description]

    # Act / Assert
    with pytest.raises(PageNotRecognisedError) as raised:
        function(html=raw, year=YEAR, day=DAY)

    message = str(raised.value)
    assert "2016" in message
    assert "day 06" in message
    assert account_a.display_name not in message


@pytest.mark.unit
def test_nested_markup_and_multi_line_blocks_survive(
    assert_valid_html: Callable[[str], None],
) -> None:
    """Show that nested markup and multi line blocks survive."""
    # Arrange
    article = (
        '<article class="day-desc"><h2>--- Day 6: Nested ---</h2>'
        "<ul><li>one <span>two <em>three</em></span></li><li>four</li></ul>"
        "<pre><code>line 1\nline 2\n  line 3</code></pre>"
        "<p>a &lt; b &amp; c &quot;d&quot; café ☃</p></article>"
    )

    # Act
    cleaned = clean_initial_page(html=shell(article), year=YEAR, day=DAY)

    # Assert
    assert_valid_html(cleaned)
    assert "line 1\nline 2\n  line 3" in cleaned
    assert "<span>two <em>three</em></span>" in cleaned
    assert "café ☃" in cleaned


texts = st.text(
    alphabet=st.characters(
        whitelist_categories=("L", "N", "P", "S", "Zs"),
    ),
    max_size=80,
)


@pytest.mark.unit
# assert_valid_html holds no state, so sharing it between generated inputs is safe
@settings(max_examples=60, suppress_health_check=[HealthCheck.function_scoped_fixture])
@given(text=texts)
def test_any_text_inside_an_article_stays_valid_html_and_unchanged(
    assert_valid_html: Callable[[str], None],
    text: str,
) -> None:
    """Show that any text inside an article stays valid html and unchanged."""
    # Arrange
    safe = html.escape(text)
    article = (
        f'<article class="day-desc"><h2>--- Day 6: T ---</h2><p>{safe}</p>'
        f"<pre><code>{safe}</code></pre></article>"
    )

    # Act
    cleaned = clean_initial_page(html=shell(article), year=YEAR, day=DAY)

    # Assert
    assert_valid_html(cleaned)
    paragraph = Page.from_raw(cleaned).article_a.find("p")
    assert paragraph is not None
    assert paragraph.get_text() == text
    assert clean_initial_page(html=cleaned, year=YEAR, day=DAY) == cleaned


@pytest.mark.unit
def test_sanitising_leaves_aocds_cached_view_of_the_raw_page_untouched(
    pages: PageBuilders, account_a: FakeAccount
) -> None:
    """Show that sanitising leaves the view of aocd on the raw page untouched."""
    # Arrange
    raw = pages.solved(account_a, year=YEAR, day=DAY)
    real_answer = account_a.answer_for(year=YEAR, day=DAY, part="a")

    # Act
    sanitise_solved_page(html=raw, year=YEAR, day=DAY)
    clean_initial_page(html=raw, year=YEAR, day=DAY)

    # Assert
    # aocd caches the parsed soup by page text; editing it would hide the answers
    # from every later reader of the same text
    assert real_answer in Page.from_raw(raw).article_a.get_text()
