"""Integration tests: modes, the lock, atomic writes, reloads and the folder choice."""

from __future__ import annotations

# Standard libraries
import json
import stat
import threading
from typing import TYPE_CHECKING

# Third-party packages
import pytest

# Local application
from aoc_framework.site import repair, settings
from aoc_framework.site.errors import SettingsFileDamagedError
from aoc_framework.site.repair import repair_settings
from aoc_framework.users.errors import DataFolderNotFoundError, DataFolderRejectedError
from aoc_framework.users.paths import configure_aocd

if TYPE_CHECKING:
    from pathlib import Path

VARIABLE = "AOC_FRAMEWORK_DATA_DIR"
DAMAGED_CONTENTS = [b"", b"[1, 2]", b"\xff\xfe\x00binary"]


def mode_of(path: Path) -> int:
    """Return the permission bits of ``path``."""
    return stat.S_IMODE(path.stat().st_mode)


def backups(folder: Path) -> list[Path]:
    """Return the backups of a damaged settings file."""
    return sorted(folder.glob("config.json.damaged-*"))


@pytest.mark.integration
def test_the_files_are_owner_only(configured_data_dir: Path) -> None:
    """Show that the files are owner only."""
    # Arrange
    (configured_data_dir / "config.json").write_bytes(b"{broken")
    (configured_data_dir / "config.json").chmod(0o644)

    # Act
    repair_settings(dry_run=False)

    # Assert
    assert mode_of(configured_data_dir / "config.json") == 0o600
    (backup,) = backups(configured_data_dir)
    assert mode_of(backup) == 0o600
    assert mode_of(configured_data_dir) == 0o700


