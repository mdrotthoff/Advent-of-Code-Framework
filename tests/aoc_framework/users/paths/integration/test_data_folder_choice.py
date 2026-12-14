"""Integration tests: the data folder is chosen by the real variable and real folders.

One of them proves, in a fresh process on a copy of the source with no project file,
that every public entry point that can reach aocd's folder stops with
``DataFolderNotFoundError`` when nothing is chosen, creates nothing, and never reaches
the network (FR-018, FR-019, SC-007).
"""

# Standard libraries
import json
import os
import shutil
import stat
import subprocess
import sys
import sysconfig
from pathlib import Path

# Third-party packages
import pytest

# Local application
from aoc_framework.users import (
    DataFolderNotFoundError,
    DataFolderRejectedError,
    list_users,
)
from aoc_framework.users.paths import data_dir

SOURCE = Path(__file__).resolve().parents[5] / "src" / "aoc_framework"
VARIABLE = "AOC_FRAMEWORK_DATA_DIR"
SCRIPT = """
import json
import socket

from aoc_framework.cache.puzzle import CachedPuzzle
from aoc_framework.users import (
    align_user_name, check_token, get_user, list_users, remove_user,
)


def blocked(*_args, **_kwargs):
    raise RuntimeError("the network is not allowed")


# Blocked only after the imports (ssl needs the real class while it loads).
socket.socket.connect = blocked
socket.create_connection = blocked
socket.getaddrinfo = blocked

calls = {
    "list_users": lambda: list_users(),
    "get_user": lambda: get_user(name="alex"),
    "check_token": lambda: check_token(name="alex"),
    "remove_user": lambda: remove_user(name="alex"),
    "align_user_name": lambda: align_user_name(name="alex"),
    "CachedPuzzle": lambda: CachedPuzzle(
        year=2025, day=1, user=None, layout=None
    ),
}
outcome = {}
for label, call in calls.items():
    try:
        call()
        outcome[label] = "no error"
    except Exception as error:
        outcome[label] = type(error).__name__
print(json.dumps(outcome))
"""


@pytest.mark.integration
def test_the_variable_chooses_a_real_folder_and_listing_creates_nothing(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Show that the variable chooses a real folder and listing creates nothing."""
    # Arrange
    target = tmp_path / "chosen"

    # Act
    monkeypatch.setenv(VARIABLE, str(target))

    # Assert
    assert data_dir() == target
    assert list_users() == []
    assert not target.exists()


@pytest.mark.integration
def test_a_variable_naming_a_foreign_folder_is_refused_and_nothing_changes(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Show that a variable naming a foreign folder is refused and nothing changes."""
    # Arrange
    (tmp_path / "holiday.txt").write_text("keep", encoding="utf-8")
    before = stat.S_IMODE(tmp_path.stat().st_mode)
    monkeypatch.setenv(VARIABLE, str(tmp_path))

    # Act / Assert
    with pytest.raises(DataFolderRejectedError, match=VARIABLE):
        list_users()

    assert stat.S_IMODE(tmp_path.stat().st_mode) == before
    assert [path.name for path in tmp_path.iterdir()] == ["holiday.txt"]


@pytest.mark.integration
def test_a_settings_file_made_by_the_framework_marks_a_data_folder(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Show that a settings file made by the framework marks a data folder."""
    # Arrange
    (tmp_path / "config.json").write_text(json.dumps({"request_gap": 2}), "utf-8")

    # Act
    monkeypatch.setenv(VARIABLE, str(tmp_path))

    # Assert
    assert data_dir() == tmp_path
    assert list_users() == []


@pytest.mark.integration
def test_with_nothing_chosen_every_entry_point_stops_and_creates_nothing(
    tmp_path: Path,
) -> None:
    """Show that with nothing chosen every entry point stops and creates nothing."""
    # Arrange
    copy = tmp_path / "copy"
    shutil.copytree(
        SOURCE, copy / "aoc_framework", ignore=shutil.ignore_patterns("__pycache__")
    )
    home = tmp_path / "home"
    home.mkdir()
    work = tmp_path / "work"
    work.mkdir()
    paths = sysconfig.get_paths()
    environment = {
        "PATH": os.environ["PATH"],
        "HOME": str(home),
        "PYTHONPATH": os.pathsep.join(
            dict.fromkeys([str(copy), paths["purelib"], paths["platlib"]])
        ),
        "PYTHONDONTWRITEBYTECODE": "1",
    }

    # Act
    completed = subprocess.run(  # noqa: S603  # fixed script run with our own interpreter
        [sys.executable, "-S", "-c", SCRIPT],
        env=environment,
        cwd=work,
        capture_output=True,
        text=True,
        check=False,
    )

    # Assert
    assert completed.returncode == 0, completed.stderr
    outcome = json.loads(completed.stdout)
    assert set(outcome.values()) == {DataFolderNotFoundError.__name__}
    assert list(home.rglob("*")) == []  # nothing under ~/.config/aocd or anywhere
    assert list(work.iterdir()) == []
