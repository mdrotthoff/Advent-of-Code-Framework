"""BDD: the identification of every request (FR-001, FR-002, SC-001)."""

import logging

import pytest
from pytest_bdd import given, parsers, scenarios, then, when

from aoc_framework.site.identity import DEFAULT_CONTACT_EMAIL, user_agent
from aoc_framework.site.settings import current_settings

pytestmark = pytest.mark.bdd

scenarios("features/request_identity.feature")


@given(parsers.parse("a project named {name} at version {version}"))
def a_project(tmp_path, results, name: str, version: str) -> None:
    (tmp_path / "pyproject.toml").write_text(
        f'[project]\nname = "{name}"\nversion = "{version}"\n', encoding="utf-8"
    )
    results["root"] = tmp_path


@given("a project file with a name and no version")
def a_project_without_version(tmp_path, results) -> None:
    (tmp_path / "pyproject.toml").write_text(
        '[project]\nname = "demo"\n', encoding="utf-8"
    )
    results["root"] = tmp_path


@given(parsers.parse('the settings file holds the contact "{text}"'))
def settings_hold_contact(configured_data_dir, caplog, text: str) -> None:
    caplog.set_level(logging.WARNING)
    (configured_data_dir / "config.json").write_text(
        f'{{"contact_email": "{text}"}}', encoding="utf-8"
    )


@when(parsers.parse("the identification is built with the contact {address}"))
def build_with_contact(results, address: str) -> None:
    build(results, address)


@when("the identification is built with an empty contact")
def build_with_empty_contact(results) -> None:
    build(results, "")


def build(results: dict, address: str) -> None:
    """Build the identification, keeping the text or the error."""
    try:
        results["agent"] = user_agent(contact_email=address, root=results["root"])
        results["error"] = None
    except Exception as error:  # noqa: BLE001  # the scenario inspects the error
        results["error"] = error


@when("the settings are read")
def read_settings(configured_data_dir, results) -> None:
    results["settings"] = current_settings()


@then(parsers.parse('the identification is "{text}"'))
def identification_is(results, text: str) -> None:
    assert results["agent"] == text


@then(parsers.parse("it is refused with {name}"))
def refused(results, name: str) -> None:
    assert type(results["error"]).__name__ == name


@then(parsers.parse("no request carried the user name {name}"))
def no_user_name(fake_advent, name: str) -> None:
    assert all(name not in agent for agent in fake_advent.user_agents())


@then("the contact is the owner's public address")
def contact_is_default(results) -> None:
    assert results["settings"].contact_email == DEFAULT_CONTACT_EMAIL


@then(parsers.parse('a warning names "{first}" and "{second}" and never "{value}"'))
def warning_names(caplog, first: str, second: str, value: str) -> None:
    texts = [
        r.getMessage()
        for r in caplog.records
        if r.name == "aoc_framework.site.settings"
    ]
    assert any(first in t and second in t for t in texts)
    assert all(value not in t for t in texts)
