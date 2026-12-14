"""Integration tests: the year layout in use against the fake site (FR-001, SC-001)."""

from __future__ import annotations

# Standard libraries
import json
import stat
from pathlib import Path
from typing import TYPE_CHECKING
from unittest.mock import patch

# Third-party packages
import pytest

# Local application
from aoc_framework.cache.puzzle import CachedPuzzle
from aoc_framework.users.registry import add_user, check_token, get_user, replace_token

if TYPE_CHECKING:
    from collections.abc import Callable

    from aoc_framework.users.models import AocUser
    from tests.support.fake_site import FakeAccount, FakeAdvent, PageBuilders

FILE_MODE = 0o600
MAX_FILES_PER_FOLDER = 150


def mode_of(path: Path) -> int:
    """Return the permission bits of ``path``."""
    return stat.S_IMODE(path.stat().st_mode)


def files(root: Path) -> list[str]:
    """Return the files under ``root`` as sorted paths relative to it."""
    return sorted(
        str(path.relative_to(root)) for path in root.rglob("*") if path.is_file()
    )


@pytest.mark.integration
def test_an_input_lands_in_the_year_folder_and_nowhere_else(
    make_user: Callable[..., AocUser], account_a: FakeAccount, configured_data_dir: Path
) -> None:
    """Show that an input lands in the year folder and nowhere else."""
    # Arrange
    user = make_user(account_a)

    # Act
    data = user.puzzle(year=2025, day=1).input_data

    # Assert
    assert data == account_a.input_for(year=2025, day=1)
    saved = configured_data_dir / account_a.account_id / "2025" / "2025_01_input.txt"
    assert saved.is_file()
    assert mode_of(saved) == FILE_MODE
    assert [name for name in files(configured_data_dir) if "input" in name] == [
        f"{account_a.account_id}/2025/2025_01_input.txt"
    ]


@pytest.mark.integration
def test_answers_the_submit_record_and_solved_pages_sit_beside_the_input(
    make_user: Callable[..., AocUser],
    account_a: FakeAccount,
    fake_advent: FakeAdvent,
    pages: PageBuilders,
    configured_data_dir: Path,
) -> None:
    """Show that answers, the submit record and solved pages sit beside the input."""
    # Arrange
    year, day = 2016, 6
    user = make_user(account_a)
    puzzle = user.puzzle(year=year, day=day)

    # Act
    puzzle._submit(  # noqa: SLF001
        value=account_a.answer_for(year=year, day=day, part="a"),
        part="a",
        reopen=False,
        quiet=True,
    )

    # Assert
    assert puzzle.answer_a == account_a.answer_for(year=year, day=day, part="a")
    fake_advent.set_state(account_a, year=year, day=day, state="solved")
    fresh = user.puzzle(year=year, day=day)
    fresh.answer_b  # noqa: B018  # looks the answer up, so aocd saves the solved page

    folder = configured_data_dir / account_a.account_id / str(year)
    names = sorted(path.name for path in folder.iterdir())
    assert names == [
        "2016_06_post.json",
        "2016_06_prose.2.html",
        "2016_06a_answer.txt",
        "2016_06b_answer.txt",
    ]
    for path in folder.iterdir():
        assert mode_of(path) == FILE_MODE, path.name
    shared = configured_data_dir / "prose" / str(year) / "2016_06_prose.0.html"
    assert shared.is_file()  # published from the initial page, no staging file left
    assert json.loads((folder / "2016_06_post.json").read_text(encoding="utf-8"))
    served = pages.solved(account_a, year=year, day=day)
    assert (folder / "2016_06_prose.2.html").read_text(encoding="utf-8") == served


@pytest.mark.integration
def test_two_years_give_two_folders_with_no_cross_year_files(
    make_user: Callable[..., AocUser], account_a: FakeAccount, configured_data_dir: Path
) -> None:
    """Show that two years give two folders with no cross year files."""
    # Arrange
    user = make_user(account_a)

    user.puzzle(year=2024, day=3).input_data  # noqa: B018

    # Act
    user.puzzle(year=2025, day=3).input_data  # noqa: B018

    # Assert
    assert files(configured_data_dir / account_a.account_id) == [
        "2024/2024_03_input.txt",
        "2025/2025_03_input.txt",
    ]


