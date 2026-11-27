"""Unit tests: explicit refresh of the shared page and the examples (FR-010)."""

import json
from typing import TYPE_CHECKING

import pytest
from aocd.exceptions import AocdError

from aoc_framework.cache.errors import (
    InitialPageUnavailableError,
    PageNotRecognisedError,
)
from aoc_framework.cache.pages import clean_initial_page
from aoc_framework.users._aocd import Example, Puzzle

if TYPE_CHECKING:
    from pathlib import Path

YEAR = 2016
DAY = 6
YEAR_ARGS = {"year": YEAR, "day": DAY}
PAGE_PATH = f"/{YEAR}/day/{DAY}"


@pytest.fixture
def puzzle(make_user, account_a):
    """Return account A's puzzle for the test date, over the fake site."""
    return make_user(account_a).puzzle(**YEAR_ARGS)


def private_files(puzzle) -> dict[str, bytes]:
    """Return the account's year-folder files by name."""
    folder = puzzle.input_data_path.parent
    return {p.name: p.read_bytes() for p in folder.iterdir() if p.is_file()}


def seed_shared_page(puzzle, text: str = "old shared page") -> Path:
    """Write a recognisable shared page and return its path."""
    path = puzzle._paths.shared_initial_page  # noqa: SLF001
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    return path


@pytest.mark.unit
def test_refresh_initial_page_replaces_the_shared_page_with_the_cleaned_one(
    puzzle, pages, account_a, assert_valid_html
) -> None:
    path = seed_shared_page(puzzle)

    puzzle.refresh_initial_page()

    refreshed = path.read_text(encoding="utf-8")
    assert refreshed == clean_initial_page(
        html=pages.initial(account_a, **YEAR_ARGS), **YEAR_ARGS
    )
    assert_valid_html(refreshed)
    assert not puzzle.prose0_path.exists()
    assert list(private_files(puzzle)) == []  # nothing else was written


@pytest.mark.unit
def test_refresh_initial_page_creates_the_shared_page_when_there_is_none(
    puzzle,
) -> None:
    puzzle.refresh_initial_page()

    assert puzzle._paths.shared_initial_page.is_file()  # noqa: SLF001


@pytest.mark.unit
def test_an_account_that_solved_part_one_cannot_refresh_the_initial_page(
    puzzle, fake_advent, account_a
) -> None:
    path = seed_shared_page(puzzle)
    fake_advent.set_state(account_a, **YEAR_ARGS, state="part_one_solved")

    with pytest.raises(InitialPageUnavailableError):
        puzzle.refresh_initial_page()

    assert path.read_text(encoding="utf-8") == "old shared page"
    assert not puzzle.prose0_path.exists()


@pytest.mark.unit
def test_a_failed_fetch_keeps_the_old_shared_page(puzzle, mocker) -> None:
    path = seed_shared_page(puzzle)
    mocker.patch.object(
        Puzzle, "_request_puzzle_page", side_effect=AocdError("HTTP 500")
    )

    with pytest.raises(AocdError, match="HTTP 500"):
        puzzle.refresh_initial_page()

    assert path.read_text(encoding="utf-8") == "old shared page"


@pytest.mark.unit
def test_a_page_that_cannot_be_cleaned_keeps_the_old_page_and_the_staging_file(
    puzzle, mocker
) -> None:
    path = seed_shared_page(puzzle)

    def stage(self: Puzzle) -> None:
        self.prose0_path.write_text("<html><body>no title</body></html>")

    mocker.patch.object(
        Puzzle, "_request_puzzle_page", autospec=True, side_effect=stage
    )

    with pytest.raises(PageNotRecognisedError):
        puzzle.refresh_initial_page()

    assert path.read_text(encoding="utf-8") == "old shared page"
    assert puzzle.prose0_path.is_file()


