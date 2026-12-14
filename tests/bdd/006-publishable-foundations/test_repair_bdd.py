"""BDD: the owner repairs the settings file on demand (US3, FR-007 to FR-010)."""

# Standard libraries
import json
import threading
from pathlib import Path

# Third-party packages
import pytest
from pytest_bdd import given, parsers, scenarios, then, when

# Local application
from aoc_framework.site.repair import RepairReport, repair_settings
from aoc_framework.site.settings import current_settings

pytestmark = pytest.mark.bdd

scenarios("repair.feature")

DEFAULTS = {"contact_email": "drotthoff@gmail.com", "default_wait_limit": 120.0}
THREE_KEYS = {"contact_email", "default_wait_limit", "request_gap"}


@pytest.fixture
def results() -> dict[str, object]:
    """Hold what the When steps produced."""
    return {}


def backups(folder: Path) -> list[Path]:
    """Return the backups of a damaged settings file."""
    return sorted(folder.glob("config.json.damaged-*"))


@given("there is no settings file")
def no_settings_file(configured_data_dir: Path) -> None:
    """Given there is no settings file."""
    assert not (configured_data_dir / "config.json").exists()


@given(parsers.parse("the settings file holds {text}"))
def settings_file_holds(configured_data_dir: Path, text: str) -> None:
    """Given the settings file holds <text>."""
    (configured_data_dir / "config.json").write_text(text, encoding="utf-8")


@when("the owner repairs the settings")
def repair(results: dict[str, object]) -> None:
    """When the owner repairs the settings."""
    results["report"] = repair_settings(dry_run=False)


@when("the owner asks for a dry run of the repair")
def dry_run(results: dict[str, object]) -> None:
    """When the owner asks for a dry run of the repair."""
    results["report"] = repair_settings(dry_run=True)


@when("the settings are read")
def read_settings() -> None:
    """When the settings are read."""
    current_settings()


@when("two repairs run at the same time")
def two_repairs(results: dict[str, object], fast_thread_switching: None) -> None:
    """When two repairs run at the same time."""
    reports: list[RepairReport] = []
    barrier = threading.Barrier(2)

    def run() -> None:
        barrier.wait()
        reports.append(repair_settings(dry_run=False))

    threads = [threading.Thread(target=run) for _ in range(2)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()
    results["reports"] = reports


@then(parsers.parse('the report says "{kind}" for "{subject}"'))
def report_says(results: dict[str, object], kind: str, subject: str) -> None:
    """Then the report says "<kind>" for "<subject>"."""
    report = results["report"]
    assert isinstance(report, RepairReport)
    assert (kind, subject) in [(a.kind, a.subject) for a in report.actions]


@then(parsers.parse('the report never shows "{text}"'))
def report_never_shows(results: dict[str, object], text: str) -> None:
    """Then the report never shows "<text>"."""
    shown = repr(results["report"]) + str(results["report"])
    assert text not in shown


@then("the report names a backup of the damaged file")
def report_names_backup(results: dict[str, object], configured_data_dir: Path) -> None:
    """Then the report names a backup of the damaged file."""
    report = results["report"]
    assert isinstance(report, RepairReport)
    (backup,) = backups(configured_data_dir)
    assert ("backed_up", backup.name) in [(a.kind, a.subject) for a in report.actions]


@then("the report says it is a dry run and lists what would be done")
def report_is_dry(results: dict[str, object]) -> None:
    """Then the report says it is a dry run and lists what would be done."""
    report = results["report"]
    assert isinstance(report, RepairReport)
    assert report.dry_run is True
    assert [a.kind for a in report.actions] == ["backed_up", "replaced"]


@then("the settings file holds the three defaults")
def holds_defaults(configured_data_dir: Path) -> None:
    """Then the settings file holds the three defaults."""
    data = json.loads((configured_data_dir / "config.json").read_text(encoding="utf-8"))
    assert set(data) == THREE_KEYS
    assert data["default_wait_limit"] == DEFAULTS["default_wait_limit"]
    assert data["request_gap"] == 2.0


@then(
    parsers.parse(
        'the settings file keeps "{key}" as {number:d} and "{other}" as "{text}"'
    )
)
def still_holds_pair(
    configured_data_dir: Path, key: str, number: int, other: str, text: str
) -> None:
    """Then the settings file keeps "<key>" as <number> and "<other>" as "<text>"."""
    data = json.loads((configured_data_dir / "config.json").read_text(encoding="utf-8"))
    assert data[key] == number
    assert data[other] == text


@then(parsers.parse("the settings file still holds {text}"))
def still_holds(configured_data_dir: Path, text: str) -> None:
    """Then the settings file still holds <text>."""
    assert (configured_data_dir / "config.json").read_text(encoding="utf-8") == text


@then(parsers.parse("the backup holds {text}"))
def backup_holds(configured_data_dir: Path, text: str) -> None:
    """Then the backup holds <text>."""
    (backup,) = backups(configured_data_dir)
    assert backup.read_text(encoding="utf-8") == text


@then("no backup exists")
def no_backup(configured_data_dir: Path) -> None:
    """Then no backup exists."""
    assert backups(configured_data_dir) == []


@then("exactly one backup exists")
def one_backup(configured_data_dir: Path) -> None:
    """Then exactly one backup exists."""
    assert len(backups(configured_data_dir)) == 1


@then("exactly one repair changed something")
def one_repair_changed(results: dict[str, object]) -> None:
    """Then exactly one repair changed something."""
    reports = results["reports"]
    assert isinstance(reports, list)
    assert sum(1 for report in reports if report.changed) == 1
