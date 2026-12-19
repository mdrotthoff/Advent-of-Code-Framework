"""Unit tests: the dry run, the report text and the names of the backups."""

from __future__ import annotations

# Standard libraries
import datetime as dt
import logging
from typing import TYPE_CHECKING

# Third-party packages
import pytest

# Local application
from aoc_framework.site import repair, settings
from aoc_framework.site.repair import RepairReport, repair_settings
from aoc_framework.users.errors import LockTimeoutError
from aoc_framework.users.store import LOCK_FILENAME, LockSettings, exclusive_lock

if TYPE_CHECKING:
    from pathlib import Path

    from time_machine import TimeMachineFixture

NOW = dt.datetime(2026, 11, 28, 12, 34, 56, tzinfo=dt.UTC)
STAMP = "20261128T123456Z"
# made-up values that must never show up in a report, a log line or an error text
LEAKS = ("-987654.321", "leak-gap-4711", "leak@@example", "zz-unknown-value")
DAMAGED = b"{broken"


@pytest.fixture
def folder(configured_data_dir: Path) -> Path:
    """Return the configured, empty data folder."""
    return configured_data_dir


def names(folder: Path) -> list[str]:
    """Return the sorted names of everything in the folder."""
    return sorted(path.name for path in folder.iterdir())


@pytest.mark.unit
def test_a_dry_run_writes_nothing_and_reports_what_would_happen(folder: Path) -> None:
    """Show that a dry run writes nothing and reports what would happen."""
    # Arrange
    (folder / "config.json").write_bytes(DAMAGED)

    # Act
    report = repair_settings(dry_run=True)

    # Assert
    assert report.dry_run is True
    assert [action.kind for action in report.actions] == ["backed_up", "replaced"]
    assert names(folder) == ["config.json"]
    assert (folder / "config.json").read_bytes() == DAMAGED


@pytest.mark.unit
def test_a_dry_run_reports_the_same_actions_as_the_repair(folder: Path) -> None:
    """Show that a dry run reports the same actions as the repair."""
    # Arrange
    (folder / "config.json").write_text('{"request_gap": -1}', encoding="utf-8")

    planned = repair_settings(dry_run=True)

    # Act
    done = repair_settings(dry_run=False)

    # Assert
    assert planned.actions == done.actions
    assert (planned.dry_run, done.dry_run) == (True, False)


@pytest.mark.unit
def test_a_dry_run_names_the_backup_the_repair_would_use(
    folder: Path, time_machine: TimeMachineFixture
) -> None:
    """Show that a dry run names the backup the repair would use."""
    # Arrange
    time_machine.move_to(NOW, tick=False)
    (folder / "config.json").write_bytes(DAMAGED)

    planned = repair_settings(dry_run=True)

    # Act
    done = repair_settings(dry_run=False)

    # Assert
    assert planned.actions[0].subject == f"config.json.damaged-{STAMP}"
    assert done.actions == planned.actions


