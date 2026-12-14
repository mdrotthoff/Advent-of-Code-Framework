"""Unit tests: the Firefox command line and where the throwaway profile lives."""

from __future__ import annotations

# Standard libraries
from typing import TYPE_CHECKING

# Third-party packages
import pytest

# Local application
from aoc_framework.users.plain_browser import build_command, choose_profile_parent

if TYPE_CHECKING:
    from pathlib import Path

    from tests.support.file_maker import FileMaker

AUTOMATION_FLAGS = (
    "--marionette",
    "-marionette",
    "--remote-debugging-port",
    "--remote-allow-origins",
    "--headless",
    "-headless",
    "-P",
    "--new-instance",
    "--setpref",
)


@pytest.mark.unit
def test_the_command_is_exactly_the_plain_form(tmp_path: Path) -> None:
    """Show that the command is exactly the plain form."""
    # Act
    command = build_command(
        firefox="firefox", profile=tmp_path, url="https://example.invalid/login"
    )

    # Assert
    assert command == [
        "firefox",
        "--no-remote",
        "--profile",
        str(tmp_path),
        "https://example.invalid/login",
    ]


@pytest.mark.unit
def test_no_automation_flag_is_ever_passed(tmp_path: Path) -> None:
    """Show that no automation flag is ever passed."""
    # Act
    command = build_command(firefox="firefox", profile=tmp_path, url="u")

    # Assert
    assert not set(AUTOMATION_FLAGS) & set(command)


@pytest.mark.unit
def test_a_snap_firefox_gets_its_profile_under_the_snap_common_folder(
    tmp_path: Path, files: FileMaker
) -> None:
    """Show that a snap firefox gets its profile under the snap common folder."""
    # Arrange
    snap_root = tmp_path / "snap"
    firefox = files.binary(snap_root / "firefox" / "current" / "firefox")
    home = tmp_path / "home"

    # Act
    parent = choose_profile_parent(firefox=firefox, home=home, snap_root=snap_root)

    # Assert
    assert parent == home / "snap" / "firefox" / "common"


@pytest.mark.unit
def test_another_firefox_uses_the_default_temporary_folder(
    tmp_path: Path, files: FileMaker
) -> None:
    """Show that another firefox uses the default temporary folder."""
    # Arrange
    firefox = files.binary(tmp_path / "bin" / "firefox")

    # Act
    parent = choose_profile_parent(
        firefox=firefox, home=tmp_path / "home", snap_root=tmp_path / "snap"
    )

    # Assert
    assert parent is None


@pytest.mark.unit
def test_a_launcher_script_for_the_snap_gets_the_snap_common_folder(
    tmp_path: Path, files: FileMaker
) -> None:
    """Show that a launcher script for the snap gets the snap common folder."""
    # The real layout: /usr/bin/firefox is a script outside the snap folder, and the
    # snap's own program exists (UAT-21 attempt 1: the profile landed in /tmp and
    # the confined Firefox exited at once).

    # Arrange
    launcher = files.script(tmp_path / "usr" / "bin" / "firefox")
    snap_binary = files.binary(tmp_path / "snap" / "firefox" / "current" / "firefox")

    # Act
    parent = choose_profile_parent(
        firefox=launcher,
        home=tmp_path / "home",
        snap_root=tmp_path / "other-snap-root",
        snap_binary=snap_binary,
    )

    # Assert
    assert parent == tmp_path / "home" / "snap" / "firefox" / "common"


@pytest.mark.unit
def test_a_launcher_script_without_a_snap_firefox_uses_the_temporary_folder(
    tmp_path: Path, files: FileMaker
) -> None:
    """Show that a launcher script without a snap firefox uses the temporary folder."""
    # Arrange
    launcher = files.script(tmp_path / "usr" / "bin" / "firefox")

    # Act
    parent = choose_profile_parent(
        firefox=launcher,
        home=tmp_path / "home",
        snap_root=tmp_path / "other-snap-root",
        snap_binary=tmp_path / "missing" / "firefox",
    )

    # Assert
    assert parent is None


@pytest.mark.unit
def test_an_ordinary_program_ignores_an_installed_snap(
    tmp_path: Path, files: FileMaker
) -> None:
    """Show that an ordinary program ignores an installed snap."""
    # Arrange
    program = files.binary(tmp_path / "usr" / "bin" / "firefox")
    snap_binary = files.binary(tmp_path / "snap" / "firefox" / "current" / "firefox")

    # Act
    parent = choose_profile_parent(
        firefox=program,
        home=tmp_path / "home",
        snap_root=tmp_path / "other-snap-root",
        snap_binary=snap_binary,
    )

    # Assert
    assert parent is None
