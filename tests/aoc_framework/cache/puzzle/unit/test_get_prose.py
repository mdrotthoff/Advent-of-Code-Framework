"""Unit tests: ``_get_prose`` and ``_get_examples`` stay inside the account (FR-008)."""

from __future__ import annotations

# Standard libraries
import logging
from pathlib import Path
from typing import TYPE_CHECKING

# Third-party packages
import pytest
from aocd.exceptions import AocdError

# Local application
from aoc_framework.cache.errors import PageNotRecognisedError
from aoc_framework.cache.pages import clean_initial_page, sanitise_solved_page
from aoc_framework.users._aocd import Example

if TYPE_CHECKING:
    from collections.abc import Callable
    from unittest.mock import MagicMock, Mock

    from pytest_mock import MockerFixture

    from aoc_framework.cache import CachedPuzzle
    from tests.support.fake_site import FakeAccount, PageBuilders

YEAR = 2016  # a puzzle read with the example parser's default locators
DAY = 6
YEAR_ARGS = {"year": YEAR, "day": DAY}


@pytest.fixture
def puzzle(
    build_puzzle: Callable[..., CachedPuzzle], account_a: FakeAccount
) -> CachedPuzzle:
    """Return account A's puzzle for the test date."""
    return build_puzzle(account_a, **YEAR_ARGS)


@pytest.fixture
def request_page(mocker: MockerFixture) -> MagicMock:
    """Replace the network request by a mock and return it."""
    return mocker.patch("aoc_framework.cache.puzzle.CachedPuzzle._request_puzzle_page")


def put(path: Path, text: str) -> None:
    """Write ``text`` at ``path``, creating the folder."""
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def marked_page(*, marker: str) -> str:
    """Return a minimal page for the test date whose only text is ``marker``."""
    return (
        "<!DOCTYPE html><html><head><title>Day 6 - Advent of Code 2016</title></head>"
        f"<body><main><article><p>{marker}</p></article></main></body></html>"
    )


@pytest.mark.unit
def test_the_own_part_two_page_comes_before_every_other_source(
    puzzle: CachedPuzzle, request_page: MagicMock
) -> None:
    """Show that the own part two page comes before every other source."""
    # Arrange
    put(puzzle.prose2_path, marked_page(marker="TWO"))
    put(puzzle.prose1_path, marked_page(marker="ONE"))
    put(puzzle._paths.shared_initial_page, marked_page(marker="SHARED"))

    # Act
    text = puzzle._get_prose()

    # Assert
    assert "TWO" in text
    assert not any(other in text for other in ("ONE", "SHARED"))
    request_page.assert_not_called()


@pytest.mark.unit
def test_a_solved_page_comes_back_without_the_account_s_answers(
    puzzle: CachedPuzzle,
    request_page: MagicMock,
    pages: PageBuilders,
    account_a: FakeAccount,
) -> None:
    """Show that a solved page comes back without the account's answers."""
    # Arrange
    solved = pages.solved(account_a, **YEAR_ARGS)
    put(puzzle.prose2_path, solved)

    # Act
    text = puzzle._get_prose()

    # Assert
    assert text == sanitise_solved_page(html=solved, **YEAR_ARGS)
    assert "Your puzzle answer was" not in text
    assert account_a.answer_for(part="a", **YEAR_ARGS) not in text
    request_page.assert_not_called()


@pytest.mark.unit
def test_the_own_part_one_page_comes_next_sanitised(
    puzzle: CachedPuzzle,
    request_page: MagicMock,
    pages: PageBuilders,
    account_a: FakeAccount,
) -> None:
    """Show that the own part one page comes next sanitised."""
    # Arrange
    part_one = pages.part_one_solved(account_a, **YEAR_ARGS)
    put(puzzle.prose1_path, part_one)
    put(puzzle._paths.shared_initial_page, marked_page(marker="SHARED"))

    # Act
    text = puzzle._get_prose()

    # Assert
    assert text == sanitise_solved_page(html=part_one, **YEAR_ARGS)
    assert "Your puzzle answer was" not in text
    request_page.assert_not_called()


@pytest.mark.unit
def test_the_shared_initial_page_is_returned_and_a_staged_page_is_never_read(
    puzzle: CachedPuzzle,
    request_page: MagicMock,
    pages: PageBuilders,
    account_a: FakeAccount,
) -> None:
    """Show that the shared initial page is returned and a staged page is never read."""
    # Arrange
    shared = clean_initial_page(html=pages.initial(account_a, **YEAR_ARGS), **YEAR_ARGS)
    put(puzzle._paths.shared_initial_page, shared)
    put(puzzle.prose0_path, "staged, never used here")

    # Act / Assert
    assert puzzle._get_prose() == shared
    request_page.assert_not_called()


