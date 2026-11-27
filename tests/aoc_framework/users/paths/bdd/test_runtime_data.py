"""BDD: runtime data lives in the private, ignored aoc-data folder (FR-005, FR-017)."""

import os
import stat
from pathlib import Path

import pytest
from pytest_bdd import given, scenarios, then, when

from aoc_framework.users.paths import configure_aocd, resolve_data_dir

pytestmark = pytest.mark.bdd

scenarios("features/runtime_data.feature")

REPO_ROOT = Path(__file__).resolve().parents[5]


@given("a data folder that does not exist yet", target_fixture="folder")
def a_data_folder_that_does_not_exist_yet(tmp_path):
    return tmp_path / "aoc-data"


@when("aocd is configured to use it")
def aocd_is_configured_to_use_it(folder) -> None:
    configure_aocd(data_dir=folder)


@when("aocd is configured to use it without creating it")
def aocd_is_configured_without_creating(folder) -> None:
    configure_aocd(data_dir=folder, create=False)


@when("the default data folder is resolved", target_fixture="resolved")
def the_default_data_folder_is_resolved():
    return resolve_data_dir()


@then("the folder exists and only its owner can enter it")
def the_folder_exists_and_is_private(folder) -> None:
    assert stat.S_IMODE(folder.stat().st_mode) == 0o700


@then("aocd keeps its data and settings there")
def aocd_keeps_its_data_there(folder) -> None:
    assert os.environ["AOCD_DIR"] == str(folder)
    assert os.environ["AOCD_CONFIG_DIR"] == str(folder)


@then("the folder still does not exist")
def the_folder_still_does_not_exist(folder) -> None:
    assert not folder.exists()


@then("it is the aoc-data folder in the project root")
def it_is_the_project_aoc_data_folder(resolved) -> None:
    assert resolved == REPO_ROOT / "aoc-data"


@then("git is told to ignore the aoc-data folder")
def git_ignores_the_aoc_data_folder() -> None:
    lines = (REPO_ROOT / ".gitignore").read_text(encoding="utf-8").splitlines()
    assert "/aoc-data/" in lines