@pytest.mark.unit
def test_a_dry_run_creates_no_folder_and_no_lock_file(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Show that a dry run creates no folder and no lock file."""
    # Arrange
    missing = tmp_path / "not-yet"
    monkeypatch.setenv("AOC_FRAMEWORK_DATA_DIR", str(missing))

    # Act
    report = repair_settings(dry_run=True)

    # Assert
    assert [(a.kind, a.subject) for a in report.actions] == [("created", "config.json")]
    assert not missing.exists()
    assert list(tmp_path.iterdir()) == []


@pytest.mark.unit
def test_a_dry_run_takes_no_lock_and_makes_no_lock_file(folder: Path) -> None:
    """Show that a dry run takes no lock and makes no lock file."""
    # Act
    repair_settings(dry_run=True)

    # Assert
    assert LOCK_FILENAME not in names(folder)


@pytest.mark.unit
def test_a_dry_run_works_on_a_folder_it_cannot_lock(
    folder: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Show that a dry run works on a folder it cannot lock."""
    # Arrange
    monkeypatch.setattr(
        settings, "LOCK_SETTINGS", LockSettings(timeout=0.05, poll_interval=0.01)
    )

    # Act
    with exclusive_lock(path=folder / LOCK_FILENAME, settings=settings.LOCK_SETTINGS):
        report = repair_settings(dry_run=True)

    # Assert
    assert report.actions
    assert report.dry_run is True


@pytest.mark.unit
def test_a_repair_that_cannot_get_the_lock_changes_nothing(
    folder: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Show that a repair that cannot get the lock changes nothing."""
    # Arrange
    (folder / "config.json").write_bytes(DAMAGED)
    monkeypatch.setattr(
        settings, "LOCK_SETTINGS", LockSettings(timeout=0.05, poll_interval=0.01)
    )
    held = exclusive_lock(path=folder / LOCK_FILENAME, settings=settings.LOCK_SETTINGS)

    # Act / Assert
    with held, pytest.raises(LockTimeoutError):
        repair_settings(dry_run=False)

    assert (folder / "config.json").read_bytes() == DAMAGED
    assert names(folder) == [LOCK_FILENAME, "config.json"]


@pytest.mark.unit
def test_a_dry_run_does_not_reload_and_a_repair_does(
    folder: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Show that a dry run does not reload and a repair does."""
    # Arrange
    calls: list[str] = []
    monkeypatch.setattr(settings, "reload_settings", lambda: calls.append("reload"))
    (folder / "config.json").write_bytes(DAMAGED)

    # Act
    repair_settings(dry_run=True)

    # Assert
    assert calls == []

    repair_settings(dry_run=False)
    assert calls == ["reload"]

    repair_settings(dry_run=False)  # nothing changed, so nothing to reload
    assert calls == ["reload"]


@pytest.mark.unit
def test_the_report_log_and_errors_never_hold_a_value(
    folder: Path, caplog: pytest.LogCaptureFixture
) -> None:
    """Show that the report log and errors never hold a value."""
    # Arrange
    text = (
        '{"request_gap": -987654.321, "default_wait_limit": "leak-gap-4711", '
        '"contact_email": "leak@@example", "other": "zz-unknown-value"}'
    )
    (folder / "config.json").write_text(text, encoding="utf-8")
    caplog.set_level(logging.DEBUG)

    # Act
    planned = repair_settings(dry_run=True)
    done = repair_settings(dry_run=False)

    # Assert
    shown = [repr(planned), str(planned), repr(done), str(done), caplog.text]
    shown += [repr(action) for action in (*planned.actions, *done.actions)]
    for leak in LEAKS:
        assert all(leak not in item for item in shown), leak
    assert done.actions


@pytest.mark.unit
def test_the_lock_error_text_holds_no_value(
    folder: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Show that the lock error text holds no value."""
    # Arrange
    (folder / "config.json").write_text(
        '{"request_gap": -987654.321}', encoding="utf-8"
    )
    monkeypatch.setattr(
        settings, "LOCK_SETTINGS", LockSettings(timeout=0.05, poll_interval=0.01)
    )
    held = exclusive_lock(path=folder / LOCK_FILENAME, settings=settings.LOCK_SETTINGS)

    # Act / Assert
    with held, pytest.raises(LockTimeoutError) as caught:
        repair_settings(dry_run=False)

    assert "987654" not in str(caught.value)


@pytest.mark.unit
def test_a_backup_is_named_with_the_utc_time(
    folder: Path, time_machine: TimeMachineFixture
) -> None:
    """Show that a backup is named with the utc time."""
    # Arrange
    time_machine.move_to(NOW, tick=False)
    (folder / "config.json").write_bytes(DAMAGED)

    # Act
    repair_settings(dry_run=False)

    # Assert
    assert (folder / f"config.json.damaged-{STAMP}").read_bytes() == DAMAGED


@pytest.mark.unit
def test_a_taken_backup_name_gets_a_number_and_is_never_overwritten(
    folder: Path, time_machine: TimeMachineFixture
) -> None:
    """Show that a taken backup name gets a number and is never overwritten."""
    # Arrange
    time_machine.move_to(NOW, tick=False)
    first = folder / f"config.json.damaged-{STAMP}"
    first.write_bytes(b"older backup")

    # Act / Assert
    for number, content in ((2, b"{one"), (3, b"{two")):
        (folder / "config.json").write_bytes(content)
        report = repair_settings(dry_run=False)
        assert report.actions[0].subject == f"config.json.damaged-{STAMP}-{number}"
        assert (
            folder / f"config.json.damaged-{STAMP}-{number}"
        ).read_bytes() == content
    assert first.read_bytes() == b"older backup"


@pytest.mark.unit
def test_the_repair_module_is_the_one_that_holds_the_names() -> None:
    """Show that the repair module is the one that holds the names."""
    # Act / Assert
    assert repair.repair_settings is repair_settings
    assert RepairReport.__module__ == "aoc_framework.site.repair"


@pytest.mark.unit
def test_a_repair_logs_one_info_record_naming_the_actions_and_a_dry_run_logs_none(
    folder: Path, caplog: pytest.LogCaptureFixture
) -> None:
    """Show that a repair logs one INFO record and a dry run or a good file none."""
    # Arrange
    (folder / "config.json").write_bytes(DAMAGED)
    caplog.set_level(logging.INFO, logger=repair.logger.name)

    # Act
    repair_settings(dry_run=True)
    after_dry_run = list(caplog.records)
    report = repair_settings(dry_run=False)
    after_repair = list(caplog.records)
    repair_settings(dry_run=False)  # now a good file

    # Assert
    shown = ", ".join(f"{action.kind} {action.subject}" for action in report.actions)
    assert after_dry_run == []
    assert [(r.levelno, r.getMessage()) for r in after_repair] == [
        (logging.INFO, f"repaired config.json: {shown}")
    ]
    assert len(caplog.records) == 1


@pytest.mark.unit
def test_a_folder_that_cannot_be_made_private_stops_the_repair_before_the_lock(
    folder: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Show that a failure to make the folder private reaches the caller."""
    # Arrange
    (folder / "config.json").write_bytes(DAMAGED)

    def refuse(**_kwargs: object) -> None:
        message = "read-only folder"
        raise OSError(message)

    monkeypatch.setattr(repair, "ensure_private_dir", refuse)

    # Act / Assert
    with pytest.raises(OSError, match="read-only folder"):
        repair_settings(dry_run=False)

    assert (folder / "config.json").read_bytes() == DAMAGED
    assert names(folder) == ["config.json"]


@pytest.mark.unit
def test_a_failed_directory_sync_of_the_backup_reaches_the_caller(
    folder: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Show that a failure to sync the backup's folder is raised, not hidden."""
    # Arrange
    (folder / "config.json").write_bytes(DAMAGED)

    def refuse(**_kwargs: object) -> None:
        message = "sync failed"
        raise OSError(message)

    monkeypatch.setattr(repair, "fsync_directory", refuse)

    # Act / Assert
    with pytest.raises(OSError, match="sync failed"):
        repair_settings(dry_run=False)


@pytest.mark.unit
def test_a_failed_reload_after_the_repair_reaches_the_caller(
    folder: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Show that a failure to reload the settings is raised after the repair."""
    # Arrange
    (folder / "config.json").write_bytes(DAMAGED)

    def refuse() -> None:
        message = "reload failed"
        raise RuntimeError(message)

    monkeypatch.setattr(settings, "reload_settings", refuse)

    # Act / Assert
    with pytest.raises(RuntimeError, match="reload failed"):
        repair_settings(dry_run=False)

    assert (folder / "config.json").read_bytes() != DAMAGED
