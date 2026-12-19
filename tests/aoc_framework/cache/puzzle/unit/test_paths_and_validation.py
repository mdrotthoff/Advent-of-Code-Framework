"""Unit tests: ``CachedPuzzle`` paths, validation and damaged files (FR-001, FR-015)."""

from __future__ import annotations

# Standard libraries
import logging
import os
import stat
from typing import TYPE_CHECKING

# Third-party packages
import pytest

# Local application
from aoc_framework.cache.errors import CacheDirectoryError, InvalidPuzzleDateError
from aoc_framework.cache.layout import CacheLayout
from aoc_framework.private_files import PrivatePath
from aoc_framework.users import paths
from aoc_framework.users._aocd import Puzzle
from aoc_framework.users.errors import DataFolderNotFoundError

if TYPE_CHECKING:
    from collections.abc import Callable, Iterator
    from pathlib import Path

    from aoc_framework.cache import CachedPuzzle
    from tests.support.fake_site import FakeAccount

DIR_MODE = 0o700
PRIVATE_NAMES = (
    "input_data_path",
    "answer_a_path",
    "answer_b_path",
    "submit_results_path",
    "prose1_path",
    "prose2_path",
)


def mode_of(path: Path) -> int:
    """Return the permission bits of ``path``."""
    return stat.S_IMODE(path.stat().st_mode)


@pytest.mark.unit
def test_building_a_puzzle_creates_the_year_folder_owner_only(
    build_puzzle: Callable[..., CachedPuzzle],
    account_a: FakeAccount,
    configured_data_dir: Path,
) -> None:
    """Show that building a puzzle creates the year folder owner only."""
    # Act
    build_puzzle(account_a, year=2025, day=1)

    # Assert
    folder = configured_data_dir / account_a.account_id / "2025"
    assert folder.is_dir()
    assert mode_of(folder) == DIR_MODE


@pytest.fixture
def permissive_umask() -> Iterator[None]:
    """Run the test with umask 000 so a folder made without a mode is world-writable."""
    previous = os.umask(0)
    try:
        yield
    finally:
        os.umask(previous)


@pytest.mark.unit
@pytest.mark.usefixtures("permissive_umask")
def test_a_new_account_gets_an_owner_only_account_folder_and_year_folder(
    build_puzzle: Callable[..., CachedPuzzle],
    account_a: FakeAccount,
    configured_data_dir: Path,
) -> None:
    """Show that a new account gets an owner only account folder and year folder."""
    # Act
    build_puzzle(account_a, year=2025, day=1)

    # Assert
    account_folder = configured_data_dir / account_a.account_id
    assert mode_of(account_folder) == DIR_MODE
    assert mode_of(account_folder / "2025") == DIR_MODE


@pytest.mark.unit
def test_existing_looser_account_and_year_folders_are_tightened(
    build_puzzle: Callable[..., CachedPuzzle],
    account_a: FakeAccount,
    configured_data_dir: Path,
) -> None:
    """Show that existing looser account and year folders are tightened."""
    # Arrange
    year_folder = configured_data_dir / account_a.account_id / "2025"
    year_folder.mkdir(parents=True)
    for folder in (year_folder.parent, year_folder):
        folder.chmod(0o775)

    # Act
    build_puzzle(account_a, year=2025, day=1)

    # Assert
    assert mode_of(year_folder.parent) == DIR_MODE
    assert mode_of(year_folder) == DIR_MODE


@pytest.mark.unit
def test_the_data_folder_itself_is_left_as_it_was(
    build_puzzle: Callable[..., CachedPuzzle],
    account_a: FakeAccount,
    configured_data_dir: Path,
) -> None:
    """Show that the data folder itself is left as it was."""
    # Arrange
    configured_data_dir.chmod(0o750)

    # Act
    build_puzzle(account_a, year=2025, day=1)

    # Assert
    assert mode_of(configured_data_dir) == 0o750