def stored(puzzle) -> dict:
    """Return the parsed shared example file."""
    path = puzzle._paths.shared_examples  # noqa: SLF001
    return json.loads(path.read_text(encoding="utf-8"))


def seed_examples(puzzle, parts: dict) -> bytes:
    """Write a shared example file and return its bytes."""
    path = puzzle._paths.shared_examples  # noqa: SLF001
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps({"version": 1, "parts": parts}), encoding="utf-8")
    return path.read_bytes()


@pytest.mark.unit
def test_refresh_examples_replaces_exactly_the_parts_the_page_supplies(
    puzzle, pages
) -> None:
    example = pages.example(**YEAR_ARGS)
    seed_examples(
        puzzle,
        {
            "a": [{"input_data": "OLD", "answer": "0"}],
            "b": [{"input_data": "KEEP", "answer": "7"}],
        },
    )

    result = (
        puzzle.refresh_examples()
    )  # the account is in the initial state: part a only

    assert stored(puzzle)["parts"] == {
        "a": [{"input_data": example.input_data, "answer": example.answer_a}],
        "b": [{"input_data": "KEEP", "answer": "7"}],
    }
    assert result == [
        Example(example.input_data, example.answer_a, None),
        Example("KEEP", None, "7"),
    ]


@pytest.mark.unit
def test_refresh_examples_requests_the_page_once(puzzle, fake_advent) -> None:
    puzzle.refresh_examples()

    assert fake_advent.count("GET", PAGE_PATH) == 1


@pytest.mark.unit
def test_refresh_examples_adds_part_two_for_an_account_that_solved_part_one(
    puzzle, fake_advent, account_a, pages
) -> None:
    example = pages.example(**YEAR_ARGS)
    fake_advent.set_state(account_a, **YEAR_ARGS, state="part_one_solved")

    result = puzzle.refresh_examples()

    assert puzzle.prose1_path.is_file()  # saved as the account's solved page
    assert result == [Example(example.input_data, example.answer_a, example.answer_b)]
    assert set(stored(puzzle)["parts"]) == {"a", "b"}


@pytest.mark.unit
def test_refresh_examples_leaves_other_private_files_alone(
    puzzle, fake_advent, account_a
) -> None:
    fake_advent.set_state(account_a, **YEAR_ARGS, state="part_one_solved")

    puzzle.refresh_examples()

    assert set(private_files(puzzle)) == {
        "2016_06_prose.1.html",  # the solved page
        "2016_06a_answer.txt",  # the answer aocd saves from that page
    }


@pytest.mark.unit
def test_a_failed_request_leaves_the_stored_examples_untouched(puzzle, mocker) -> None:
    before = seed_examples(puzzle, {"a": [{"input_data": "OLD", "answer": "0"}]})
    mocker.patch.object(
        Puzzle, "_request_puzzle_page", side_effect=AocdError("HTTP 500")
    )

    with pytest.raises(AocdError, match="HTTP 500"):
        puzzle.refresh_examples()

    assert puzzle._paths.shared_examples.read_bytes() == before  # noqa: SLF001


@pytest.mark.unit
def test_a_parser_failure_leaves_the_stored_examples_untouched(puzzle, mocker) -> None:
    before = seed_examples(puzzle, {"a": [{"input_data": "OLD", "answer": "0"}]})
    mocker.patch(
        "aoc_framework.cache.puzzle.load_example_parser", side_effect=ValueError("boom")
    )

    result = puzzle.refresh_examples()

    assert puzzle._paths.shared_examples.read_bytes() == before  # noqa: SLF001
    assert result == [Example("OLD", "0", None)]


@pytest.mark.unit
def test_an_unchanged_extraction_does_not_rewrite_the_file(puzzle) -> None:
    puzzle.refresh_examples()
    path = puzzle._paths.shared_examples  # noqa: SLF001
    first = path.stat().st_mtime_ns

    puzzle.refresh_examples()

    assert path.stat().st_mtime_ns == first
