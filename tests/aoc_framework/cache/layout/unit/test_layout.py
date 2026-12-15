"""Unit tests for the cache layout: names, scopes, and validation (FR-001, FR-017)."""

from __future__ import annotations

# Standard libraries
import dataclasses
from pathlib import Path
from typing import TYPE_CHECKING, cast

# Third-party packages
import pytest
from hypothesis import given
from hypothesis import strategies as st

# Local application
from aoc_framework.cache.errors import InvalidAccountIdError, InvalidPuzzleDateError
from aoc_framework.cache.layout import (
    CacheLayout,
    PuzzlePaths,
    shared_examples_path,
    shared_initial_page_path,
    validate_puzzle_date,
)

if TYPE_CHECKING:
    from collections.abc import Callable

ROOT = Path("/aoc-data-never-created")
TOKEN_LIKE = "53616c7465645f5f0123456789abcdef"  # made-up value, not a real token

account_ids = st.from_regex(r"[0-9]{1,12}", fullmatch=True)
years = st.integers(min_value=2015, max_value=2100)
days = st.integers(min_value=1, max_value=25)


def expected_paths(*, account_id: str, year: int, day: int) -> PuzzlePaths:
    """Spell out the layout of ``contracts/layout.md`` independently of the code."""
    folder = ROOT / account_id / str(year)
    stem = f"{year}_{day:02d}"
    return PuzzlePaths(
        year_dir=folder,
        input=folder / f"{stem}_input.txt",
        answer_a=folder / f"{stem}a_answer.txt",
        answer_b=folder / f"{stem}b_answer.txt",
        submit_result=folder / f"{stem}_post.json",
        solved_page_1=folder / f"{stem}_prose.1.html",
        solved_page_2=folder / f"{stem}_prose.2.html",
        initial_page_staging=folder / f"{stem}_prose.0.html",
        shared_initial_page=ROOT / "prose" / str(year) / f"{stem}_prose.0.html",
        shared_examples=ROOT / "examples" / str(year) / f"{stem}_examples.json",
    )


@pytest.mark.unit
@given(account_id=account_ids, year=years, day=days)
def test_every_valid_puzzle_has_the_documented_paths(
    account_id: str, year: int, day: int
) -> None:
    """Show that every valid puzzle has the documented paths."""
    # Act
    paths = CacheLayout(root=ROOT, account_id=account_id).for_puzzle(year=year, day=day)

    # Assert
    assert paths == expected_paths(account_id=account_id, year=year, day=day)


@pytest.mark.unit
@given(account_id=account_ids, year=years, day=days)
def test_every_path_stays_inside_the_root_and_never_climbs(
    account_id: str, year: int, day: int
) -> None:
    """Show that every path stays inside the root and never climbs."""
    # Act
    paths = CacheLayout(root=ROOT, account_id=account_id).for_puzzle(year=year, day=day)

    # Assert
    for field in dataclasses.fields(paths):
        path = getattr(paths, field.name)
        assert path.is_relative_to(ROOT)
        assert ".." not in path.parts


@pytest.mark.unit
@given(account_id=account_ids, year=years, day=days)
def test_the_private_paths_are_directly_in_the_account_year_folder(
    account_id: str, year: int, day: int
) -> None:
    """Show that the private paths are directly in the account year folder."""
    # Arrange
    paths = CacheLayout(root=ROOT, account_id=account_id).for_puzzle(year=year, day=day)
    private = [
        paths.input,
        paths.answer_a,
        paths.answer_b,
        paths.submit_result,
        paths.solved_page_1,
        paths.solved_page_2,
        paths.initial_page_staging,
    ]

    # Act / Assert
    assert {path.parent for path in private} == {paths.year_dir}
    assert paths.year_dir == ROOT / account_id / str(year)


@pytest.mark.unit
def test_the_shared_paths_need_no_account() -> None:
    """Show that the shared paths need no account."""
    # Act / Assert
    assert shared_initial_page_path(root=ROOT, year=2016, day=6) == (
        ROOT / "prose" / "2016" / "2016_06_prose.0.html"
    )
    assert shared_examples_path(root=ROOT, year=2016, day=6) == (
        ROOT / "examples" / "2016" / "2016_06_examples.json"
    )


@pytest.mark.unit
@pytest.mark.parametrize(
    "bad",
    [
        "",
        "../x",
        "1/2",
        " 1",
        "1 ",
        "123\n",
        "12a",
        "-1",
        "١٢٣",  # Arabic-Indic digits
        TOKEN_LIKE,
    ],
)
def test_an_account_id_that_is_not_ascii_digits_is_rejected(bad: str) -> None:
    """Show that an account id that is not ascii digits is rejected."""
    # Act / Assert
    with pytest.raises(InvalidAccountIdError):
        CacheLayout(root=ROOT, account_id=bad)


