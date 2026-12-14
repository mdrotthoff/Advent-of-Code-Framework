"""Unit tests for the edges of the browser helpers (behavior file review)."""

from __future__ import annotations

# Standard libraries
from typing import TYPE_CHECKING

# Third-party packages
import pytest

# Local application
from aoc_framework.users import browser
from aoc_framework.users.browser import (
    BrowserGoneError,
    is_launcher_script,
    is_snap_executable,
)

if TYPE_CHECKING:
    from pathlib import Path

    from tests.support.file_maker import FileMaker


@pytest.mark.unit
def test_the_gone_error_keeps_its_message() -> None:
    """Show that the gone error keeps its message under the name message."""
    # Act
    error = BrowserGoneError(message="window closed")

    # Assert
    assert str(error) == "window closed"


@pytest.mark.unit
def test_a_file_that_cannot_be_read_is_not_a_launcher_script(tmp_path: Path) -> None:
    """Show that a path that exists but cannot be read is not a launcher script."""
    # Arrange
    unreadable = tmp_path / "folder-instead-of-file"
    unreadable.mkdir()

    # Act / Assert
    assert is_launcher_script(path=unreadable) is False


@pytest.mark.unit
@pytest.mark.parametrize("content", [b"", b"#"])
def test_a_file_shorter_than_the_header_is_not_a_launcher_script(
    tmp_path: Path, content: bytes
) -> None:
    """Show that a file shorter than the two header bytes is not a script."""
    # Arrange
    short = tmp_path / "short"
    short.write_bytes(content)

    # Act / Assert
    assert is_launcher_script(path=short) is False


@pytest.mark.unit
def test_the_snap_defaults_are_used_when_no_folders_are_given(
    tmp_path: Path, files: FileMaker, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Show that the module's snap folder and launcher are the defaults."""
    # Arrange
    snap_root = tmp_path / "snap"
    snapd = files.binary(tmp_path / "usr" / "lib" / "snapd" / "snapd")
    inside = files.binary(snap_root / "firefox" / "current" / "firefox")
    outside = files.binary(tmp_path / "bin" / "firefox")
    monkeypatch.setattr(browser, "SNAP_ROOT", snap_root)
    monkeypatch.setattr(browser, "SNAPD", snapd)

    # Act / Assert
    assert is_snap_executable(path=inside) is True
    assert is_snap_executable(path=snapd) is True
    assert is_snap_executable(path=outside) is False
