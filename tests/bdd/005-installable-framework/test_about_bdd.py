"""BDD: the package carries its own name and version (FR-012, FR-014, FR-015)."""

# Standard libraries
import re

# Third-party packages
import pytest
from pytest_bdd import given, parsers, scenarios, then, when

# Local application
import aoc_framework
from aoc_framework import _about
from aoc_framework.site.identity import user_agent

pytestmark = pytest.mark.bdd

scenarios("about.feature")


@pytest.fixture
def results() -> dict:
    """Hold what the steps of one scenario produced."""
    return {}


@given("the package is imported")
def the_package_is_imported() -> None:
    """Given the package is imported."""
    assert aoc_framework.__version__


@when("the identification is built with an empty contact")
def build_the_identification(results: dict) -> None:
    """When the identification is built with an empty contact."""
    results["agent"] = user_agent(contact_email="")


@then(parsers.parse('it reports the name "{name}" and a three-part version'))
def reports_name_and_version(name: str) -> None:
    """Then it reports the name "<name>" and a three-part version."""
    assert name == _about.NAME
    assert re.fullmatch(r"\d+\.\d+\.\d+", aoc_framework.__version__)


@then("the identification is the name and the version of the package")
def identification_follows_the_package(results: dict) -> None:
    """Then the identification is the name and the version of the package."""
    assert results["agent"] == f"{_about.NAME}/{aoc_framework.__version__}"
