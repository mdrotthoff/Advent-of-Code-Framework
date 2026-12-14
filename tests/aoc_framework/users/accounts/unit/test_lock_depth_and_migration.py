"""Unit tests for the lock depth and the late migration of the combined file."""

from __future__ import annotations

# Standard libraries
import json
from typing import TYPE_CHECKING

# Third-party packages
import pytest

# Local application
from aoc_framework.users.accounts import FORMAT, AccountsFile

if TYPE_CHECKING:
    from pathlib import Path


def make_file(tmp_path: Path) -> AccountsFile:
    """Return an account file object over a temporary data folder."""
    return AccountsFile(directory=tmp_path / "aoc-data")


@pytest.mark.unit
@pytest.mark.parametrize("fails", [False, True])
def test_the_lock_depth_is_one_inside_the_block_and_zero_after_it(
    tmp_path: Path, *, fails: bool
) -> None:
    """Show that the lock depth is 1 inside the block and 0 after it, also on error."""
    # Arrange
    file = make_file(tmp_path)
    inside: list[int] = []

    # Act
    try:
        with file.locked():
            inside.append(file._held.depth)  # noqa: SLF001  # inspect the count
            if fails:
                message = "inside the block"
                raise RuntimeError(message)  # noqa: TRY301
    except RuntimeError:
        pass

    # Assert
    assert inside == [1]
    assert file._held.depth == 0  # noqa: SLF001


@pytest.mark.unit
def test_a_file_made_by_another_program_meanwhile_is_read_not_migrated(
    tmp_path: Path,
) -> None:
    """Show that an existing combined file is read and the old files are ignored."""
    # Arrange
    file = make_file(tmp_path)
    directory = file.directory
    directory.mkdir(parents=True)
    (directory / "tokens.json").write_text(json.dumps({"alex": "made-up-old"}))
    file.path.write_text(
        json.dumps({"format": FORMAT, "accounts": {"sam": {"token": "made-up-new"}}})
    )

    # Act
    entries = file._migrate()  # noqa: SLF001  # the branch is reached only in a race

    # Assert
    assert entries == {"sam": {"token": "made-up-new"}}
