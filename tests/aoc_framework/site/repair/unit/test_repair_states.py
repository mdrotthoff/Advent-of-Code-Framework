"""Unit tests: what ``repair_settings`` does for each starting state of the file."""

from __future__ import annotations

# Standard libraries
import json
import math
from typing import TYPE_CHECKING

# Third-party packages
import pytest

# Local application
from aoc_framework.site.identity import DEFAULT_CONTACT_EMAIL
from aoc_framework.site.repair import RepairAction, RepairReport, repair_settings

if TYPE_CHECKING:
    from pathlib import Path

DEFAULTS = {
    "contact_email": DEFAULT_CONTACT_EMAIL,
    "default_wait_limit": 120.0,
    "request_gap": 2.0,
}
KEYS = tuple(sorted(DEFAULTS))


def settings_path(folder: Path) -> Path:
    """Return the path of ``config.json`` in the data folder."""
    return folder / "config.json"


def stored(folder: Path) -> dict[str, object]:
    """Return the JSON object now in ``config.json``."""
    return json.loads(settings_path(folder).read_text(encoding="utf-8"))


def backups(folder: Path) -> list[Path]:
    """Return the backups of a damaged settings file, sorted."""
    return sorted(folder.glob("config.json.damaged-*"))


def kinds(report: RepairReport) -> list[tuple[str, str]]:
    """Return the actions of ``report`` as (kind, subject) pairs, in order."""
    return [(action.kind, action.subject) for action in report.actions]


@pytest.fixture
def folder(configured_data_dir: Path) -> Path:
    """Return the configured, empty data folder."""
    return configured_data_dir


@pytest.mark.unit
def test_a_missing_file_is_created_with_the_three_defaults(folder: Path) -> None:
    """Show that a missing file is created with the three defaults."""
    # Act
    report = repair_settings(dry_run=False)

    # Assert
    assert kinds(report) == [("created", "config.json")]
    assert report.dry_run is False
    assert report.changed is True
    assert stored(folder) == DEFAULTS
    assert backups(folder) == []


@pytest.mark.unit
@pytest.mark.parametrize(
    "content",
    [b"", b"   \n", b"\xff\xfe\x00binary", b"{not json", b"[1, 2, 3]", b'"text"', b"7"],
    ids=["empty", "blank", "binary", "invalid", "array", "string", "number"],
)
def test_a_damaged_file_is_backed_up_and_replaced(folder: Path, content: bytes) -> None:
    """Show that a damaged file is backed up and replaced."""
    # Arrange
    settings_path(folder).write_bytes(content)

    # Act
    report = repair_settings(dry_run=False)

    # Assert
    (backup,) = backups(folder)
    assert kinds(report) == [("backed_up", backup.name), ("replaced", "config.json")]
    assert backup.read_bytes() == content
    assert stored(folder) == DEFAULTS


@pytest.mark.unit
def test_an_incomplete_file_gets_only_the_missing_keys(folder: Path) -> None:
    """Show that an incomplete file gets only the missing keys."""
    # Arrange
    settings_path(folder).write_text('{"request_gap": 5}', encoding="utf-8")

    # Act
    report = repair_settings(dry_run=False)

    # Assert
    assert kinds(report) == [
        ("added", "contact_email"),
        ("added", "default_wait_limit"),
    ]
    assert stored(folder) == {**DEFAULTS, "request_gap": 5}
    assert backups(folder) == []


@pytest.mark.unit
@pytest.mark.parametrize(
    ("key", "bad"),
    [
        ("request_gap", -1),
        ("request_gap", True),
        ("default_wait_limit", math.nan),
        ("default_wait_limit", math.inf),
        ("default_wait_limit", "120"),
        ("contact_email", "no-at-sign"),
        ("contact_email", 5),
        ("contact_email", None),
    ],
)
def test_an_unusable_value_gets_its_default_without_a_backup(
    folder: Path, key: str, bad: object
) -> None:
    """Show that an unusable value gets its default without a backup."""
    # Arrange
    expected: dict[str, object] = {**DEFAULTS, "request_gap": 7, "unknown": "kept"}
    written = {**expected, key: bad}
    settings_path(folder).write_text(json.dumps(written), encoding="utf-8")

    # Act
    report = repair_settings(dry_run=False)

    # Assert
    assert kinds(report) == [("replaced", key)]
    expected[key] = DEFAULTS[key]  # only the unusable key goes back to its default
    assert stored(folder) == expected
    assert backups(folder) == []


@pytest.mark.unit
def test_several_problems_are_reported_in_key_order(folder: Path) -> None:
    """Show that several problems are reported in key order."""
    # Arrange
    settings_path(folder).write_text(
        '{"request_gap": -2, "contact_email": "x"}', encoding="utf-8"
    )

    # Act
    report = repair_settings(dry_run=False)

    # Assert
    assert kinds(report) == [
        ("replaced", "contact_email"),
        ("added", "default_wait_limit"),
        ("replaced", "request_gap"),
    ]


@pytest.mark.unit
def test_a_complete_good_file_is_not_rewritten(folder: Path) -> None:
    """Show that a complete good file is not rewritten."""
    # Arrange
    text = '{"request_gap":1,"default_wait_limit":2,"contact_email":"","extra":[1]}'
    settings_path(folder).write_text(text, encoding="utf-8")

    # Act
    report = repair_settings(dry_run=False)

    # Assert
    assert report == RepairReport(dry_run=False, actions=())
    assert report.changed is False
    assert settings_path(folder).read_text(encoding="utf-8") == text


@pytest.mark.unit
def test_valid_values_and_unknown_keys_are_kept(folder: Path) -> None:
    """Show that valid values and unknown keys are kept."""
    # Arrange
    content = {"request_gap": 0, "contact_email": "", "other": {"a": [1]}}
    settings_path(folder).write_text(json.dumps(content), encoding="utf-8")

    # Act
    repair_settings(dry_run=False)

    # Assert
    assert stored(folder) == {**content, "default_wait_limit": 120.0}


@pytest.mark.unit
@pytest.mark.parametrize(
    "content",
    [None, b"{broken", b'{"request_gap": -1}'],
    ids=["missing", "damaged", "unusable"],
)
def test_a_second_repair_finds_nothing_to_do(
    folder: Path, content: bytes | None
) -> None:
    """Show that a second repair finds nothing to do."""
    # Arrange
    if content is not None:
        settings_path(folder).write_bytes(content)
    repair_settings(dry_run=False)

    # Act
    second = repair_settings(dry_run=False)

    # Assert
    assert second.actions == ()
    assert second.changed is False
    assert len(backups(folder)) <= 1


@pytest.mark.unit
def test_a_file_that_cannot_be_read_propagates_and_changes_nothing(
    folder: Path,
) -> None:
    """Show that a file that cannot be read propagates and changes nothing."""
    # Arrange
    (folder / "config.json").mkdir()

    # Act / Assert
    with pytest.raises(OSError):  # noqa: PT011  # IsADirectoryError, any OSError
        repair_settings(dry_run=False)

    assert (folder / "config.json").is_dir()
    assert backups(folder) == []


@pytest.mark.unit
def test_the_action_and_the_report_are_values_that_also_take_positions() -> None:
    """Show that the action and the report are values that also take positions."""
    # Act
    action = RepairAction(kind="added", subject="request_gap")
    build_action = RepairAction  # an alias: positional use is deliberate here
    build_report = RepairReport

    # Assert
    assert action == build_action("added", "request_gap")
    assert build_report(True, (action,)).changed is True
    assert RepairReport(dry_run=True, actions=()).changed is False
