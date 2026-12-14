"""Integration tests (the spike): the real aocd follows ``configure_aocd`` (FR-017)."""

from __future__ import annotations

# Standard libraries
import json
from typing import TYPE_CHECKING

# Third-party packages
import aocd.cookies
import aocd.runner
import pytest
from aocd.models import Puzzle, User

# Local application
from aoc_framework.users.paths import configure_aocd, data_dir

if TYPE_CHECKING:
    from pathlib import Path

TOKEN = "tok-not-a-real-token"  # made-up value
FIRST_OWNER = "github.alex.1"
SECOND_OWNER = "google.sam.2"


def write_memo(*, directory: Path, owner: str) -> None:
    """Write aocd's token-to-account memo file into ``directory``."""
    directory.mkdir(parents=True, exist_ok=True)
    (directory / "token2id.json").write_text(
        json.dumps({TOKEN: owner}), encoding="utf-8"
    )


@pytest.mark.integration
def test_the_real_aocd_reads_and_writes_inside_the_configured_directory(
    tmp_path: Path,
) -> None:
    """Show that the real aocd reads and writes inside the configured directory."""
    # Arrange
    write_memo(directory=tmp_path, owner=FIRST_OWNER)
    configure_aocd(data_dir=tmp_path)

    user = User(TOKEN)

    # Act
    puzzle = Puzzle(2025, 1, user=user)

    # Assert
    assert user.id == FIRST_OWNER
    assert puzzle.input_data_path == tmp_path / FIRST_OWNER / "2025_01_input.txt"
    assert puzzle.prose0_path.is_relative_to(tmp_path)
    assert puzzle.prose1_path.is_relative_to(tmp_path)
    assert tmp_path == aocd.cookies.AOCD_CONFIG_DIR
    assert tmp_path == aocd.runner.AOCD_CONFIG_DIR
    assert sorted(path.name for path in tmp_path.iterdir()) == ["token2id.json"]


@pytest.mark.integration
def test_a_changed_variable_redirects_aocd_again(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Show that a changed variable redirects aocd again."""
    # A second explicit configure_aocd is refused; the variable is what may change.

    # Arrange
    first = tmp_path / "first"
    second = tmp_path / "second"
    write_memo(directory=first, owner=FIRST_OWNER)
    write_memo(directory=second, owner=SECOND_OWNER)

    monkeypatch.setenv("AOC_FRAMEWORK_DATA_DIR", str(first))

    # Act
    data_dir()

    # Assert
    assert User(TOKEN).id == FIRST_OWNER

    monkeypatch.setenv("AOC_FRAMEWORK_DATA_DIR", str(second))
    data_dir()
    puzzle = Puzzle(2025, 2, user=User(TOKEN))

    assert puzzle.user.id == SECOND_OWNER
    assert puzzle.input_data_path == second / SECOND_OWNER / "2025_02_input.txt"
    assert second == aocd.cookies.AOCD_CONFIG_DIR
    assert second == aocd.runner.AOCD_CONFIG_DIR