@pytest.mark.unit
def test_with_nothing_cached_the_page_is_requested_once_and_looked_up_again(
    puzzle: CachedPuzzle,
    request_page: MagicMock,
    pages: PageBuilders,
    account_a: FakeAccount,
) -> None:
    """Show that with nothing cached the page is requested once and looked up again."""
    # Arrange
    shared = clean_initial_page(html=pages.initial(account_a, **YEAR_ARGS), **YEAR_ARGS)
    request_page.side_effect = lambda: put(puzzle._paths.shared_initial_page, shared)

    # Act / Assert
    assert puzzle._get_prose() == shared
    request_page.assert_called_once_with()


@pytest.mark.unit
def test_a_request_that_yields_nothing_raises_an_aocd_error(
    puzzle: CachedPuzzle, request_page: MagicMock
) -> None:
    """Show that a request that yields nothing raises an aocd error."""
    # Act / Assert
    with pytest.raises(AocdError, match="2016/06"):
        puzzle._get_prose()

    request_page.assert_called_once_with()


@pytest.mark.unit
@pytest.mark.parametrize("force_precheck", [True, False])
def test_force_precheck_changes_nothing(
    puzzle: CachedPuzzle,
    request_page: MagicMock,
    pages: PageBuilders,
    account_a: FakeAccount,
    force_precheck: bool,
) -> None:
    """Show that `force_precheck` changes nothing."""
    # Arrange
    put(puzzle.prose1_path, pages.part_one_solved(account_a, **YEAR_ARGS))

    # Act
    with_flag = puzzle._get_prose(force_precheck=force_precheck)

    # Assert
    assert with_flag == puzzle._get_prose()
    request_page.assert_not_called()


@pytest.mark.unit
@pytest.mark.parametrize("attribute", ["prose2_path", "prose1_path"])
def test_an_unreadable_page_raises_page_not_recognised(
    puzzle: CachedPuzzle, request_page: MagicMock, attribute: str
) -> None:
    """Show that an unreadable page raises page not recognised."""
    # Arrange
    put(getattr(puzzle, attribute), "<html><body>no title here</body></html>")

    # Act / Assert
    with pytest.raises(PageNotRecognisedError):
        puzzle._get_prose()

    request_page.assert_not_called()


@pytest.mark.unit
def test_nothing_outside_the_account_and_shared_folders_is_opened(
    puzzle: CachedPuzzle,
    request_page: MagicMock,
    pages: PageBuilders,
    account_a: FakeAccount,
    account_b: FakeAccount,
) -> None:
    """Show that nothing outside the account and shared folders is opened."""
    # Arrange
    root = puzzle.input_data_path.parent.parent.parent
    other = root / account_b.account_id
    for name in ("2016_06_prose.1.html", "2016_06_prose.2.html", "2016_06_input.txt"):
        put(other / name, pages.solved(account_b, **YEAR_ARGS))
        put(other / "2016" / name, pages.solved(account_b, **YEAR_ARGS))
    put(puzzle.prose1_path, pages.part_one_solved(account_a, **YEAR_ARGS))
    touched: list[Path] = []

    # Act
    with pytest.MonkeyPatch.context() as patch:
        for method in ("read_text", "read_bytes", "open", "glob", "iterdir", "rglob"):
            patch.setattr(Path, method, recording(method=method, touched=touched))

        puzzle._get_prose(force_precheck=True)
        puzzle._get_examples()

    # Assert
    assert touched
    assert not [path for path in touched if other in (path, *path.parents)]
    request_page.assert_not_called()


def recording(*, method: str, touched: list[Path]) -> Callable[..., object]:
    """Return a replacement for ``Path.<method>`` that records its path."""
    real = getattr(Path, method)

    def spy(self: Path, *args: object, **kwargs: object) -> object:
        touched.append(Path(self))
        return real(self, *args, **kwargs)

    return spy


@pytest.fixture
def parser(mocker: MockerFixture) -> Mock:
    """Replace the example parser loader and return the parser mock."""
    fake = mocker.Mock(return_value=[Example("in", "a", "b")])
    fake.uses_real_datas = True
    mocker.patch("aoc_framework.cache.puzzle.load_example_parser", return_value=fake)
    return fake


