"""Integration tests: positional calls give the keyword result, ``aoc_framework.cache``.

Every exported constructor and every public method with parameters is called once by
keyword and once by position in the documented order, each time from a fresh data
folder, and the two results must be equal (FR-002, SC-001). The positional call is made
through an alias, the documented form, so the call-site guard stays green.
"""

from __future__ import annotations

# Standard libraries
from types import SimpleNamespace
from typing import TYPE_CHECKING, Any

# Third-party packages
import pytest
from aocd.models import User

# Local application
from aoc_framework.cache import (
    CacheDirectoryError,
    CachedPuzzle,
    CacheError,
    CacheLayout,
    InitialPageUnavailableError,
    InvalidAccountIdError,
    InvalidPuzzleDateError,
    PageNotRecognisedError,
    PuzzlePaths,
)

if TYPE_CHECKING:
    from collections.abc import Callable
    from pathlib import Path
    from types import ModuleType

    from tests.support.fake_site import FakeAccount, FakeAdvent, ReplyBuilders

PACKAGE = "cache"
ANSWER = "48151623"

type Call = Callable[..., Any]
type Recipe = Callable[[Call], object]


def key_of(cls: type) -> str:
    """Return the table key of a class."""
    return f"{cls.__module__}.{cls.__qualname__}"


def constructing(cls: type, **kwargs: object) -> Recipe:
    """Return a recipe that builds ``cls`` from ``kwargs``."""

    def recipe(call: Call) -> object:
        return call(cls, **kwargs)

    return recipe


def the_layout_recipes(*, folder: Path) -> dict[str, Recipe]:
    """Return the recipes of the layout, the paths and the plain errors."""
    layout = CacheLayout(root=folder, account_id="1")
    names = [
        "year_dir",
        "input",
        "answer_a",
        "answer_b",
        "submit_result",
        "solved_page_1",
        "solved_page_2",
        "initial_page_staging",
        "shared_initial_page",
        "shared_examples",
    ]
    return {
        key_of(CacheDirectoryError): constructing(
            CacheDirectoryError, folder="a-folder", reason="not writable"
        ),
        key_of(CacheError): constructing(
            CacheError, message="something went wrong", details={"key": "value"}
        ),
        key_of(InitialPageUnavailableError): constructing(
            InitialPageUnavailableError, year=2016, day=6
        ),
        key_of(InvalidAccountIdError): constructing(
            InvalidAccountIdError, account_id="12a"
        ),
        key_of(InvalidPuzzleDateError): constructing(
            InvalidPuzzleDateError, field="year", value=1999
        ),
        key_of(PageNotRecognisedError): constructing(
            PageNotRecognisedError, year=2016, day=6
        ),
        key_of(CacheLayout): constructing(CacheLayout, root=folder, account_id="1"),
        f"{key_of(CacheLayout)}.for_puzzle": lambda call: call(
            layout.for_puzzle, year=2016, day=6
        ),
        key_of(PuzzlePaths): constructing(
            PuzzlePaths, **{name: folder / name for name in names}
        ),
    }


@pytest.fixture
def kit(
    build_puzzle: Callable[..., CachedPuzzle],
    open_puzzle: Callable[..., CachedPuzzle],
    fake_advent: FakeAdvent,
    replies: ReplyBuilders,
    account_a: FakeAccount,
) -> SimpleNamespace:
    """Bundle the fixtures that build puzzles on the fake site."""
    return SimpleNamespace(
        build_puzzle=build_puzzle,
        open_puzzle=open_puzzle,
        fake_advent=fake_advent,
        replies=replies,
        account=account_a,
    )


def puzzle_recipes(*, kit: SimpleNamespace, folder: Path) -> dict[str, Recipe]:
    """Return the recipes of the puzzle constructor and its methods."""
    account = kit.account

    def construct(call: Call) -> object:
        kit.build_puzzle(account)  # primes the user memo, as AocUser.puzzle does
        puzzle = call(
            CachedPuzzle,
            year=2016,
            day=6,
            user=User(token=account.token),
            layout=CacheLayout(root=folder, account_id=account.account_id),
            name=None,
        )
        return (puzzle.year, puzzle.day, puzzle.user_name)

    def refresh(call: Call) -> object:
        puzzle = kit.open_puzzle(year=2016, day=6)
        return call(puzzle.refresh_examples, parser_name="reference")

    def submit(call: Call) -> object:
        puzzle = kit.open_puzzle(year=2016, day=6)
        kit.fake_advent.script_answers(kit.replies.right())
        return call(puzzle.submit_answer, part="a", value=ANSWER, sleep=None)

    base = key_of(CachedPuzzle)
    return {
        base: construct,
        f"{base}.refresh_examples": refresh,
        f"{base}.submit_answer": submit,
    }


@pytest.mark.integration
def test_every_cache_callable_gives_the_same_result_by_position(
    surface: ModuleType, configured_data_dir: Path, kit: SimpleNamespace
) -> None:
    """Show that every cache callable gives the same result by position."""
    # Arrange
    entries = {entry.key: entry for entry in surface.public_entries(package=PACKAGE)}
    folder = configured_data_dir
    recipes = {
        **the_layout_recipes(folder=folder),
        **puzzle_recipes(kit=kit, folder=folder),
    }
    needed = {key for key, entry in entries.items() if entry.parameters}

    # Act / Assert
    assert needed - set(recipes) == set(), "a public callable has no recipe"
    assert set(recipes) - needed == set(), "a recipe has no public callable"

    for key, recipe in sorted(recipes.items()):
        results = []
        for style in ("keyword", "positional"):
            surface.clear_folder(folder=folder)
            kit.fake_advent.register(kit.account)
            results.append(surface.normalise(value=recipe(surface.caller(style=style))))
        assert results[0] == results[1], f"{key}: {results}"