@pytest.mark.unit
def test_the_path_attributes_are_the_layout_paths_as_private_paths(
    build_puzzle: Callable[..., CachedPuzzle],
    account_a: FakeAccount,
    configured_data_dir: Path,
) -> None:
    """Show that the path attributes are the layout paths as private paths."""
    # Arrange
    puzzle = build_puzzle(account_a, year=2025, day=7)
    layout = CacheLayout(root=configured_data_dir, account_id=account_a.account_id)

    # Act
    paths = layout.for_puzzle(year=2025, day=7)

    # Assert
    assert puzzle.input_data_path == paths.input
    assert puzzle.answer_a_path == paths.answer_a
    assert puzzle.answer_b_path == paths.answer_b
    assert puzzle.submit_results_path == paths.submit_result
    assert puzzle.prose1_path == paths.solved_page_1
    assert puzzle.prose2_path == paths.solved_page_2
    assert puzzle.prose0_path == paths.initial_page_staging
    for name in (*PRIVATE_NAMES, "prose0_path"):
        assert isinstance(getattr(puzzle, name), PrivatePath), name


@pytest.mark.unit
def test_the_initial_page_is_staged_privately_not_in_the_shared_folder(
    build_puzzle: Callable[..., CachedPuzzle],
    account_a: FakeAccount,
    configured_data_dir: Path,
) -> None:
    """Show that the initial page is staged privately not in the shared folder."""
    # Act
    puzzle = build_puzzle(account_a)

    # Assert
    assert puzzle.prose0_path.is_relative_to(
        configured_data_dir / account_a.account_id / "2025"
    )
    assert not puzzle.prose0_path.is_relative_to(configured_data_dir / "prose")


@pytest.mark.unit
def test_it_is_an_aocd_puzzle(
    build_puzzle: Callable[..., CachedPuzzle], account_a: FakeAccount
) -> None:
    """Show that a cached puzzle is still an aocd puzzle."""
    # Act / Assert
    assert isinstance(build_puzzle(account_a), Puzzle)


@pytest.mark.unit
@pytest.mark.parametrize(
    ("year", "day"),
    [
        (2014, 1),
        (2025, 0),
        (2025, 26),
        (True, 1),
        (2025, True),
        ("2025", 1),
        (2025, "1"),
    ],
)
def test_an_invalid_date_is_refused_before_anything_exists(
    build_puzzle: Callable[..., CachedPuzzle],
    account_a: FakeAccount,
    configured_data_dir: Path,
    year: object,
    day: object,
) -> None:
    """Show that an invalid date is refused before anything exists."""
    # Arrange
    before = sorted(configured_data_dir.rglob("*"))

    # Act / Assert
    with pytest.raises(InvalidPuzzleDateError):
        build_puzzle(account_a, year=year, day=day)

    assert sorted(configured_data_dir.rglob("*")) == before
    assert not (configured_data_dir / account_a.account_id).exists()


@pytest.mark.unit
@pytest.mark.skipif(os.geteuid() == 0, reason="root ignores folder permissions")
def test_an_uncreatable_year_folder_names_the_folder_and_leaves_nothing(
    build_puzzle: Callable[..., CachedPuzzle],
    account_a: FakeAccount,
    configured_data_dir: Path,
) -> None:
    """Show that an uncreatable year folder names the folder and leaves nothing."""
    # Arrange
    account_folder = configured_data_dir / account_a.account_id
    account_folder.mkdir()
    account_folder.chmod(0o500)

    # Act
    try:
        with pytest.raises(CacheDirectoryError) as raised:
            build_puzzle(account_a, year=2025, day=1)
    finally:
        account_folder.chmod(DIR_MODE)

    # Assert
    assert str(account_folder / "2025") in str(raised.value)
    assert list(account_folder.iterdir()) == []


