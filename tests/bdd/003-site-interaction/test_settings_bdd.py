"""BDD: settings in config.json and the account record (FR-004, FR-012, FR-023-025)."""

# Standard libraries
import json
import logging
import stat
from collections.abc import Callable  # pytest-bdd reads annotations at run time
from pathlib import Path  # pytest-bdd reads annotations at run time
from typing import Any

# Third-party packages
import pytest
from pytest_bdd import given, parsers, scenarios, then, when

# Local application
from aoc_framework.site.settings import (
    clear_wait_limit,
    current_settings,
    reload_settings,
    set_request_gap,
    set_wait_limit,
    wait_limit_for,
)
from aoc_framework.users.models import (
    AocUser,  # pytest-bdd reads annotations at run time
)

pytestmark = pytest.mark.bdd

scenarios("settings.feature")

LOGGER = "aoc_framework.site.settings"


@given(parsers.parse("the settings file holds {text}"))
def settings_file_holds(
    configured_data_dir: Path, results: dict[str, Any], text: str
) -> None:
    """Given the settings file holds <text>."""
    path = configured_data_dir / "config.json"
    path.write_text(text, encoding="utf-8")
    results["original"] = path.read_bytes()


@given("the settings are read")
@when("the settings are read")
def read_settings(results: dict[str, Any]) -> None:
    """Given/When the settings are read."""
    results["settings"] = current_settings()


@given("casey's account is recorded")
def account_recorded(users: dict[str, AocUser]) -> None:
    """Given casey's account is recorded."""
    users["casey"].puzzle(year=2016, day=6)


@given(parsers.parse('the users file gives casey the wait limit "{text}"'))
def users_file_limit(configured_data_dir: Path, text: str) -> None:
    """Given the users file gives casey the wait limit "<text>"."""
    path = configured_data_dir / "accounts.json"
    document = json.loads(path.read_text(encoding="utf-8"))
    document["accounts"]["casey"]["wait_limit"] = text
    path.write_text(json.dumps(document), encoding="utf-8")


@when(parsers.parse("the owner edits the settings file to {text}"))
def owner_edits(configured_data_dir: Path, text: str) -> None:
    """When the owner edits the settings file to <text>."""
    (configured_data_dir / "config.json").write_text(text, encoding="utf-8")


@when("the owner reloads the settings")
def owner_reloads(results: dict[str, Any]) -> None:
    """When the owner reloads the settings."""
    results["settings"] = reload_settings()


@when(parsers.parse("the owner sets the request gap to {seconds:d}"))
def owner_sets_gap(results: dict[str, Any], seconds: int) -> None:
    """When the owner sets the request gap to <seconds>."""
    attempt(results, lambda: set_request_gap(seconds=seconds))


@when(parsers.parse("the owner sets the wait limit of {name} to {seconds:d}"))
def owner_sets_limit(results: dict[str, Any], name: str, seconds: int) -> None:
    """When the owner sets the wait limit of <name> to <seconds>."""
    attempt(results, lambda: set_wait_limit(name=name, seconds=seconds))


@when(parsers.parse("the owner clears the wait limit of {name}"))
def owner_clears_limit(name: str) -> None:
    """When the owner clears the wait limit of <name>."""
    clear_wait_limit(name=name)


def attempt(results: dict, call: Callable[[], object]) -> None:
    """Run a change and keep the error it raises, if any."""
    try:
        call()
        results["change_error"] = None
    except Exception as error:  # noqa: BLE001  # the scenario inspects the error
        results["change_error"] = error


@then(parsers.parse("the request gap is {seconds:d} seconds"))
def gap_is(seconds: int) -> None:
    """Then the request gap is <seconds> seconds."""
    assert current_settings().request_gap == float(seconds)


@then(parsers.parse("the request gap is still {seconds:d} seconds"))
def gap_still(seconds: int) -> None:
    """Then the request gap is still <seconds> seconds."""
    assert current_settings().request_gap == float(seconds)


