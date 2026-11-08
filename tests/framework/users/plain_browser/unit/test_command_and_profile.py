"""Unit tests: the Firefox command line and where the throwaway profile lives."""

from typing import TYPE_CHECKING

import pytest

from framework.users.plain_browser import build_command, choose_profile_parent

if TYPE_CHECKING:
    from pathlib import Path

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
def test_the_command_is_exactly_the_plain_form(tmp_path: Path):
    command = build_command(
        firefox="firefox", profile=tmp_path, url="https://example.invalid/login"
    )

    assert command == [
        "firefox",
        "--no-remote",
        "--profile",
        str(tmp_path),
        "https://example.invalid/login",
    ]


@pytest.mark.unit
def test_no_automation_flag_is_ever_passed(tmp_path: Path):
    command = build_command(firefox="firefox", profile=tmp_path, url="u")

    assert not set(AUTOMATION_FLAGS) & set(command)


@pytest.mark.unit
def test_a_snap_firefox_gets_its_profile_under_the_snap_common_folder(
    tmp_path: Path, files
):
    snap_root = tmp_path / "snap"
    firefox = files.binary(snap_root / "firefox" / "current" / "firefox")
    home = tmp_path / "home"

    parent = choose_profile_parent(firefox=firefox, home=home, snap_root=snap_root)

    assert parent == home / "snap" / "firefox" / "common"


@pytest.mark.unit
def test_another_firefox_uses_the_default_temporary_folder(tmp_path: Path, files):
    firefox = files.binary(tmp_path / "bin" / "firefox")

    parent = choose_profile_parent(
        firefox=firefox, home=tmp_path / "home", snap_root=tmp_path / "snap"
    )

    assert parent is None
