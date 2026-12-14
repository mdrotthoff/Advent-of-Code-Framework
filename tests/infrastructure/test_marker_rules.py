"""Unit tests for the marker/folder rules enforced by tests/conftest.py."""

from __future__ import annotations

# Standard libraries
from typing import TYPE_CHECKING

# Third-party packages
import pytest

# Local application
# None

if TYPE_CHECKING:
    from types import ModuleType


@pytest.mark.infrastructure
@pytest.mark.parametrize(
    ("parts", "marks"),
    [
        pytest.param(("aoc_framework", "users", "unit"), {"unit"}, id="unit"),
        pytest.param(("tools", "release", "integration"), {"integration"}, id="integ"),
        pytest.param(("bdd", "001-multi-user-support"), {"bdd"}, id="new-bdd"),
        pytest.param(("infrastructure",), {"infrastructure"}, id="infrastructure"),
    ],
)
def test_marker_rule_violation_accepts_matching_mark(
    root_conftest: ModuleType, parts: tuple[str, ...], marks: set[str]
) -> None:
    """A test whose kind mark matches its place has no violation."""
    # Arrange
    folder_marks = frozenset(marks)

    # Act
    message = root_conftest.marker_rule_violation(parts=parts, marks=folder_marks)

    # Assert
    assert message is None


@pytest.mark.infrastructure
@pytest.mark.parametrize("stacking", ["slow", "debug", "flaky"])
def test_marker_rule_violation_stacking_mark_beside_one_kind_mark_is_accepted(
    root_conftest: ModuleType, stacking: str
) -> None:
    """A stacking mark beside exactly one kind mark is not counted as a kind."""
    # Arrange
    marks = frozenset({"unit", stacking})

    # Act
    message = root_conftest.marker_rule_violation(
        parts=("tools", "release", "unit"), marks=marks
    )

    # Assert
    assert message is None


@pytest.mark.infrastructure
@pytest.mark.parametrize("stacking", ["slow", "debug", "flaky"])
def test_marker_rule_violation_stacking_mark_alone_is_no_kind_mark(
    root_conftest: ModuleType, stacking: str
) -> None:
    """A stacking mark never stands in for the kind mark of the folder."""
    # Arrange
    marks = frozenset({stacking})

    # Act
    message = root_conftest.marker_rule_violation(
        parts=("tools", "release", "unit"), marks=marks
    )

    # Assert
    assert message == (
        "tests/tools/release/unit: folder unit/ requires @pytest.mark.unit "
        f"(found: {stacking})"
    )


@pytest.mark.infrastructure
def test_marker_rule_violation_rejects_missing_mark(
    root_conftest: ModuleType,
) -> None:
    """A test without any mark is reported with the folder and the mark it needs."""
    # Arrange
    parts = ("utils", "parsing", "unit")

    # Act
    message = root_conftest.marker_rule_violation(parts=parts, marks=frozenset())

    # Assert
    assert message == (
        "tests/utils/parsing/unit: folder unit/ requires @pytest.mark.unit "
        "(found: none)"
    )


@pytest.mark.infrastructure
def test_marker_rule_violation_rejects_mismatched_mark(
    root_conftest: ModuleType,
) -> None:
    """A kind mark that differs from the folder's is reported with both."""
    # Arrange
    parts = ("utils", "parsing", "unit")

    # Act
    message = root_conftest.marker_rule_violation(
        parts=parts, marks=frozenset({"integration"})
    )

    # Assert
    assert message == (
        "tests/utils/parsing/unit: folder unit/ requires @pytest.mark.unit "
        "(found: integration)"
    )


@pytest.mark.infrastructure
def test_marker_rule_violation_rejects_two_kind_marks(
    root_conftest: ModuleType,
) -> None:
    """Exactly one kind mark is allowed: a second one is reported."""
    # Arrange
    marks = frozenset({"unit", "integration"})

    # Act
    message = root_conftest.marker_rule_violation(
        parts=("tools", "release", "unit"), marks=marks
    )

    # Assert
    assert message == (
        "tests/tools/release/unit: folder unit/ requires @pytest.mark.unit "
        "(found: integration, unit)"
    )


@pytest.mark.infrastructure
def test_marker_rule_violation_rejects_test_outside_type_folder(
    root_conftest: ModuleType,
) -> None:
    """A test outside every kind folder is reported with its folder and marks."""
    # Arrange
    parts = ("utils", "parsing")

    # Act
    message = root_conftest.marker_rule_violation(
        parts=parts, marks=frozenset({"unit"})
    )

    # Assert
    assert message == (
        "tests/utils/parsing: test must live under unit/, integration/, bdd/ or "
        "tests/infrastructure/ (found: unit)"
    )


@pytest.mark.infrastructure
@pytest.mark.parametrize(
    "parts",
    [
        pytest.param(("utils", "parsing", "bdd"), id="utils"),
        pytest.param(("aoc_framework", "cache", "store", "bdd"), id="module-folder"),
    ],
)
def test_marker_rule_violation_rejects_bdd_outside_tests_bdd(
    root_conftest: ModuleType, parts: tuple[str, ...]
) -> None:
    """``bdd/`` is allowed only under tests/bdd, not below tests/aoc_framework."""
    # Arrange
    where = "/".join(("tests", *parts))

    # Act
    message = root_conftest.marker_rule_violation(parts=parts, marks=frozenset({"bdd"}))

    # Assert
    assert message == (
        f"{where}: bdd/ tests are only allowed under tests/bdd (found: bdd)"
    )


@pytest.mark.infrastructure
def test_marker_rule_violation_rejects_infrastructure_mark_outside_its_folder(
    root_conftest: ModuleType,
) -> None:
    """The ``infrastructure`` mark in a unit/ folder is a mismatch."""
    # Arrange
    parts = ("tools", "release", "unit")

    # Act
    message = root_conftest.marker_rule_violation(
        parts=parts, marks=frozenset({"infrastructure"})
    )

    # Assert
    assert message == (
        "tests/tools/release/unit: folder unit/ requires @pytest.mark.unit "
        "(found: infrastructure)"
    )


@pytest.mark.infrastructure
def test_marker_rule_violation_rejects_unit_mark_under_infrastructure(
    root_conftest: ModuleType,
) -> None:
    """Only the ``infrastructure`` mark is allowed under tests/infrastructure."""
    # Arrange
    parts = ("infrastructure",)

    # Act
    message = root_conftest.marker_rule_violation(
        parts=parts, marks=frozenset({"unit"})
    )

    # Assert
    assert message == (
        "tests/infrastructure: folder infrastructure/ requires "
        "@pytest.mark.infrastructure (found: unit)"
    )


@pytest.mark.infrastructure
def test_marker_rule_violation_infrastructure_folder_below_a_module_is_not_special(
    root_conftest: ModuleType,
) -> None:
    """An ``infrastructure`` folder anywhere but directly under tests/ has no kind."""
    # Arrange
    parts = ("aoc_framework", "x", "infrastructure")

    # Act
    message = root_conftest.marker_rule_violation(
        parts=parts, marks=frozenset({"infrastructure"})
    )

    # Assert
    assert message == (
        "tests/aoc_framework/x/infrastructure: test must live under unit/, "
        "integration/, bdd/ or tests/infrastructure/ (found: infrastructure)"
    )
