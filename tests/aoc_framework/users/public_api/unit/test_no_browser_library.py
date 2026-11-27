"""Unit tests: no browser-automation library is used or declared (v1.4.0)."""

import tomllib
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[5]
FORBIDDEN = "selenium"


@pytest.mark.unit
def test_no_source_file_of_the_users_package_mentions_selenium() -> None:
    offenders = [
        path.name
        for path in sorted((ROOT / "src" / "aoc_framework" / "users").glob("*.py"))
        if FORBIDDEN in path.read_text().lower()
    ]

    assert offenders == []


@pytest.mark.unit
def test_selenium_is_not_a_declared_dependency() -> None:
    project = tomllib.loads((ROOT / "pyproject.toml").read_text())["project"]
    declared = [str(item).lower() for item in project.get("dependencies", [])]

    assert not [item for item in declared if FORBIDDEN in item]