@pytest.mark.integration
def test_a_missing_folder_is_created_owner_only(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Show that a missing folder is created owner only."""
    # Arrange
    folder = tmp_path / "fresh" / "data"
    monkeypatch.setenv(VARIABLE, str(folder))

    # Act
    report = repair_settings(dry_run=False)

    # Assert
    assert [action.kind for action in report.actions] == ["created"]
    assert mode_of(folder) == 0o700
    assert mode_of(folder / "config.json") == 0o600
    assert json.loads((folder / "config.json").read_text(encoding="utf-8"))


@pytest.mark.integration
def test_no_folder_to_choose_raises_and_creates_nothing(
    no_data_folder: None,  # noqa: ARG001  # the fixture hides every folder choice
    tmp_path: Path,
) -> None:
    """Show that no folder to choose raises and creates nothing."""
    # Act / Assert
    with pytest.raises(DataFolderNotFoundError):
        repair_settings(dry_run=False)

    assert list(tmp_path.iterdir()) == []


@pytest.mark.integration
def test_two_repairs_started_together_leave_one_file_and_every_backup(
    configured_data_dir: Path,
    fast_thread_switching: None,  # noqa: ARG001  # a fixture used for its effect
) -> None:
    """Show that two repairs started together leave one file and every backup."""
    # Arrange
    (configured_data_dir / "config.json").write_bytes(b"{broken")
    start = threading.Barrier(4)
    reports: list[repair.RepairReport] = []
    failures: list[BaseException] = []

    def run() -> None:
        try:
            start.wait()
            reports.append(repair_settings(dry_run=False))
        except BaseException as error:  # noqa: BLE001  # reported below
            failures.append(error)

    threads = [threading.Thread(target=run) for _ in range(4)]

    # Act
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()

    # Assert
    assert failures == []
    assert sum(1 for report in reports if report.changed) == 1
    (backup,) = backups(configured_data_dir)
    assert backup.read_bytes() == b"{broken"
    assert set(json.loads((configured_data_dir / "config.json").read_text())) == {
        "contact_email",
        "default_wait_limit",
        "request_gap",
    }


@pytest.mark.integration
def test_a_failure_while_writing_leaves_the_old_file(
    configured_data_dir: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Show that a failure while writing leaves the old file."""
    # Arrange
    path = configured_data_dir / "config.json"
    path.write_text('{"request_gap": -1}', encoding="utf-8")

    def broken(**_kwargs: object) -> int:
        message = "disk full"
        raise OSError(message)

    monkeypatch.setattr(repair, "write_private_atomic", broken)

    # Act / Assert
    with pytest.raises(OSError, match="disk full"):
        repair_settings(dry_run=False)

    assert path.read_text(encoding="utf-8") == '{"request_gap": -1}'
    assert [p.name for p in configured_data_dir.glob(".config.json.*")] == []


@pytest.mark.integration
def test_the_settings_of_the_process_are_reloaded_after_a_repair_only(
    configured_data_dir: Path,
) -> None:
    """Show that the settings of the process are reloaded after a repair only."""
    # Arrange
    path = configured_data_dir / "config.json"

    # Act
    path.write_text('{"request_gap": -1}', encoding="utf-8")

    # Assert
    assert settings.current_settings().request_gap == 2.0  # unusable: the default
    path.write_text('{"request_gap": 8, "default_wait_limit": 30}', encoding="utf-8")

    repair_settings(dry_run=True)
    assert settings.current_settings().request_gap == 2.0  # the cache is kept

    repair_settings(dry_run=False)  # adds the contact and reloads
    assert settings.current_settings().request_gap == 8
    assert settings.current_settings().default_wait_limit == 30


@pytest.mark.integration
@pytest.mark.parametrize("content", DAMAGED_CONTENTS)
def test_a_folder_chosen_by_the_variable_with_a_damaged_file_is_repaired(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, content: bytes
) -> None:
    """Show that a folder chosen by the variable with a damaged file is repaired."""
    # Arrange
    folder = tmp_path / "chosen"
    folder.mkdir(mode=0o700)
    (folder / "config.json").write_bytes(content)
    monkeypatch.setenv(VARIABLE, str(folder))

    # Act / Assert
    with pytest.raises(DataFolderRejectedError):
        settings.set_request_gap(seconds=1)

    report = repair_settings(dry_run=False)

    assert [a.kind for a in report.actions] == ["backed_up", "replaced"]
    (backup,) = backups(folder)
    assert backup.read_bytes() == content
    settings.set_request_gap(seconds=1)  # the folder is usable again


@pytest.mark.integration
def test_a_setter_on_a_damaged_folder_points_to_the_repair(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Show that a setter on a damaged folder points to the repair."""
    # Arrange
    folder = tmp_path / "chosen"
    folder.mkdir(mode=0o700)
    (folder / "config.json").write_bytes(b"[]")
    monkeypatch.setenv(VARIABLE, str(folder))

    # Act / Assert
    with pytest.raises(DataFolderRejectedError) as caught:
        settings.set_request_gap(seconds=1)

    assert "repair_settings" in str(caught.value)


@pytest.mark.integration
def test_a_configured_folder_damaged_afterwards_is_repaired(
    aoc_data_dir: Path,
) -> None:
    """Show that a configured folder damaged afterwards is repaired."""
    # Arrange
    configure_aocd(data_dir=aoc_data_dir)
    (aoc_data_dir / "config.json").write_bytes(b"{broken")

    # Act / Assert
    with pytest.raises(SettingsFileDamagedError, match="repair_settings"):
        settings.set_request_gap(seconds=1)

    report = repair_settings(dry_run=False)

    assert [a.kind for a in report.actions] == ["backed_up", "replaced"]
    settings.set_request_gap(seconds=1)


@pytest.mark.integration
def test_repair_mode_does_not_accept_a_folder_that_is_not_a_data_folder(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Show that repair mode does not accept a folder that is not a data folder."""
    # Arrange
    folder = tmp_path / "foreign"
    folder.mkdir(mode=0o700)
    (folder / "notes.txt").write_text("keep", encoding="utf-8")
    monkeypatch.setenv(VARIABLE, str(folder))

    # Act / Assert
    with pytest.raises(DataFolderRejectedError):
        repair_settings(dry_run=False)

    assert sorted(path.name for path in folder.iterdir()) == ["notes.txt"]
