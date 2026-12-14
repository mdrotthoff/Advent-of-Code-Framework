"""Unit tests: the parameter order of the public API of ``aoc_framework.cache``.

Every exported constructor and public method has its ordered parameter names
pinned by a table (FR-002); changing an order is a deliberate edit of it.
"""

from __future__ import annotations

# Standard libraries
import inspect
from typing import TYPE_CHECKING

# Third-party packages
import pytest

# Local application
# None

if TYPE_CHECKING:
    from types import ModuleType

PACKAGE = "cache"
MINIMUM_ENTRIES = 10

EXPECTED_SIGNATURES: dict[str, tuple[str, ...]] = {
    "aoc_framework.cache.errors.CacheDirectoryError": ("folder", "reason"),
    "aoc_framework.cache.errors.CacheError": ("message", "details"),
    "aoc_framework.cache.errors.InitialPageUnavailableError": ("year", "day"),
    "aoc_framework.cache.errors.InvalidAccountIdError": ("account_id",),
    "aoc_framework.cache.errors.InvalidPuzzleDateError": ("field", "value"),
    "aoc_framework.cache.errors.PageNotRecognisedError": ("year", "day"),
    "aoc_framework.cache.layout.CacheLayout": ("root", "account_id"),
    "aoc_framework.cache.layout.CacheLayout.for_puzzle": ("year", "day"),
    "aoc_framework.cache.layout.PuzzlePaths": (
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
    ),
    "aoc_framework.cache.puzzle.CachedPuzzle": (
        "year",
        "day",
        "user",
        "layout",
        "name",
    ),
    "aoc_framework.cache.puzzle.CachedPuzzle.is_unlocked": (),
    "aoc_framework.cache.puzzle.CachedPuzzle.refresh_examples": ("parser_name",),
    "aoc_framework.cache.puzzle.CachedPuzzle.refresh_initial_page": (),
    "aoc_framework.cache.puzzle.CachedPuzzle.submit_answer": ("part", "value", "sleep"),
    "aoc_framework.cache.puzzle.CachedPuzzle.time_until_unlock": (),
}


@pytest.mark.unit
def test_every_public_callable_has_its_parameters_pinned(surface: ModuleType) -> None:
    """Show that every public callable has its parameters pinned."""
    # Arrange
    entries = surface.public_entries(package=PACKAGE)

    # Act / Assert
    assert surface.compare_tables(expected=EXPECTED_SIGNATURES, entries=entries) == []
    assert len(entries) >= MINIMUM_ENTRIES


@pytest.mark.unit
def test_no_public_callable_has_a_keyword_only_parameter(surface: ModuleType) -> None:
    """Show that no public callable has a keyword only parameter."""
    # Act / Assert
    for entry in surface.public_entries(package=PACKAGE):
        signature = surface.signature_of(target=entry.target)
        kinds = {parameter.kind for parameter in signature.parameters.values()}
        assert inspect.Parameter.KEYWORD_ONLY not in kinds, entry.key


@pytest.mark.unit
def test_the_docstring_lists_the_parameters_in_signature_order(
    surface: ModuleType,
) -> None:
    """Show that the docstring lists the parameters in signature order."""
    # Act
    problems = [
        problem
        for entry in surface.public_entries(package=PACKAGE)
        if (problem := surface.order_problem(entry=entry)) is not None
    ]

    # Assert
    assert problems == []


@pytest.mark.unit
@pytest.mark.parametrize(
    ("change", "message"),
    [
        ("reorder", "expected"),
        ("rename", "expected"),
        ("drop", "no entry in the table"),
        ("stale", "stale table entry"),
    ],
)
def test_a_changed_table_is_reported_naming_the_key(
    surface: ModuleType, change: str, message: str
) -> None:
    """Show that a changed table is reported naming the key."""
    # Arrange
    entries = surface.public_entries(package=PACKAGE)
    changed = dict(EXPECTED_SIGNATURES)
    key = next(entry.key for entry in entries if len(entry.parameters) >= 2)
    if change == "reorder":
        changed[key] = tuple(reversed(changed[key]))
    elif change == "rename":
        changed[key] = ("renamed", *changed[key][1:])
    elif change == "drop":
        del changed[key]
    else:
        changed["aoc_framework.gone.removed"] = ("a",)
        key = "aoc_framework.gone.removed"

    # Act
    problems = surface.compare_tables(expected=changed, entries=entries)

    # Assert
    assert len(problems) == 1
    assert problems[0].startswith(key)
    assert message in problems[0]
