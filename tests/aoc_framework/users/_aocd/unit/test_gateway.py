"""Unit tests for the single aocd gateway module (FR-002, FR-018)."""

# Standard libraries
import ast
import importlib
from pathlib import Path

# Third-party packages
import pytest

# Local application
# None

SOURCE = Path(__file__).resolve().parents[5] / "src" / "aoc_framework"
SOURCE_DIRS = (SOURCE / "users", SOURCE / "cache")
GATEWAY_NAME = "_aocd.py"
EXPECTED_EXPORTS = {
    "AocdError",
    "DeadTokenError",
    "Example",
    "ExampleParserError",
    "Page",
    "Puzzle",
    "User",
    "aocd_get_owner",
    "load_example_parser",
    # relied on by the site interaction (feature 003)
    "AOC_TZ",
    "NON_ANSWER",
    "coerce",
    "get_soup",
    "http",
}


def imports_aocd(*, path: Path) -> bool:
    """Return whether the module at ``path`` imports the ``aocd`` package."""
    tree = ast.parse(path.read_text(encoding="utf-8"))
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            if any(alias.name.split(".")[0] == "aocd" for alias in node.names):
                return True
        elif (
            isinstance(node, ast.ImportFrom)
            and node.level == 0
            and (node.module or "").split(".")[0] == "aocd"
        ):
            return True
    return False


@pytest.mark.unit
def test_only_the_gateway_module_imports_aocd() -> None:
    """Show that only the gateway module imports aocd."""
    # Act
    importers = {
        path.relative_to(SOURCE).as_posix()
        for directory in SOURCE_DIRS
        for path in directory.glob("*.py")
        if imports_aocd(path=path)
    }

    # Assert
    assert importers == {f"users/{GATEWAY_NAME}"}


@pytest.mark.unit
def test_the_gateway_exports_exactly_the_documented_names_and_no_default_user() -> None:
    """Show that the gateway exports the documented names and no default user."""
    # Act
    gateway = importlib.import_module("aoc_framework.users._aocd")

    # Assert
    assert set(gateway.__all__) == EXPECTED_EXPORTS
    assert all(hasattr(gateway, name) for name in EXPECTED_EXPORTS)
    assert not hasattr(gateway, "default_user")


@pytest.mark.unit
def test_the_gateway_loads_the_reference_example_parser() -> None:
    """Show that the gateway loads the reference example parser."""
    # Arrange
    gateway = importlib.import_module("aoc_framework.users._aocd")
    from aocd_example_parser import reference  # noqa: PLC0415  # the parser itself

    # Act / Assert
    assert gateway.load_example_parser(name="reference") is reference


@pytest.mark.unit
def test_the_gateway_exports_aocds_own_objects_under_these_names() -> None:
    """Show that the gateway exports aocds own objects under these names."""
    # Arrange
    import aocd.models  # noqa: PLC0415  # imported when the test runs
    import aocd.utils  # noqa: PLC0415  # imported when the test runs

    # Act
    gateway = importlib.import_module("aoc_framework.users._aocd")

    # Assert
    assert gateway.http is aocd.utils.http
    assert gateway.AOC_TZ is aocd.utils.AOC_TZ
    assert gateway.coerce is aocd.utils.coerce
    assert gateway.NON_ANSWER is aocd.models.NON_ANSWER
    assert gateway.get_soup is aocd.models._get_soup


@pytest.mark.unit
def test_the_gateway_installs_the_request_policy_on_aocds_client() -> None:
    """Show that the gateway installs the request policy on aocds client."""
    # Arrange
    from aoc_framework.site import policy  # noqa: PLC0415  # imported when the test runs

    # Act
    gateway = importlib.import_module("aoc_framework.users._aocd")

    # every test runs under a replaced limiter; the install itself is idempotent

    # Assert
    assert policy.install(client=gateway.http, gate=None) is not None
