"""BDD: the identification of every request (FR-001, FR-002, SC-001)."""

# Standard libraries
import logging
from pathlib import Path  # pytest-bdd reads annotations at run time
from typing import Any

# Third-party packages
import pytest
from pytest_bdd import given, parsers, scenarios, then, when

# Local application
from aoc_framework import _about
from aoc_framework.site.identity import DEFAULT_CONTACT_EMAIL, user_agent
from aoc_framework.site.settings import current_settings
from tests.support.fake_site import (
    FakeAdvent,  # pytest-bdd reads annotations at run time
)

pytestmark = pytest.mark.bdd

scenarios("request_identity.feature")


@given(parsers.parse("a package named {name} at version {version}"))
def a_package(monkeypatch: pytest.MonkeyPatch, name: str, version: str) -> None:
    """Given a package named <name> at version <version>."""
    monkeypatch.setattr(_about, "NAME", name)
    monkeypatch.setattr(_about, "VERSION", version)


@given("a package whose version has characters that are not allowed")
def a_package_with_an_unsafe_version(monkeypatch: pytest.MonkeyPatch) -> None:
    """Given a package whose version has characters that are not allowed."""
    monkeypatch.setattr(_about, "VERSION", "1 (x)")


@given(parsers.parse('the settings file holds the contact "{text}"'))
def settings_hold_contact(
    configured_data_dir: Path, caplog: pytest.LogCaptureFixture, text: str
) -> None:
    """Given the settings file holds the contact "<text>"."""
    caplog.set_level(logging.WARNING)
    (configured_data_dir / "config.json").write_text(
        f'{{"contact_email": "{text}"}}', encoding="utf-8"
    )


@when(parsers.parse("the identification is built with the contact {address}"))
def build_with_contact(results: dict[str, Any], address: str) -> None:
    """When the identification is built with the contact <address>."""
    build(results, address)


@when("the identification is built with an empty contact")
def build_with_empty_contact(results: dict[str, Any]) -> None:
    """When the identification is built with an empty contact."""
    build(results, "")


def build(results: dict, address: str) -> None:
    """Build the identification, keeping the text or the error."""
    try:
        results["agent"] = user_agent(contact_email=address)
        results["error"] = None
    except Exception as error:  # noqa: BLE001  # the scenario inspects the error
        results["error"] = error


@when("the settings are read")
def read_settings(configured_data_dir: Path, results: dict[str, Any]) -> None:
    """When the settings are read."""
    results["settings"] = current_settings()


@then(parsers.parse('the identification is "{text}"'))
def identification_is(results: dict[str, Any], text: str) -> None:
    """Then the identification is "<text>"."""
    assert results["agent"] == text


@then(parsers.parse("it is refused with {name}"))
def refused(results: dict[str, Any], name: str) -> None:
    """Then it is refused with <name>."""
    assert type(results["error"]).__name__ == name


@then(parsers.parse("no request carried the user name {name}"))
def no_user_name(fake_advent: FakeAdvent, name: str) -> None:
    """Then no request carried the user name <name>."""
    assert all(name not in agent for agent in fake_advent.user_agents())  # pyrefly: ignore[not-iterable]  # a request without a User-Agent (None) fails the check, as intended


@then("the contact is the owner's public address")
def contact_is_default(results: dict[str, Any]) -> None:
    """Then the contact is the owner's public address."""
    assert results["settings"].contact_email == DEFAULT_CONTACT_EMAIL


@then(parsers.parse('a warning names "{first}" and "{second}" and never "{value}"'))
def warning_names(
    caplog: pytest.LogCaptureFixture, first: str, second: str, value: str
) -> None:
    """Then a warning names "<first>" and "<second>" and never "<value>"."""
    texts = [
        r.getMessage()
        for r in caplog.records
        if r.name == "aoc_framework.site.settings"
    ]
    assert any(first in t and second in t for t in texts)
    assert all(value not in t for t in texts)
