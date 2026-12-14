"""Unit tests for ``ensure_private_tree``: every level owner-only (FR-015)."""

from __future__ import annotations

# Standard libraries
import stat
from typing import TYPE_CHECKING

# Third-party packages
import pytest

# Local application
from aoc_framework.private_files import ensure_private_tree

if TYPE_CHECKING:
    from pathlib import Path

DIR_MODE = 0o700


def mode_of(path: Path) -> int:
    """Return the permission bits of ``path``."""
    return stat.S_IMODE(path.stat().st_mode)


@pytest.mark.unit
def test_every_new_level_below_the_root_is_owner_only(tmp_path: Path) -> None:
    """Show that every new level below the root is created owner-only."""
    # Arrange
    target = tmp_path / "prose" / "2016"

    # Act
    result = ensure_private_tree(root=tmp_path, path=target)

    # Assert
    assert result == target
    assert mode_of(tmp_path / "prose") == DIR_MODE
    assert mode_of(target) == DIR_MODE


@pytest.mark.unit
def test_an_existing_looser_level_is_tightened_but_the_root_is_left_alone(
    tmp_path: Path,
) -> None:
    """Show that a looser level is tightened but the root is left alone."""
    # Arrange
    tmp_path.chmod(0o755)
    (tmp_path / "prose").mkdir(mode=0o755)
    (tmp_path / "prose").chmod(0o755)

    # Act
    ensure_private_tree(root=tmp_path, path=tmp_path / "prose" / "2016")

    # Assert
    assert mode_of(tmp_path / "prose") == DIR_MODE
    assert mode_of(tmp_path) == 0o755


@pytest.mark.unit
def test_the_root_itself_is_accepted(tmp_path: Path) -> None:
    """Show that the root itself is accepted as the target."""
    # Act / Assert
    assert ensure_private_tree(root=tmp_path, path=tmp_path) == tmp_path


@pytest.mark.unit
def test_a_path_outside_the_root_is_refused_and_nothing_is_created(
    tmp_path: Path,
) -> None:
    """Show that a path outside the root is refused and nothing is created."""
    # Arrange
    root = tmp_path / "root"
    root.mkdir()

    # Act / Assert
    with pytest.raises(ValueError, match="not inside"):
        ensure_private_tree(root=root, path=tmp_path / "elsewhere" / "x")

    assert not (tmp_path / "elsewhere").exists()