@pytest.mark.unit
@pytest.mark.parametrize("good", ["1", "1234567", "0042"])
def test_ascii_digits_are_accepted_as_an_account_id(good: str) -> None:
    """Show that ascii digits are accepted as an account id."""
    # Act / Assert
    assert CacheLayout(root=ROOT, account_id=good).account_id == good


@pytest.mark.unit
@pytest.mark.parametrize("bad", [True, False, 2014, 0, -1, "2024", 2024.0, None])
def test_an_invalid_year_is_rejected(bad: object) -> None:
    """Show that an invalid year is rejected."""
    # Arrange
    layout = CacheLayout(root=ROOT, account_id="1")

    # Act / Assert
    with pytest.raises(InvalidPuzzleDateError) as raised:
        layout.for_puzzle(year=cast("int", bad), day=1)

    assert "year" in str(raised.value)


@pytest.mark.unit
@pytest.mark.parametrize("bad", [True, False, 0, 26, -1, "1", 1.0, None])
def test_an_invalid_day_is_rejected(bad: object) -> None:
    """Show that an invalid day is rejected."""
    # Arrange
    layout = CacheLayout(root=ROOT, account_id="1")

    # Act / Assert
    with pytest.raises(InvalidPuzzleDateError) as raised:
        layout.for_puzzle(year=2024, day=cast("int", bad))

    assert "day" in str(raised.value)


@pytest.mark.unit
@pytest.mark.parametrize(("year", "day"), [(2015, 1), (2099, 25), (2025, 12)])
def test_the_bounds_are_accepted(year: int, day: int) -> None:
    """Show that the bounds are accepted."""
    # Act
    paths = CacheLayout(root=ROOT, account_id="1").for_puzzle(year=year, day=day)

    # Assert
    assert paths.input.name == f"{year}_{day:02d}_input.txt"


@pytest.mark.unit
def test_the_year_is_checked_before_the_day() -> None:
    """Show that the year is checked before the day."""
    # Act / Assert
    with pytest.raises(InvalidPuzzleDateError) as raised:
        validate_puzzle_date(year=2014, day=99)

    assert "year" in str(raised.value)


@pytest.mark.unit
def test_validate_puzzle_date_returns_the_integers() -> None:
    """Show that `validate_puzzle_date` returns the integers."""
    # Act / Assert
    assert validate_puzzle_date(year=2024, day=7) == (2024, 7)


@pytest.mark.unit
def test_the_shared_helpers_validate_too() -> None:
    """Show that the shared helpers validate too."""
    # Act / Assert
    with pytest.raises(InvalidPuzzleDateError):
        shared_initial_page_path(root=ROOT, year=2014, day=1)
    with pytest.raises(InvalidPuzzleDateError):
        shared_examples_path(root=ROOT, year=2024, day=26)


@pytest.mark.unit
def test_nothing_is_created_by_building_or_validating(tmp_path: Path) -> None:
    """Show that nothing is created by building or validating."""
    # Arrange
    root = tmp_path / "aoc-data"
    layout = CacheLayout(root=root, account_id="1")

    layout.for_puzzle(year=2024, day=1)

    # Act / Assert
    with pytest.raises(InvalidPuzzleDateError):
        layout.for_puzzle(year=2014, day=1)
    with pytest.raises(InvalidAccountIdError):
        CacheLayout(root=root, account_id="x")

    assert list(tmp_path.iterdir()) == []


@pytest.mark.unit
def test_the_layout_and_the_paths_are_frozen() -> None:
    """Show that the layout and the paths are frozen."""
    # Arrange
    layout = CacheLayout(root=ROOT, account_id="1")
    paths = layout.for_puzzle(year=2024, day=1)

    # Act / Assert
    with pytest.raises(dataclasses.FrozenInstanceError):
        setattr(layout, "account_id", "2")  # noqa: B010  # a frozen field, refused on purpose
    with pytest.raises(dataclasses.FrozenInstanceError):
        setattr(paths, "input", ROOT)  # noqa: B010  # a frozen field, refused on purpose


@pytest.mark.unit
def test_the_parameters_accept_positional_arguments() -> None:
    """Show that the parameters accept positional arguments."""
    # Arrange
    factory: Callable[..., CacheLayout] = CacheLayout  # an alias: deliberate

    # Act / Assert
    assert factory(ROOT, "1") == CacheLayout(root=ROOT, account_id="1")
