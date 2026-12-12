"""Shared pytest configuration: enforce test markers and the folder layout.

Rules (constitution Principle VIII, ``PYTEST.md`` section 4):
    * every test carries exactly one kind mark (``unit``, ``integration``, ``bdd`` or
      ``infrastructure``) and any number of stacking marks (``slow``, ``debug``,
      ``flaky``);
    * the kind mark must be the one its folder names: ``unit/``, ``integration/``,
      ``bdd/`` (``tests/bdd`` and, until feature 013 moves them, the module ``bdd/``
      folders under ``tests/aoc_framework``) or ``tests/infrastructure/``;
    * ``debug`` tests are skipped unless ``--run-debug`` or ``--run-all`` is given.
"""

from pathlib import Path

import pytest
from hypothesis import settings

TEST_TYPES = frozenset({"unit", "integration", "bdd", "infrastructure"})
STACKING_MARKS = frozenset({"slow", "debug", "flaky"})
FOLDER_TYPES = frozenset({"unit", "integration", "bdd"})
INFRASTRUCTURE_ROOT = "infrastructure"
BDD_ROOT = "bdd"
# Transitional (removed when the BDD files move to tests/bdd): the module bdd/ folders.
OLD_BDD_ROOT = "aoc_framework"
DEBUG_REASON = "use --run-debug"

# Hypothesis fails an example that takes longer than a 200 ms deadline, and the suite
# runs in parallel, so an example that is fast on replay can fail on a busy machine
# ("Unreliable test timings"). One profile switches the deadline off for every test.
settings.register_profile("project", deadline=None)
settings.load_profile("project")


def expected_test_type(*, parts: tuple[str, ...]) -> str | None:
    """Return the kind mark that the folder ``parts`` names.

    Args:
        parts: Directory names of a test file relative to ``tests/``.

    Returns:
        ``"infrastructure"`` directly under ``tests/infrastructure``, otherwise the
        innermost ``"unit"``, ``"integration"`` or ``"bdd"`` folder, or ``None``.
    """
    if parts[:1] == (INFRASTRUCTURE_ROOT,):
        return INFRASTRUCTURE_ROOT
    # Walk from the innermost folder outwards so nested layouts resolve predictably.
    return next((part for part in reversed(parts) if part in FOLDER_TYPES), None)


def marker_rule_violation(
    *, parts: tuple[str, ...], marks: frozenset[str]
) -> str | None:
    """Check one test against the marker/folder rules.

    Args:
        parts: Directory names of the test file relative to ``tests/``.
        marks: The kind and stacking marks on the test; stacking marks are not
            counted as a kind.

    Returns:
        A human-readable violation message naming the folder and the marks found,
        or ``None`` if the test follows the rules.
    """
    where = "/".join(("tests", *parts))
    found = ", ".join(sorted(marks)) or "none"
    expected = expected_test_type(parts=parts)
    if expected is None:
        return (
            f"{where}: test must live under unit/, integration/, bdd/ or "
            f"tests/infrastructure/ (found: {found})"
        )
    if expected == "bdd" and parts[0] not in {BDD_ROOT, OLD_BDD_ROOT}:
        return (
            f"{where}: bdd/ tests are only allowed under tests/bdd "
            f"(until they move: tests/{OLD_BDD_ROOT}) (found: {found})"
        )
    if marks & TEST_TYPES != {expected}:
        return (
            f"{where}: folder {expected}/ requires @pytest.mark.{expected} "
            f"(found: {found})"
        )
    return None


VIOLATION_KEY = pytest.StashKey[str]()


def pytest_addoption(parser: pytest.Parser) -> None:
    """Add the options that run the ``debug`` tests."""
    parser.addoption(
        "--run-debug",
        action="store_true",
        default=False,
        help="also run the tests marked debug",
    )
    parser.addoption(
        "--run-all",
        action="store_true",
        default=False,
        help="run everything, the tests marked debug included",
    )


def pytest_collection_modifyitems(
    config: pytest.Config, items: list[pytest.Item]
) -> None:
    """Record rule violations and skip the ``debug`` tests unless asked for.

    Violations fail the individual test at setup (see ``pytest_runtest_setup``)
    instead of aborting the session, which keeps the report readable under
    pytest-xdist workers.
    """
    tests_root = config.rootpath / "tests"
    run_debug = config.getoption("--run-debug") or config.getoption("--run-all")
    for item in items:
        relative = Path(item.path).relative_to(tests_root)
        names = frozenset(mark.name for mark in item.iter_markers())
        message = marker_rule_violation(
            parts=relative.parts[:-1], marks=names & (TEST_TYPES | STACKING_MARKS)
        )
        if message is not None:
            item.stash[VIOLATION_KEY] = message
        if "debug" in names and not run_debug:
            item.add_marker(pytest.mark.skip(reason=DEBUG_REASON))


def pytest_runtest_setup(item: pytest.Item) -> None:
    """Fail a test that was flagged with a marker/folder rule violation."""
    message = item.stash.get(VIOLATION_KEY, None)
    if message is not None:
        pytest.fail(message, pytrace=False)