@pytest.mark.unit
def test_damaged_private_files_are_removed_with_a_warning_naming_only_the_file(
    build_puzzle: Callable[..., CachedPuzzle],
    account_a: FakeAccount,
    configured_data_dir: Path,
    caplog: pytest.LogCaptureFixture,
) -> None:
    """Show that damaged private files are removed with a warning naming the file."""
    # Arrange
    folder = configured_data_dir / account_a.account_id / "2025"
    folder.mkdir(parents=True)
    empty = folder / "2025_01_input.txt"
    empty.write_text("", encoding="utf-8")
    binary = folder / "2025_01a_answer.txt"
    binary.write_bytes(b"\xff\xfe secret-looking \x80")
    sound = folder / "2025_01b_answer.txt"
    sound.write_text("kept", encoding="utf-8")
    other_day = folder / "2025_02_input.txt"
    other_day.write_text("", encoding="utf-8")

    # Act
    with caplog.at_level(logging.WARNING):
        build_puzzle(account_a, year=2025, day=1)

    # Assert
    assert not empty.exists()
    assert not binary.exists()
    assert sound.read_text(encoding="utf-8") == "kept"
    assert other_day.exists()  # another puzzle's file is never touched
    warnings = [record.getMessage() for record in caplog.records]
    assert any("2025_01_input.txt" in message for message in warnings)
    assert any("2025_01a_answer.txt" in message for message in warnings)
    assert not any("secret-looking" in message for message in warnings)


@pytest.mark.unit
def test_files_in_the_old_flat_layout_are_never_read_moved_or_deleted(
    build_puzzle: Callable[..., CachedPuzzle],
    account_a: FakeAccount,
    configured_data_dir: Path,
) -> None:
    """Show that files in the old flat layout are never read moved or deleted."""
    # Arrange
    account_folder = configured_data_dir / account_a.account_id
    account_folder.mkdir()
    flat = {
        "2025_01_input.txt": b"",  # would be removed if it were looked at
        "2025_01a_answer.txt": b"\xff\xfe",
        "2025_01_prose.1.html": b"old page",
    }
    for name, content in flat.items():
        (account_folder / name).write_bytes(content)

    # Act
    puzzle = build_puzzle(account_a, year=2025, day=1)

    # Assert
    for name, content in flat.items():
        assert (account_folder / name).read_bytes() == content
    assert puzzle.input_data_path.parent == account_folder / "2025"
    assert not puzzle.input_data_path.exists()


@pytest.mark.unit
def test_a_token_never_appears_in_a_path_or_a_log_record(
    build_puzzle: Callable[..., CachedPuzzle],
    account_a: FakeAccount,
    configured_data_dir: Path,
    caplog: pytest.LogCaptureFixture,
) -> None:
    """Show that a token never appears in a path or a log record."""
    # Act
    with caplog.at_level(logging.DEBUG):
        puzzle = build_puzzle(account_a)

    # Assert
    paths = [str(getattr(puzzle, name)) for name in (*PRIVATE_NAMES, "prose0_path")]
    paths += [str(path) for path in configured_data_dir.rglob("*")]
    assert not any(account_a.token in path for path in paths)
    assert not any(account_a.token in record.getMessage() for record in caplog.records)


@pytest.mark.unit
@pytest.mark.skipif(os.geteuid() == 0, reason="root ignores file permissions")
def test_an_unreadable_private_file_is_left_alone(
    build_puzzle: Callable[..., CachedPuzzle],
    account_a: FakeAccount,
    configured_data_dir: Path,
) -> None:
    """Show that an unreadable private file is left alone."""
    # Arrange
    folder = configured_data_dir / account_a.account_id / "2025"
    folder.mkdir(parents=True)
    locked = folder / "2025_01_input.txt"
    locked.write_text("data", encoding="utf-8")
    locked.chmod(0)

    # Act
    try:
        build_puzzle(account_a, year=2025, day=1)
    finally:
        locked.chmod(0o600)

    # Assert
    assert locked.read_text(encoding="utf-8") == "data"


@pytest.mark.unit
def test_building_a_puzzle_with_no_data_folder_raises_before_anything_exists(
    build_puzzle: Callable[..., CachedPuzzle],
    account_a: FakeAccount,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Show that a missing data folder stops the build before any file exists."""
    # Arrange
    monkeypatch.setattr(paths, "_CONFIGURED", None)
    monkeypatch.delenv(paths.ENV_FRAMEWORK_DATA_DIR, raising=False)
    monkeypatch.setattr(paths, "find_checkout_root", lambda _start=None: None)
    root = tmp_path / "cache"

    # Act / Assert
    with pytest.raises(DataFolderNotFoundError):
        build_puzzle(account_a, root=root)

    assert not root.exists()
