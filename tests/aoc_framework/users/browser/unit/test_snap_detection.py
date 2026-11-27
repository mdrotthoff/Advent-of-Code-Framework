"""Unit tests for spotting a snap program and a launcher script."""

from typing import TYPE_CHECKING

import pytest

from aoc_framework.users.browser import is_launcher_script, is_snap_executable

if TYPE_CHECKING:
    from pathlib import Path


@pytest.mark.unit
def test_a_link_into_the_snap_folder_is_a_snap_executable(
    tmp_path: Path, files
) -> None:
    snap_root = tmp_path / "snap"
    target = files.binary(snap_root / "firefox" / "current" / "geckodriver")
    link = files.link(tmp_path / "bin" / "geckodriver", target=target)

    assert is_snap_executable(path=link, snap_root=snap_root, snapd=tmp_path / "x")


@pytest.mark.unit
def test_a_link_to_the_snap_launcher_is_a_snap_executable(
    tmp_path: Path, files
) -> None:
    snapd = files.binary(tmp_path / "usr" / "lib" / "snapd" / "snapd")
    link = files.link(tmp_path / "snap" / "bin" / "geckodriver", target=snapd)

    assert is_snap_executable(path=link, snap_root=tmp_path / "other", snapd=snapd)


@pytest.mark.unit
def test_an_ordinary_program_is_not_a_snap_executable(tmp_path: Path, files) -> None:
    program = files.binary(tmp_path / "bin" / "geckodriver")

    assert not is_snap_executable(
        path=program, snap_root=tmp_path / "snap", snapd=tmp_path / "snapd"
    )


@pytest.mark.unit
def test_a_shell_script_is_a_launcher_script(tmp_path: Path, files) -> None:
    assert is_launcher_script(path=files.script(tmp_path / "firefox"))


@pytest.mark.unit
def test_a_program_is_not_a_launcher_script(tmp_path: Path, files) -> None:
    assert not is_launcher_script(path=files.binary(tmp_path / "firefox"))


@pytest.mark.unit
def test_a_missing_file_is_not_a_launcher_script(tmp_path: Path) -> None:
    assert not is_launcher_script(path=tmp_path / "missing")