@then(parsers.parse('a warning names "{first}" and "{second}" and never "{value}"'))
def warning_names_both(
    caplog: pytest.LogCaptureFixture, first: str, second: str, value: str
) -> None:
    """Then a warning names "<first>" and "<second>" and never "<value>"."""
    texts = [r.getMessage() for r in caplog.records if r.name == LOGGER]
    assert any(first in t and second in t for t in texts)
    assert all(value not in t for t in texts)


@then(parsers.parse('a warning names the account "{first}" and never "{value}"'))
def warning_names_one(caplog: pytest.LogCaptureFixture, first: str, value: str) -> None:
    """Then a warning names the account "<first>" and never "<value>"."""
    texts = [r.getMessage() for r in caplog.records if r.name == LOGGER]
    assert any(first in t for t in texts)
    assert all(value not in t for t in texts)


@then("config.json exists with mode 600")
@then("config.json has mode 600")
def mode_600(configured_data_dir: Path) -> None:
    """Then/Then config.json exists with mode 600."""
    path = configured_data_dir / "config.json"
    assert stat.S_IMODE(path.stat().st_mode) == 0o600


@then(
    "config.json holds the gap 2.0, the default wait limit 120.0 "
    "and the owner's public address"
)
def holds_defaults(configured_data_dir: Path) -> None:
    """Then config.json holds the default gap, wait limit and public address."""
    data = json.loads((configured_data_dir / "config.json").read_text(encoding="utf-8"))
    assert data == {
        "request_gap": 2.0,
        "default_wait_limit": 120.0,
        "contact_email": "drotthoff@gmail.com",
    }


@then("the settings file is exactly as it was")
def file_unchanged(configured_data_dir: Path, results: dict[str, Any]) -> None:
    """Then the settings file is exactly as it was."""
    assert (configured_data_dir / "config.json").read_bytes() == results["original"]


@then(parsers.parse('config.json still holds the entry {key} with the value "{value}"'))
def entry_kept(configured_data_dir: Path, key: str, value: str) -> None:
    """Then config.json still holds the entry <key> with the value "<value>"."""
    data = json.loads((configured_data_dir / "config.json").read_text(encoding="utf-8"))
    assert data[key] == value


@then(parsers.parse("the change is refused with {name}"))
def change_refused(results: dict[str, Any], name: str) -> None:
    """Then the change is refused with <name>."""
    assert type(results["change_error"]).__name__ == name


@then(
    parsers.parse(
        "casey's record holds the wait limit {seconds:d} and keeps its other fields"
    )
)
def record_holds(configured_data_dir: Path, seconds: int) -> None:
    """Then casey's record holds the wait limit <seconds> and its other fields."""
    record = json.loads(
        (configured_data_dir / "accounts.json").read_text(encoding="utf-8")
    )["accounts"]["casey"]
    assert record["wait_limit"] == seconds
    assert {"provider", "account_name", "account_id"} <= set(record)


@then("casey's record holds no wait limit")
def record_holds_none(configured_data_dir: Path) -> None:
    """Then casey's record holds no wait limit."""
    record = json.loads(
        (configured_data_dir / "accounts.json").read_text(encoding="utf-8")
    )["accounts"]["casey"]
    assert "wait_limit" not in record
    assert {"provider", "account_name", "account_id"} <= set(record)


@then(parsers.parse("the wait limit of {name} is {seconds:d} seconds"))
def limit_is(name: str, seconds: int) -> None:
    """Then the wait limit of <name> is <seconds> seconds."""
    assert wait_limit_for(name=name) == float(seconds)


@pytest.fixture(autouse=True)
def isolated_settings(
    configured_data_dir: Path, caplog: pytest.LogCaptureFixture
) -> None:
    """Point every scenario at the temporary data folder and keep its warnings."""
    caplog.set_level(logging.WARNING)
