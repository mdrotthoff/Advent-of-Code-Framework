"""Turn raw puzzle pages into the safe forms the cache stores (FR-004, FR-021).

A raw page carries the account's display name, star count, navigation, and, once solved,
its real answers. Only the puzzle text (the ``<article>`` blocks) is wanted:

* :func:`clean_initial_page` builds the page that is shared between accounts;
* :func:`sanitise_solved_page` builds the answer-free copy of an account's own solved
  page that the example parser reads.

Both write the same fixed, valid HTML document made from the parsed ``<article>`` tags,
so nothing is sliced or matched textually and every result passes an HTML parser
(FR-021). The title is rebuilt from the requested year and day and must agree with the
page's own, so a page for another puzzle can never be published under this one.
"""

from __future__ import annotations

# Standard libraries
from copy import copy
from typing import TYPE_CHECKING, Protocol

# Third-party packages
# None
# Local application
from aoc_framework.cache.errors import PageNotRecognisedError
from aoc_framework.users._aocd import ExampleParserError, Page

if TYPE_CHECKING:
    from collections.abc import Iterable


class ParagraphLike(Protocol):
    """What the cleanup needs from a paragraph (a ``bs4.Tag`` satisfies it)."""

    # Public methods
    def decompose(self) -> None:
        """Remove the paragraph from its page."""
        ...

    def get_text(self) -> str:
        """Return the visible text of the paragraph."""
        ...


class ArticleLike(Protocol):
    """What the cleanup needs from an article (a ``bs4.Tag`` satisfies it).

    A structural type keeps ``bs4`` (a library that comes through aocd and is not a
    declared dependency) out of the framework's own imports.
    """

    # Public methods
    def find_all(self, name: str) -> Iterable[ParagraphLike]:
        """Return the descendants with the given tag name."""
        ...


ANSWER_PREFIX = "Your puzzle answer was"
TEMPLATE = (
    "<!DOCTYPE html>\n"
    '<html lang="en-us">\n'
    "<head>\n"
    '<meta charset="utf-8"/>\n'
    "<title>Day {day} - Advent of Code {year}</title>\n"
    "</head>\n"
    "<body>\n"
    "<main>\n"
    "{articles}\n"
    "</main>\n"
    "</body>\n"
    "</html>\n"
)


def _build_page(html: str, year: int, day: int) -> str:
    """Build the fixed document from the articles of ``html``.

    Args:
        html: A raw puzzle page.
        year: The puzzle year the page must be for.
        day: The puzzle day the page must be for.

    Returns:
        The cleaned document with answer paragraphs removed.

    Raises:
        PageNotRecognisedError: The page cannot be read, is for another puzzle, or has
            no, or too many, articles.
    """
    try:
        page = Page.from_raw(html)
    except (ExampleParserError, AttributeError) as error:
        # AttributeError: aocd reads ``soup.title.text`` without checking for a title.
        raise PageNotRecognisedError(year=year, day=day) from error
    if (page.year, page.day) != (year, day):
        raise PageNotRecognisedError(year=year, day=day)
    # aocd caches the parsed page by its text, so edit copies, never the shared tags.
    originals = (
        [page.article_a] if page.article_b is None else [page.article_a, page.article_b]
    )
    articles = [copy(article) for article in originals]
    for article in articles:
        _drop_answer_paragraphs(article=article)
    return TEMPLATE.format(
        day=day, year=year, articles="\n".join(str(article) for article in articles)
    )


def _drop_answer_paragraphs(article: ArticleLike) -> None:
    """Remove every "Your puzzle answer was ..." paragraph from ``article``."""
    for paragraph in article.find_all("p"):
        if paragraph.get_text().startswith(ANSWER_PREFIX):
            paragraph.decompose()


def clean_initial_page(html: str, year: int, day: int) -> str:
    """Build the shareable copy of a puzzle's initial page.

    Args:
        html: The raw page, fetched while part one is unsolved.
        year: The puzzle year.
        day: The puzzle day.

    Returns:
        A valid HTML document holding only the puzzle text under a rebuilt title.

    Raises:
        PageNotRecognisedError: The page is not readable as this puzzle's page.
    """
    return _build_page(html=html, year=year, day=day)


def sanitise_solved_page(html: str, year: int, day: int) -> str:
    """Build the answer-free copy of an account's solved page.

    Args:
        html: The raw page, possibly with real answers on it.
        year: The puzzle year.
        day: The puzzle day.

    Returns:
        A valid HTML document with the puzzle text of both parts and no answers.

    Raises:
        PageNotRecognisedError: The page is not readable as this puzzle's page.
    """
    return _build_page(html=html, year=year, day=day)
