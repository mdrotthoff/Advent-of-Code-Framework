"""Unit tests: no browser-automation library is used or declared (v1.4.0)."""

# Standard libraries
import tomllib
from pathlib import Path

# Third-party packages
import pytest

# Local application
# None

ROOT = Path(__file__).resolve().parents[5]
FORBIDDEN = "selenium"


@pytest.mark.unit
def test_no_source_file_of_the_users_package_mentions_selenium() -> None:
    """Show that no source file of the users package mentions selenium."""
    # Act
    offenders = [
        path.name
        for path in sorted((ROOT / "src" / "aoc_framework" / "users").glob("*.py"))
        if FORBIDDEN in path.read_text().lower()
    ]

    # Assert
    assert offenders == []


@pytest.mark.unit
def test_selenium_is_not_a_declared_dependency() -> None:
    """Show that selenium is not a declared dependency."""
    # Arrange
    project = tomllib.loads((ROOT / "pyproject.toml").read_text())["project"]

    # Act
    declared = [str(item).lower() for item in project.get("dependencies", [])]

    # Assert
    assert not [item for item in declared if FORBIDDEN in item]
