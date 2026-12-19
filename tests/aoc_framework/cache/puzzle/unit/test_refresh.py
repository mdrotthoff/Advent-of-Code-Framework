"""Unit tests: explicit refresh of the shared page and the examples (FR-010)."""

from __future__ import annotations

# Standard libraries
import datetime as dt
import json
from typing import TYPE_CHECKING

# Third-party packages
import pytest
from aocd.exceptions import AocdError

# Local application
from aoc_framework.cache import puzzle as puzzle_module
from aoc_framework.cache.errors import (
    InitialPageUnavailableError,
    PageNotRecognisedError,
)
from aoc_framework.cache.pages import clean_initial_page
from aoc_framework.site.errors import PuzzleNotUnlockedError
from aoc_framework.users._aocd import Example, Puzzle

if TYPE_CHECKING:
    from collections.abc import Callable
    from pathlib import Path

    from pytest_mock import MockerFixture
    from time_machine import TimeMachineFixture

    from aoc_framework.cache import CachedPuzzle
    from aoc_framework.users.models import AocUser
    from tests.support.fake_site import FakeAccount, FakeAdvent, PageBuilders

YEAR = 2016
DAY = 6
YEAR_ARGS = {"year": YEAR, "day": DAY}
PAGE_PATH = f"/{YEAR}/day/{DAY}"


@pytest.fixture
def puzzle(make_user: Callable[..., AocUser], account_a: FakeAccount) -> CachedPuzzle:
    """Return account A's puzzle for the test date, over the fake site."""
    return make_user(account_a).puzzle(**YEAR_ARGS)  # pyrefly: ignore[bad-return]  # puzzle() is typed as aocd's Puzzle; the object is the cached subclass


def private_files(puzzle: CachedPuzzle) -> dict[str, bytes]:
    """Return the account's year-folder files by name."""
    folder = puzzle.input_data_path.parent
    return {p.name: p.read_bytes() for p in folder.iterdir() if p.is_file()}


def seed_shared_page(puzzle: CachedPuzzle, text: str = "old shared page") -> Path:
    """Write a recognisable shared page and return its path."""
    path = puzzle._paths.shared_initial_page
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    return path


@pytest.mark.unit
def test_refresh_initial_page_replaces_the_shared_page_with_the_cleaned_one(
    puzzle: CachedPuzzle,
    pages: PageBuilders,
    account_a: FakeAccount,
    assert_valid_html: Callable[[str], None],
) -> None:
    """Show that `refresh_initial_page` replaces the shared page with the new one."""
    # Arrange
    path = seed_shared_page(puzzle)

    # Act
    puzzle.refresh_initial_page()

    # Assert
    refreshed = path.read_text(encoding="utf-8")
    assert refreshed == clean_initial_page(
        html=pages.initial(account_a, **YEAR_ARGS), **YEAR_ARGS
    )
    assert_valid_html(refreshed)
    assert not puzzle.prose0_path.exists()
    assert list(private_files(puzzle)) == []  # nothing else was written


@pytest.mark.unit
def test_refresh_initial_page_creates_the_shared_page_when_there_is_none(
    puzzle: CachedPuzzle,
) -> None:
    """Show that `refresh_initial_page` creates the shared page when missing."""
    # Act
    puzzle.refresh_initial_page()

    # Assert
    assert puzzle._paths.shared_initial_page.is_file()


@pytest.mark.unit
def test_an_account_that_solved_part_one_cannot_refresh_the_initial_page(
    puzzle: CachedPuzzle, fake_advent: FakeAdvent, account_a: FakeAccount
) -> None:
    """Show that an account that solved part one cannot refresh the initial page."""
    # Arrange
    path = seed_shared_page(puzzle)
    fake_advent.set_state(account_a, **YEAR_ARGS, state="part_one_solved")

    # Act / Assert
    with pytest.raises(InitialPageUnavailableError):
        puzzle.refresh_initial_page()

    assert path.read_text(encoding="utf-8") == "old shared page"
    assert not puzzle.prose0_path.exists()


