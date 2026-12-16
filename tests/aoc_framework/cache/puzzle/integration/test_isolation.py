"""Integration tests: account B's data never reaches account A (FR-008, SC-002)."""

from __future__ import annotations

# Standard libraries
from typing import TYPE_CHECKING

# Third-party packages
import pytest

# Local application
from aoc_framework.users._aocd import Example

if TYPE_CHECKING:
    from collections.abc import Callable
    from pathlib import Path
    from unittest.mock import Mock

    from pytest_mock import MockerFixture

    from aoc_framework.cache import CachedPuzzle
    from aoc_framework.users.models import AocUser
    from tests.support.fake_site import FakeAccount, FakeAdvent, PageBuilders

YEAR = 2016
DAY = 6
YEAR_ARGS = {"year": YEAR, "day": DAY}
PAGE_PATH = f"/{YEAR}/day/{DAY}"


def plant_other_accounts_data(
    *, root: Path, account_b: FakeAccount, pages: PageBuilders
) -> list[str]:
    """Put B's solved pages and input where upstream aocd would find them.

    Both the new layout and the old, upstream-style flat names are used. Returns the
    texts that must never reach A.
    """
    solved = pages.solved(account_b, **YEAR_ARGS)
    folder = root / account_b.account_id
    secret_input = "B-REAL-INPUT-DO-NOT-LEAK"
    for target in (folder, folder / str(YEAR)):
        target.mkdir(parents=True, exist_ok=True)
        (target / f"{YEAR}_{DAY:02d}_prose.1.html").write_text(solved)
        (target / f"{YEAR}_{DAY:02d}_prose.2.html").write_text(solved)
        (target / f"{YEAR}_{DAY:02d}_input.txt").write_text(secret_input)
    return [
        secret_input,
        account_b.display_name,
        account_b.answer_for(part="a", **YEAR_ARGS),
        account_b.answer_for(part="b", **YEAR_ARGS),
    ]


@pytest.fixture
def parser(mocker: MockerFixture) -> Mock:
    """Wrap the real reference parser, recording what it is given."""
    from aocd_example_parser import reference  # noqa: PLC0415  # imported when the fixture runs

    spy = mocker.Mock(side_effect=reference)
    spy.uses_real_datas = True  # ask for real inputs, as a hostile parser might
    mocker.patch("aoc_framework.cache.puzzle.load_example_parser", return_value=spy)
    return spy


@pytest.fixture
def forbidden(
    configured_data_dir: Path,
    fake_advent: FakeAdvent,
    account_b: FakeAccount,
    pages: PageBuilders,
) -> list[str]:
    """Plant B's data (registered with the site) and return the texts A must not see."""
    fake_advent.register(account_b)
    return plant_other_accounts_data(
        root=configured_data_dir, account_b=account_b, pages=pages
    )


@pytest.fixture
def puzzle(make_user: Callable[..., AocUser], account_a: FakeAccount) -> CachedPuzzle:
    """Return account A's puzzle for the test date."""
    return make_user(account_a).puzzle(**YEAR_ARGS)  # pyrefly: ignore[bad-return]  # puzzle() is typed as aocd's Puzzle; the object is the cached subclass


def leaks(*, root: Path, needles: list[str]) -> list[tuple[str, str]]:
    """Return ``(file name, needle)`` for each needle found under ``root``."""
    return [
        (path.name, needle)
        for path in sorted(root.rglob("*"))
        if path.is_file()
        for needle in needles
        if needle.encode() in path.read_bytes()
    ]


@pytest.mark.integration
def test_a_never_sees_bs_pages_inputs_or_answers(
    puzzle: CachedPuzzle, parser: Mock, forbidden: list[str], pages: PageBuilders
) -> None:
    """Show that account A never sees account B's pages, inputs or answers."""
    # Arrange
    example = pages.example(**YEAR_ARGS)

    # Act
    title = puzzle.title
    examples = puzzle.examples
    eggs = puzzle.easter_eggs

    # Assert
    assert title == f"Made-up Puzzle {DAY}"
    assert examples == [Example(example.input_data, example.answer_a, None)]
    assert eggs == []
    [(_page, real_inputs)] = [call.args for call in parser.call_args_list]
    assert real_inputs == []
    for text in forbidden:
        assert text not in (title, repr(examples), repr(eggs))
    own = puzzle.input_data_path.parent.parent
    assert leaks(root=own, needles=forbidden) == []


@pytest.mark.integration
def test_a_cached_page_means_no_further_request(
    puzzle: CachedPuzzle, fake_advent: FakeAdvent
) -> None:
    """Show that a cached page means no further request."""
    # Arrange
    puzzle.title

    # Act
    puzzle.examples
    puzzle.easter_eggs
    puzzle.examples

    # Assert
    assert fake_advent.count("GET", PAGE_PATH) == 1


@pytest.mark.integration
@pytest.mark.usefixtures("forbidden")
def test_a_solved_account_uses_its_own_sanitised_page(
    make_user: Callable[..., AocUser],
    account_a: FakeAccount,
    account_b: FakeAccount,
    fake_advent: FakeAdvent,
    pages: PageBuilders,
) -> None:
    """Show that a solved account uses its own sanitised page."""
    # Arrange
    fake_advent.set_state(account_a, year=YEAR, day=DAY, state="solved")
    puzzle = make_user(account_a).puzzle(**YEAR_ARGS)
    example = pages.example(**YEAR_ARGS)

    # Act
    examples = puzzle.examples

    # Assert
    assert examples == [Example(example.input_data, example.answer_a, example.answer_b)]
    prose = puzzle._get_prose()
    assert "Your puzzle answer was" not in prose
    assert account_a.answer_for(part="a", **YEAR_ARGS) not in prose
    assert account_b.answer_for(part="a", **YEAR_ARGS) not in prose
    assert fake_advent.count("GET", PAGE_PATH) == 1
