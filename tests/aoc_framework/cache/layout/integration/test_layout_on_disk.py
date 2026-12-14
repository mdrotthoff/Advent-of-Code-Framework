"""Integration test: the layout holds on a real folder (FR-001 to FR-003)."""

# Standard libraries
import dataclasses
from pathlib import Path

# Third-party packages
import pytest

# Local application
from aoc_framework.cache.layout import CacheLayout
from aoc_framework.private_files import ensure_private_dir, write_private_atomic

PUZZLES = [(2015, 1), (2024, 25), (2025, 12)]


@pytest.mark.integration
def test_writing_at_every_path_makes_exactly_the_documented_tree(
    tmp_path: Path,
) -> None:
    """Show that writing at every path makes exactly the documented tree."""
    # Arrange
    root = tmp_path / "aoc-data"
    layout = CacheLayout(root=root, account_id="111")
    expected: set[Path] = set()

    # Act
    for year, day in PUZZLES:
        paths = layout.for_puzzle(year=year, day=day)
        ensure_private_dir(path=paths.year_dir)
        for field in dataclasses.fields(paths):
            path = getattr(paths, field.name)
            if field.name == "year_dir":
                continue
            write_private_atomic(path=path, text=field.name)
            expected.add(path.relative_to(root))

    # Assert
    written = {item.relative_to(root) for item in root.rglob("*") if item.is_file()}
    assert written == expected
    assert len(expected) == len(PUZZLES) * 9
    assert all(
        item.resolve().is_relative_to(root.resolve()) for item in root.rglob("*")
    )
    folders = {item.relative_to(root) for item in root.rglob("*") if item.is_dir()}
    assert folders == {
        Path("111"),
        Path("prose"),
        Path("examples"),
        *(Path("111") / str(year) for year, _ in PUZZLES),
        *(Path("prose") / str(year) for year, _ in PUZZLES),
        *(Path("examples") / str(year) for year, _ in PUZZLES),
    }