@pytest.mark.integration
def test_a_replaced_token_of_another_account_uses_its_folders_and_spares_the_old(
    configured_data_dir: Path,
    fake_advent: FakeAdvent,
    account_a: FakeAccount,
    account_b: FakeAccount,
) -> None:
    """Show that a replaced token of another account uses its own folders."""
    # Arrange
    fake_advent.register(account_a, account_b)
    add_user(name="casey", token=account_a.token)
    first = get_user(name="casey", owner_of=fake_advent.owner_of)
    first.puzzle(year=2025, day=1).input_data  # noqa: B018
    old_folder = configured_data_dir / account_a.account_id
    before = {name: (old_folder / name).read_bytes() for name in files(old_folder)}

    replace_token(name="casey", token=account_b.token)
    check_token(name="casey", owner_of=fake_advent.owner_of, allow_owner_change=True)
    second = get_user(name="casey", owner_of=fake_advent.owner_of)

    # Act
    data = second.puzzle(year=2025, day=1).input_data

    # Assert
    assert data == account_b.input_for(year=2025, day=1)
    assert files(configured_data_dir / account_b.account_id) == [
        "2025/2025_01_input.txt"
    ]
    assert {
        name: (old_folder / name).read_bytes() for name in files(old_folder)
    } == before


@pytest.mark.integration
def test_the_first_puzzle_of_an_unrecorded_user_records_the_account_and_uses_the_layout(
    make_user: Callable[..., AocUser], account_a: FakeAccount, configured_data_dir: Path
) -> None:
    """Show that an unrecorded user's first puzzle records the account."""
    # Arrange
    user = make_user(account_a)

    # Act / Assert
    assert user.account is None

    puzzle = user.puzzle(year=2025, day=2)

    assert user.account is not None
    assert user.account.account_id == account_a.account_id
    assert isinstance(puzzle, CachedPuzzle)
    assert puzzle.input_data_path == (
        configured_data_dir / account_a.account_id / "2025" / "2025_02_input.txt"
    )


@pytest.mark.integration
def test_caching_every_day_of_two_years_stays_organised(
    make_user: Callable[..., AocUser], account_a: FakeAccount, configured_data_dir: Path
) -> None:
    """Show that caching every day of two years stays organised."""
    # Arrange
    user = make_user(account_a)

    # Act
    for year in (2024, 2025):
        for day in range(1, 26):
            puzzle = user.puzzle(year=year, day=day)
            puzzle.input_data  # noqa: B018
            puzzle.answer_a_path.write_text("1", encoding="utf-8")
            puzzle.answer_b_path.write_text("2", encoding="utf-8")
            puzzle.submit_results_path.write_text("[]", encoding="utf-8")
            puzzle.prose1_path.write_text("<p>x</p>", encoding="utf-8")
            puzzle.prose2_path.write_text("<p>y</p>", encoding="utf-8")

    # Assert
    account_folder = configured_data_dir / account_a.account_id
    assert [path.name for path in account_folder.iterdir() if path.is_file()] == []
    for year_folder in account_folder.iterdir():
        assert len(list(year_folder.iterdir())) <= MAX_FILES_PER_FOLDER
        assert len(list(year_folder.iterdir())) == 25 * 6


@pytest.mark.integration
@pytest.mark.parametrize(
    "target", ["answer_a_path", "prose1_path", "submit_results_path"]
)
def test_a_failed_write_by_aocd_keeps_the_previous_file(
    make_user: Callable[..., AocUser], account_a: FakeAccount, target: str
) -> None:
    """Show that a failed write by aocd keeps the previous file."""
    # Arrange
    puzzle = make_user(account_a).puzzle(year=2025, day=1)
    path = getattr(puzzle, target)
    path.write_text("previous", encoding="utf-8")

    # Act / Assert
    with (
        patch.object(Path, "replace", side_effect=OSError("disk full")),
        pytest.raises(OSError, match="disk full"),
    ):
        path.write_text("new", encoding="utf-8")

    assert path.read_text(encoding="utf-8") == "previous"
    assert [p.name for p in path.parent.iterdir()] == [path.name]  # no temporary left