@pytest.mark.unit
def test_a_failed_fetch_keeps_the_old_shared_page(
    puzzle: CachedPuzzle, mocker: MockerFixture
) -> None:
    """Show that a failed fetch keeps the old shared page."""
    # Arrange
    path = seed_shared_page(puzzle)
    mocker.patch.object(
        Puzzle, "_request_puzzle_page", side_effect=AocdError("HTTP 500")
    )

    # Act / Assert
    with pytest.raises(AocdError, match="HTTP 500"):
        puzzle.refresh_initial_page()

    assert path.read_text(encoding="utf-8") == "old shared page"


@pytest.mark.unit
def test_a_page_that_cannot_be_cleaned_keeps_the_old_page_and_the_staging_file(
    puzzle: CachedPuzzle, mocker: MockerFixture
) -> None:
    """Show that an uncleanable page keeps the old page and the staging file."""
    # Arrange
    path = seed_shared_page(puzzle)

    def stage(self: Puzzle) -> None:
        self.prose0_path.write_text("<html><body>no title</body></html>")

    mocker.patch.object(
        Puzzle, "_request_puzzle_page", autospec=True, side_effect=stage
    )

    # Act / Assert
    with pytest.raises(PageNotRecognisedError):
        puzzle.refresh_initial_page()

    assert path.read_text(encoding="utf-8") == "old shared page"
    assert puzzle.prose0_path.is_file()


def stored(puzzle: CachedPuzzle) -> dict:
    """Return the parsed shared example file."""
    path = puzzle._paths.shared_examples
    return json.loads(path.read_text(encoding="utf-8"))


def seed_examples(puzzle: CachedPuzzle, parts: dict) -> bytes:
    """Write a shared example file and return its bytes."""
    path = puzzle._paths.shared_examples
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps({"version": 1, "parts": parts}), encoding="utf-8")
    return path.read_bytes()


@pytest.mark.unit
def test_refresh_examples_replaces_exactly_the_parts_the_page_supplies(
    puzzle: CachedPuzzle, pages: PageBuilders
) -> None:
    """Show that `refresh_examples` replaces exactly the parts the page supplies."""
    # Arrange
    example = pages.example(**YEAR_ARGS)
    seed_examples(
        puzzle,
        {
            "a": [{"input_data": "OLD", "answer": "0"}],
            "b": [{"input_data": "KEEP", "answer": "7"}],
        },
    )

    # Act
    result = (
        puzzle.refresh_examples()
    )  # the account is in the initial state: part a only

    # Assert
    assert stored(puzzle)["parts"] == {
        "a": [{"input_data": example.input_data, "answer": example.answer_a}],
        "b": [{"input_data": "KEEP", "answer": "7"}],
    }
    assert result == [
        Example(example.input_data, example.answer_a, None),
        Example("KEEP", None, "7"),
    ]


@pytest.mark.unit
def test_refresh_examples_requests_the_page_once(
    puzzle: CachedPuzzle, fake_advent: FakeAdvent
) -> None:
    """Show that `refresh_examples` requests the page once."""
    # Act
    puzzle.refresh_examples()

    # Assert
    assert fake_advent.count("GET", PAGE_PATH) == 1


@pytest.mark.unit
def test_refresh_examples_adds_part_two_for_an_account_that_solved_part_one(
    puzzle: CachedPuzzle,
    fake_advent: FakeAdvent,
    account_a: FakeAccount,
    pages: PageBuilders,
) -> None:
    """Show that `refresh_examples` adds part two for an account that solved one."""
    # Arrange
    example = pages.example(**YEAR_ARGS)
    fake_advent.set_state(account_a, **YEAR_ARGS, state="part_one_solved")

    # Act
    result = puzzle.refresh_examples()

    # Assert
    assert puzzle.prose1_path.is_file()  # saved as the account's solved page
    assert result == [Example(example.input_data, example.answer_a, example.answer_b)]
    assert set(stored(puzzle)["parts"]) == {"a", "b"}


