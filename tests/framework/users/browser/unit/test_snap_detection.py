"""Unit tests for spotting a snap-confined geckodriver and building the request."""

from pathlib import Path

import pytest

from framework.users.browser import (
    driver_manager_arguments,
    is_snap_executable,
    snap_driver_in_path,
)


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
def test_the_driver_on_the_path_decides_whether_a_regular_one_is_needed(
    tmp_path: Path, files
) -> None:
    snap_root = tmp_path / "snap"
    target = files.binary(snap_root / "geckodriver")
    snap_link = files.link(tmp_path / "bin" / "geckodriver", target=target)
    regular = files.binary(tmp_path / "other" / "geckodriver")
    snapd = tmp_path / "snapd"

    assert snap_driver_in_path(
        which=lambda _name: str(snap_link), snap_root=snap_root, snapd=snapd
    )
    assert not snap_driver_in_path(
        which=lambda _name: str(regular), snap_root=snap_root, snapd=snapd
    )
    assert not snap_driver_in_path(
        which=lambda _name: None, snap_root=snap_root, snapd=snapd
    )


@pytest.mark.unit
def test_the_manager_request_skips_the_path_driver_and_names_the_browser() -> None:
    arguments = driver_manager_arguments(firefox=Path("/real/firefox"))

    assert arguments == [
        "--browser",
        "firefox",
        "--driver",
        "geckodriver",
        "--skip-driver-in-path",
        "--avoid-browser-download",
        "--avoid-stats",
        "--browser-path",
        "/real/firefox",
    ]


@pytest.mark.unit
def test_the_manager_request_omits_the_browser_path_when_unknown() -> None:
    arguments = driver_manager_arguments(firefox=None)

    assert "--skip-driver-in-path" in arguments
    assert "--browser-path" not in arguments
