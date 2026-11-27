"""Unit tests for locating ``aoc-data/`` and pointing aocd at it (FR-005, FR-017)."""

import logging
import os
import stat
import sys
from pathlib import Path

import aocd.cookies
import aocd.models
import aocd.runner
import pytest

from aoc_framework.users.paths import (
    configure_aocd,
    data_dir,
    ensure_private_dir,
    find_project_root,
    resolve_data_dir,
)
from aoc_framework.users.redaction import TOKEN_FILTER

REPO_ROOT = Path(__file__).resolve().parents[5]
PRIVATE_MODE = 0o700


def mode_of(path: Path) -> int:
    """Return the permission bits of ``path``."""
    return stat.S_IMODE(path.stat().st_mode)


@pytest.mark.unit
def test_find_project_root_returns_the_nearest_directory_with_pyproject(
    tmp_path: Path,
) -> None:
    outer = tmp_path / "outer"
    inner = outer / "inner"
    (inner / "deep" / "er").mkdir(parents=True)
    (outer / "pyproject.toml").write_text("", encoding="utf-8")
    (inner / "pyproject.toml").write_text("", encoding="utf-8")

    assert find_project_root(start=inner / "deep" / "er") == inner
    assert find_project_root(start=outer) == outer


@pytest.mark.unit
def test_find_project_root_raises_when_there_is_no_pyproject(tmp_path: Path) -> None:
    start = tmp_path / "nothing" / "here"
    start.mkdir(parents=True)

    with pytest.raises(FileNotFoundError, match=r"pyproject\.toml"):
        find_project_root(start=start)


@pytest.mark.unit
def test_default_data_dir_is_aoc_data_in_the_project_root() -> None:
    assert resolve_data_dir() == REPO_ROOT / "aoc-data"


@pytest.mark.unit
def test_an_explicit_data_dir_wins(tmp_path: Path) -> None:
    assert resolve_data_dir(data_dir=tmp_path / "elsewhere") == tmp_path / "elsewhere"


@pytest.mark.unit
def test_ensure_private_dir_creates_an_owner_only_directory(tmp_path: Path) -> None:
    target = tmp_path / "parent" / "aoc-data"

    assert ensure_private_dir(path=target) == target
    assert target.is_dir()
    assert mode_of(target) == PRIVATE_MODE


@pytest.mark.unit
def test_ensure_private_dir_tightens_a_looser_existing_directory(
    tmp_path: Path,
) -> None:
    target = tmp_path / "aoc-data"
    target.mkdir()
    target.chmod(0o755)

    ensure_private_dir(path=target)

    assert mode_of(target) == PRIVATE_MODE


@pytest.mark.unit
def test_configure_aocd_creates_the_directory_and_sets_the_environment(
    tmp_path: Path,
) -> None:
    target = tmp_path / "aoc-data"

    assert configure_aocd(data_dir=target) == target
    assert mode_of(target) == PRIVATE_MODE
    assert os.environ["AOCD_DIR"] == str(target)
    assert os.environ["AOCD_CONFIG_DIR"] == str(target)


@pytest.mark.unit
def test_configure_aocd_without_create_does_not_make_the_directory(
    tmp_path: Path,
) -> None:
    target = tmp_path / "aoc-data"

    configure_aocd(data_dir=target, create=False)

    assert not target.exists()
    assert os.environ["AOCD_DIR"] == str(target)


@pytest.mark.unit
def test_configure_aocd_patches_every_imported_aocd_copy_of_the_constants(
    tmp_path: Path,
) -> None:
    configure_aocd(data_dir=tmp_path)

    assert tmp_path == aocd.models.AOCD_DATA_DIR
    assert tmp_path == aocd.models.AOCD_CONFIG_DIR
    assert tmp_path == aocd.cookies.AOCD_CONFIG_DIR
    assert tmp_path == aocd.runner.AOCD_CONFIG_DIR


@pytest.mark.unit
def test_configure_aocd_resets_aocds_user_id_memo(tmp_path: Path) -> None:
    setattr(aocd.models.User, "_token2id", {"stale": "github.old.9"})  # noqa: B010

    configure_aocd(data_dir=tmp_path)

    assert getattr(aocd.models.User, "_token2id") is None  # noqa: B009


@pytest.mark.unit
def test_configure_aocd_attaches_the_redaction_filter_once(tmp_path: Path) -> None:
    configure_aocd(data_dir=tmp_path)
    configure_aocd(data_dir=tmp_path)

    assert logging.getLogger("aocd.utils").filters.count(TOKEN_FILTER) == 1
    assert logging.getLogger("aocd").filters.count(TOKEN_FILTER) == 1


@pytest.mark.unit
def test_data_dir_follows_the_environment_variable(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("AOCD_DIR", str(tmp_path))
    assert data_dir() == tmp_path

    monkeypatch.delenv("AOCD_DIR")
    assert data_dir() == REPO_ROOT / "aoc-data"


@pytest.mark.unit
def test_configure_aocd_works_before_aocd_has_been_imported(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    for module_name in ("aocd.models", "aocd.cookies", "aocd.runner"):
        monkeypatch.delitem(sys.modules, module_name)

    assert configure_aocd(data_dir=tmp_path) == tmp_path
    assert os.environ["AOCD_DIR"] == str(tmp_path)
    assert os.environ["AOCD_CONFIG_DIR"] == str(tmp_path)
