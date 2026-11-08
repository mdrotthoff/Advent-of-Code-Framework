"""Unit tests for choosing the real Firefox binary (issue #1)."""

from typing import TYPE_CHECKING

import pytest

from framework.users.browser import is_launcher_script, resolve_firefox_binary

if TYPE_CHECKING:
    from pathlib import Path


def which_returning(path: Path | None):
    """Return a ``which`` replacement that always answers ``path``."""
    return lambda _name: None if path is None else str(path)


@pytest.mark.unit
def test_a_launcher_script_is_recognised_by_its_header(tmp_path: Path, files) -> None:
    assert is_launcher_script(path=files.script(tmp_path / "firefox")) is True


@pytest.mark.unit
def test_a_real_program_is_not_a_launcher_script(tmp_path: Path, files) -> None:
    assert is_launcher_script(path=files.binary(tmp_path / "firefox")) is False


@pytest.mark.unit
def test_a_missing_or_unreadable_path_is_not_a_launcher_script(tmp_path: Path) -> None:
    assert is_launcher_script(path=tmp_path / "absent") is False
    assert is_launcher_script(path=tmp_path) is False  # a folder cannot be read


@pytest.mark.unit
def test_an_explicit_binary_always_wins(tmp_path: Path, files) -> None:
    chosen = tmp_path / "mine"
    script = files.script(tmp_path / "firefox")

    result = resolve_firefox_binary(
        binary=chosen, which=which_returning(script), snap_binary=tmp_path / "snap"
    )

    assert result == chosen


@pytest.mark.unit
def test_a_real_executable_on_the_path_is_used(tmp_path: Path, files) -> None:
    program = files.binary(tmp_path / "firefox")

    result = resolve_firefox_binary(
        binary=None, which=which_returning(program), snap_binary=tmp_path / "snap"
    )

    assert result == program


@pytest.mark.unit
def test_a_launcher_script_is_replaced_by_the_snap_binary(
    tmp_path: Path, files
) -> None:
    script = files.script(tmp_path / "firefox")
    snap_binary = files.binary(tmp_path / "snap" / "firefox")

    result = resolve_firefox_binary(
        binary=None, which=which_returning(script), snap_binary=snap_binary
    )

    assert result == snap_binary


@pytest.mark.unit
def test_a_launcher_script_without_a_snap_binary_leaves_the_choice_to_selenium(
    tmp_path: Path, files
) -> None:
    script = files.script(tmp_path / "firefox")

    result = resolve_firefox_binary(
        binary=None, which=which_returning(script), snap_binary=tmp_path / "absent"
    )

    assert result is None


@pytest.mark.unit
def test_no_firefox_on_the_path_uses_the_snap_binary_when_it_exists(
    tmp_path: Path, files
) -> None:
    snap_binary = files.binary(tmp_path / "snap" / "firefox")

    assert (
        resolve_firefox_binary(
            binary=None, which=which_returning(None), snap_binary=snap_binary
        )
        == snap_binary
    )
    assert (
        resolve_firefox_binary(
            binary=None, which=which_returning(None), snap_binary=tmp_path / "absent"
        )
        is None
    )
