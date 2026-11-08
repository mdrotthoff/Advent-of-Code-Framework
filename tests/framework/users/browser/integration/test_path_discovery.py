"""Integration tests: discovery through a real ``PATH`` with real files (issue #1)."""

import ast
from pathlib import Path

import pytest

from framework.users import browser


@pytest.mark.integration
def test_a_launcher_script_on_the_real_path_resolves_to_the_snap_binary(
    isolated_path: Path, tmp_path: Path, files
) -> None:
    files.script(isolated_path / "firefox")
    snap_binary = files.binary(tmp_path / "snap" / "firefox" / "firefox")

    assert (
        browser.resolve_firefox_binary(binary=None, snap_binary=snap_binary)
        == snap_binary
    )


@pytest.mark.integration
def test_a_real_firefox_on_the_real_path_is_used_as_found(
    isolated_path: Path, tmp_path: Path, files
) -> None:
    program = files.binary(isolated_path / "firefox")

    assert (
        browser.resolve_firefox_binary(binary=None, snap_binary=tmp_path / "absent")
        == program
    )


@pytest.mark.integration
def test_a_snap_geckodriver_on_the_real_path_is_detected(
    isolated_path: Path, tmp_path: Path, files
) -> None:
    snap_root = tmp_path / "snap"
    target = files.binary(snap_root / "firefox" / "geckodriver")
    files.link(isolated_path / "geckodriver", target=target)

    assert browser.snap_driver_in_path(snap_root=snap_root, snapd=tmp_path / "snapd")


@pytest.mark.integration
def test_a_regular_geckodriver_on_the_real_path_is_left_alone(
    isolated_path: Path, tmp_path: Path, files
) -> None:
    files.binary(isolated_path / "geckodriver")

    assert not browser.snap_driver_in_path(
        snap_root=tmp_path / "snap", snapd=tmp_path / "snapd"
    )


@pytest.mark.integration
def test_the_module_does_not_import_selenium() -> None:
    tree = ast.parse(Path(browser.__file__).read_text(encoding="utf-8"))
    imported: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            imported.update(alias.name for alias in node.names)
        elif isinstance(node, ast.ImportFrom):
            imported.add(node.module or "")

    assert not any(name.split(".")[0] == "selenium" for name in imported)
