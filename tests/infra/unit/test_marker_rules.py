"""Unit tests for the marker/folder rules enforced by tests/conftest.py."""

import importlib.util
from pathlib import Path
from typing import TYPE_CHECKING

import pytest

if TYPE_CHECKING:
    from types import ModuleType

CONFTEST_PATH = Path(__file__).resolve().parents[2] / "conftest.py"


def load_conftest() -> ModuleType:
    """Load tests/conftest.py as a plain module to test its pure rule functions."""
    spec = importlib.util.spec_from_file_location("conftest_under_test", CONFTEST_PATH)
    assert spec is not None
    assert spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@pytest.mark.unit
@pytest.mark.parametrize(
    ("parts", "marks"),
    [
        (("aoc", "y2025", "day_01", "unit"), {"unit"}),
        (("utils", "parsing", "integration"), {"integration"}),
        (("aoc_framework", "cache", "store", "bdd"), {"bdd"}),
    ],
)
def test_marker_rule_violation_accepts_matching_mark(
    parts: tuple[str, ...], marks: set[str]
) -> None:
    rules = load_conftest()
    assert rules.marker_rule_violation(parts=parts, marks=frozenset(marks)) is None


@pytest.mark.unit
def test_marker_rule_violation_rejects_missing_mark() -> None:
    rules = load_conftest()
    message = rules.marker_rule_violation(
        parts=("utils", "parsing", "unit"), marks=frozenset()
    )
    assert message is not None
    assert "unit" in message


@pytest.mark.unit
def test_marker_rule_violation_rejects_mismatched_mark() -> None:
    rules = load_conftest()
    message = rules.marker_rule_violation(
        parts=("utils", "parsing", "unit"), marks=frozenset({"integration"})
    )
    assert message is not None


@pytest.mark.unit
def test_marker_rule_violation_rejects_test_outside_type_folder() -> None:
    rules = load_conftest()
    message = rules.marker_rule_violation(
        parts=("utils", "parsing"), marks=frozenset({"unit"})
    )
    assert message is not None
    assert "unit/" in message


@pytest.mark.unit
def test_marker_rule_violation_rejects_bdd_outside_framework() -> None:
    rules = load_conftest()
    message = rules.marker_rule_violation(
        parts=("utils", "parsing", "bdd"), marks=frozenset({"bdd"})
    )
    assert message is not None
    assert "aoc_framework" in message
