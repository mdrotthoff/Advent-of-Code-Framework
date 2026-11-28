"""Shared pytest configuration: enforce test markers and the folder layout.

Rules (constitution Principle VIII):
    * every test lives under a ``unit/``, ``integration/`` or ``bdd/`` folder;
    * its pytest mark must be exactly the one named by that folder;
    * ``bdd/`` folders are allowed only under ``tests/aoc_framework``.
"""

from pathlib import Path

import pytest
from hypothesis import settings

TEST_TYPES = frozenset({"unit", "integration", "bdd"})
BDD_ROOT = "aoc_framework"

# Hypothesis fails an example that takes longer than a 200 ms deadline, and the suite
# runs in parallel, so an example that is fast on replay can fail on a busy machine
# ("Unreliable test timings"). One profile switches the deadline off for every test.
settings.register_profile("project", deadline=None)
settings.load_profile("project")


def expected_test_type(*, parts: tuple[str, ...]) -> str | None:
    """Return the test type named by the innermost type folder in ``parts``.

    Args:
        parts: Directory names of a test file relative to ``tests/``.

    Returns:
        ``"unit"``, ``"integration"`` or ``"bdd"``, or ``None`` if no folder matches.
    """
    # Walk from the innermost folder outwards so nested layouts resolve predictably.
    return next((part for part in reversed(parts) if part in TEST_TYPES), None)


def marker_rule_violation(
    *, parts: tuple[str, ...], marks: frozenset[str]
) -> str | None:
    """Check one test against the marker/folder rules.

    Args:
        parts: Directory names of the test file relative to ``tests/``.
        marks: The test-type marks (``unit``/``integration``/``bdd``) on the test.

    Returns:
        A human-readable violation message, or ``None`` if the test follows the rules.
    """
    expected = expected_test_type(parts=parts)
    if expected is None:
        return "test must live under a unit/, integration/ or bdd/ folder"
    if expected == "bdd" and parts[0] != BDD_ROOT:
        return f"bdd/ tests are only allowed under tests/{BDD_ROOT}"
    if marks != {expected}:
        found = ", ".join(sorted(marks)) or "none"
        return f"folder {expected}/ requires @pytest.mark.{expected} (found: {found})"
    return None


VIOLATION_KEY = pytest.StashKey[str]()


def pytest_collection_modifyitems(
    config: pytest.Config, items: list[pytest.Item]
) -> None:
    """Record every test that breaks the marker/folder rules.

    Violations fail the individual test at setup (see ``pytest_runtest_setup``)
    instead of aborting the session, which keeps the report readable under
    pytest-xdist workers.
    """
    tests_root = config.rootpath / "tests"
    for item in items:
        relative = Path(item.path).relative_to(tests_root)
        marks = frozenset(mark.name for mark in item.iter_markers()) & TEST_TYPES
        message = marker_rule_violation(parts=relative.parts[:-1], marks=marks)
        if message is not None:
            item.stash[VIOLATION_KEY] = message


def pytest_runtest_setup(item: pytest.Item) -> None:
    """Fail a test that was flagged with a marker/folder rule violation."""
    message = item.stash.get(VIOLATION_KEY, None)
    if message is not None:
        pytest.fail(message, pytrace=False)
