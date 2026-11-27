"""BDD: the data folder is chosen by argument, variable or checkout (FR-018, FR-019)."""

import os
import stat
from pathlib import Path

import pytest
from pytest_bdd import given, scenarios, then, when

from aoc_framework.users.errors import DataFolderNotFoundError, DataFolderRejectedError
from aoc_framework.users.paths import configure_aocd, data_dir

pytestmark = pytest.mark.bdd

scenarios("features/data_folder_choice.feature")

REPO_ROOT = Path(__file__).resolve().parents[5]
VARIABLE = "AOC_FRAMEWORK_DATA_DIR"


@pytest.fixture
def state() -> dict:
    """Hold what the steps of one scenario produced."""
    return {}


@given("a data folder that does not exist yet", target_fixture="folder")
def a_data_folder_that_does_not_exist_yet(tmp_path):
    return tmp_path / "data"


@given("an existing folder with an unrelated file in it", target_fixture="folder")
def a_foreign_folder(tmp_path):
    folder = tmp_path / "foreign"
    folder.mkdir()
    (folder / "holiday.txt").write_text("keep", encoding="utf-8")
    return folder


@given("that folder was configured")
def that_folder_was_configured(folder) -> None:
    configure_aocd(data_dir=folder)


@when("the folder is passed to configure_aocd")
def pass_the_folder(folder, state) -> None:
    try:
        configure_aocd(data_dir=folder)
    except DataFolderRejectedError as error:
        state["error"] = error


@when("a different folder is passed to configure_aocd")
def pass_a_different_folder(folder, state) -> None:
    try:
        configure_aocd(data_dir=folder.parent / "other")
    except DataFolderRejectedError as error:
        state["error"] = error


@when("the variable AOC_FRAMEWORK_DATA_DIR names it")
def the_variable_names_it(folder, monkeypatch) -> None:
    monkeypatch.setenv(VARIABLE, str(folder))


@when("nothing is chosen in a checkout")
def nothing_chosen_in_a_checkout() -> None:
    assert VARIABLE not in os.environ


@when("nothing is chosen outside a checkout")
def nothing_chosen_outside_a_checkout(
    no_data_folder, state, tmp_path, monkeypatch
) -> None:
    monkeypatch.chdir(tmp_path)
    try:
        data_dir()
    except DataFolderNotFoundError as error:
        state["error"] = error


@then("the data folder is that folder")
def the_data_folder_is_that_folder(folder) -> None:
    assert data_dir() == folder


@then("the data folder is still the first one")
def the_data_folder_is_still_the_first(folder) -> None:
    assert data_dir() == folder


@then("the data folder is aoc-data in the project root")
def the_data_folder_is_aoc_data() -> None:
    assert data_dir() == REPO_ROOT / "aoc-data"


@then("the folder exists and only its owner can enter it")
def the_folder_is_private(folder) -> None:
    assert stat.S_IMODE(folder.stat().st_mode) == 0o700


@then("the folder still does not exist")
def the_folder_does_not_exist(folder) -> None:
    assert not folder.exists()


@then("the operation stops naming configure_aocd and the variable")
def the_operation_stops(state) -> None:
    assert "configure_aocd" in str(state["error"])
    assert VARIABLE in str(state["error"])


@then("nothing was created")
def nothing_was_created(tmp_path) -> None:
    assert list(tmp_path.iterdir()) == []


@then("it is refused as not a data folder")
def refused_as_foreign(state) -> None:
    assert "not empty and not a data folder" in str(state["error"])


@then("it is refused as different from the configured folder")
def refused_as_different(state) -> None:
    assert "different from the folder already configured" in str(state["error"])


@then("the folder and its file are unchanged")
def the_folder_is_unchanged(folder) -> None:
    assert [path.name for path in folder.iterdir()] == ["holiday.txt"]
    assert (folder / "holiday.txt").read_text(encoding="utf-8") == "keep"