@pytest.mark.unit
def test_refresh_examples_leaves_other_private_files_alone(
    puzzle: CachedPuzzle, fake_advent: FakeAdvent, account_a: FakeAccount
) -> None:
    """Show that `refresh_examples` leaves other private files alone."""
    # Arrange
    fake_advent.set_state(account_a, **YEAR_ARGS, state="part_one_solved")

    # Act
    puzzle.refresh_examples()

    # Assert
    assert set(private_files(puzzle)) == {
        "2016_06_prose.1.html",  # the solved page
        "2016_06a_answer.txt",  # the answer aocd saves from that page
    }


@pytest.mark.unit
def test_a_failed_request_leaves_the_stored_examples_untouched(
    puzzle: CachedPuzzle, mocker: MockerFixture
) -> None:
    """Show that a failed request leaves the stored examples untouched."""
    # Arrange
    before = seed_examples(puzzle, {"a": [{"input_data": "OLD", "answer": "0"}]})
    mocker.patch.object(
        Puzzle, "_request_puzzle_page", side_effect=AocdError("HTTP 500")
    )

    # Act / Assert
    with pytest.raises(AocdError, match="HTTP 500"):
        puzzle.refresh_examples()

    assert puzzle._paths.shared_examples.read_bytes() == before


@pytest.mark.unit
def test_a_parser_failure_leaves_the_stored_examples_untouched(
    puzzle: CachedPuzzle, mocker: MockerFixture
) -> None:
    """Show that a parser failure leaves the stored examples untouched."""
    # Arrange
    before = seed_examples(puzzle, {"a": [{"input_data": "OLD", "answer": "0"}]})
    mocker.patch(
        "aoc_framework.cache.puzzle.load_example_parser", side_effect=ValueError("boom")
    )

    # Act
    result = puzzle.refresh_examples()

    # Assert
    assert puzzle._paths.shared_examples.read_bytes() == before
    assert result == [Example("OLD", "0", None)]


@pytest.mark.unit
def test_an_unchanged_extraction_does_not_rewrite_the_file(
    puzzle: CachedPuzzle,
) -> None:
    """Show that an unchanged extraction does not rewrite the file."""
    # Arrange
    puzzle.refresh_examples()
    path = puzzle._paths.shared_examples
    first = path.stat().st_mtime_ns

    # Act
    puzzle.refresh_examples()

    # Assert
    assert path.stat().st_mtime_ns == first


@pytest.mark.unit
def test_refresh_initial_page_on_a_locked_puzzle_raises_before_any_request(
    make_user: Callable[..., AocUser],
    account_a: FakeAccount,
    fake_advent: FakeAdvent,
    time_machine: TimeMachineFixture,
) -> None:
    """Show that `refresh_initial_page` of a locked puzzle makes no request."""
    # Arrange
    opening = dt.datetime(2025, 12, 3, 5, 0, tzinfo=dt.UTC)
    time_machine.move_to(opening - dt.timedelta(hours=1), tick=False)
    locked = make_user(account_a).puzzle(year=2025, day=3)
    before = len(fake_advent.requests)

    # Act / Assert
    with pytest.raises(PuzzleNotUnlockedError):
        locked.refresh_initial_page()  # pyrefly: ignore[missing-attribute]  # typed as aocd's Puzzle; the object is the cached subclass

    assert len(fake_advent.requests) == before


@pytest.mark.unit
def test_a_failed_examples_write_raises_and_leaves_the_stored_examples(
    puzzle: CachedPuzzle, mocker: MockerFixture
) -> None:
    """Show that a failed write of the examples reaches the caller."""
    # Arrange
    before = seed_examples(puzzle, {"a": [{"input_data": "OLD", "answer": "0"}]})
    mocker.patch.object(
        puzzle_module, "write_shared_examples", side_effect=OSError("disk full")
    )

    # Act / Assert
    with pytest.raises(OSError, match="disk full"):
        puzzle.refresh_examples()

    assert puzzle._paths.shared_examples.read_bytes() == before