@pytest.mark.unit
def test_examples_come_from_the_page_and_no_real_input_reaches_the_parser(
    puzzle: CachedPuzzle,
    request_page: MagicMock,
    parser: Mock,
    pages: PageBuilders,
    account_a: FakeAccount,
) -> None:
    """Show that examples come from the page and no real input reaches the parser."""
    # Arrange
    put(
        puzzle._paths.shared_initial_page,
        clean_initial_page(html=pages.initial(account_a, **YEAR_ARGS), **YEAR_ARGS),
    )

    # Act / Assert
    assert puzzle._get_examples() == [Example("in", "a", "b")]

    [(_page, real_inputs)] = [call.args for call in parser.call_args_list]
    assert real_inputs == []
    request_page.assert_not_called()


@pytest.mark.unit
def test_the_default_parser_finds_the_made_up_example(
    puzzle: CachedPuzzle,
    request_page: MagicMock,
    pages: PageBuilders,
    account_a: FakeAccount,
) -> None:
    """Show that the default parser finds the made up example."""
    # Arrange
    put(puzzle.prose1_path, pages.part_one_solved(account_a, **YEAR_ARGS))
    example = pages.example(**YEAR_ARGS)

    # Act / Assert
    assert puzzle._get_examples() == [
        Example(example.input_data, example.answer_a, example.answer_b)
    ]
    request_page.assert_not_called()


def warnings_of(caplog: pytest.LogCaptureFixture) -> list[str]:
    """Return the messages of the warnings logged so far."""
    return [r.getMessage() for r in caplog.records if r.levelno >= logging.WARNING]


@pytest.mark.unit
@pytest.mark.usefixtures("request_page")
def test_a_parser_failure_gives_an_empty_list_and_a_warning_without_page_text(
    puzzle: CachedPuzzle,
    parser: Mock,
    pages: PageBuilders,
    account_a: FakeAccount,
    caplog: pytest.LogCaptureFixture,
) -> None:
    """Show that a parser failure gives an empty list and a warning without text."""
    # Arrange
    put(puzzle.prose1_path, pages.part_one_solved(account_a, **YEAR_ARGS))
    parser.side_effect = ValueError("SECRET-PAGE-TEXT")

    # Act / Assert
    with caplog.at_level(logging.WARNING):
        assert puzzle._get_examples() == []
    assert warnings_of(caplog)
    assert not any("SECRET-PAGE-TEXT" in message for message in warnings_of(caplog))


@pytest.mark.unit
@pytest.mark.usefixtures("request_page")
def test_an_unreadable_page_gives_an_empty_list_and_a_warning_without_page_text(
    puzzle: CachedPuzzle, caplog: pytest.LogCaptureFixture
) -> None:
    """Show that an unreadable page gives an empty list and a warning without text."""
    # Arrange
    put(puzzle.prose1_path, "<html><body>SECRET-PAGE-TEXT</body></html>")

    # Act / Assert
    with caplog.at_level(logging.WARNING):
        assert puzzle._get_examples() == []
    assert warnings_of(caplog)
    assert not any("SECRET-PAGE-TEXT" in message for message in warnings_of(caplog))


def seed_stored_examples(puzzle: CachedPuzzle) -> bytes:
    """Store part one only, in a form the writer would never produce, and return it."""
    path = puzzle._paths.shared_examples
    put(path, '{"version":1,"parts":{"a":[{"input_data":"in","answer":"a"}]}}')
    return path.read_bytes()


@pytest.mark.unit
def test_part_one_stored_without_an_own_solved_page_touches_neither_parser_nor_site(
    puzzle: CachedPuzzle, request_page: MagicMock, parser: Mock
) -> None:
    """Show that stored part one with no solved page of this account adds nothing."""
    # Arrange
    seed_stored_examples(puzzle)

    # Act
    found = puzzle._get_examples()

    # Assert
    assert found == [Example("in", "a", None)]
    parser.assert_not_called()
    request_page.assert_not_called()


@pytest.mark.unit
@pytest.mark.usefixtures("request_page")  # no request may reach the network
def test_an_extraction_that_changes_nothing_does_not_rewrite_the_stored_examples(
    puzzle: CachedPuzzle,
    parser: Mock,
    pages: PageBuilders,
    account_a: FakeAccount,
) -> None:
    """Show that `_get_examples` writes the file only when the merge changed it."""
    # Arrange
    before = seed_stored_examples(puzzle)
    put(puzzle.prose1_path, pages.part_one_solved(account_a, **YEAR_ARGS))
    parser.return_value = [Example("in", "a", None)]

    # Act
    found = puzzle._get_examples()

    # Assert
    parser.assert_called_once()
    assert found == [Example("in", "a", None)]
    assert puzzle._paths.shared_examples.read_bytes() == before
