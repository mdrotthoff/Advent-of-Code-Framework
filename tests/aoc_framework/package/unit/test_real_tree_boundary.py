"""Unit tests of the real source and test trees against the boundary rules.

Covers FR-001 to FR-006. The guards pass on today's tree; the mutation run (scratchpad
driver, ``BOUNDARY_SCAN_ROOT``) plants violations in a copy to show that they fail when
they should. Each test also checks that enough files were scanned, so a wrong scan root
can never make it pass vacuously.
"""

# Standard libraries
from pathlib import Path
from types import ModuleType

# Third-party packages
import pytest

# Local application
# None

# Counts recorded: 34 source modules (T001) and 204 scanned test modules (B007: the
# aoc_framework, bdd and support trees).
RECORDED_SOURCE_FILES = 34
RECORDED_TEST_FILES = 204
PACKAGE_FOLDERS = {"cache", "site", "users"}
TEST_ROOTS = {"aoc_framework", "bdd", "support"}


def at_least(*, count: int, recorded: int) -> bool:
    """Return whether ``count`` is at least 90% of the recorded number."""
    return count >= recorded * 0.9


@pytest.mark.unit
def test_the_real_source_tree_has_no_violation_of_the_boundary_rules(
    scanning: ModuleType, allowlists: ModuleType, scan_root: Path
) -> None:
    """Show that the real source tree breaks no boundary rule."""
    # Arrange
    files = scanning.source_files(root=scan_root)
    base = scan_root / "src" / "aoc_framework"

    # Act
    found = scanning.scan_source(root=scan_root, allow=allowlists)

    # Assert
    assert at_least(count=len(files), recorded=RECORDED_SOURCE_FILES)
    assert {path.relative_to(base).parts[0] for path in files} >= PACKAGE_FOLDERS
    assert [item.message for item in found] == []


@pytest.mark.unit
def test_the_real_test_tree_has_no_violation_of_the_test_boundary_rules(
    scanning: ModuleType, allowlists: ModuleType, scan_root: Path
) -> None:
    """Show that the real test tree breaks no test boundary rule."""
    # Arrange
    files = scanning.test_files(root=scan_root)
    base = scan_root / "tests"

    # Act
    found = scanning.scan_tests(root=scan_root, allow=allowlists)

    # Assert
    relative = [path.relative_to(base) for path in files]
    assert at_least(count=len(files), recorded=RECORDED_TEST_FILES)
    assert {parts.parts[0] for parts in relative} >= TEST_ROOTS
    assert {
        parts.parts[1] for parts in relative if parts.parts[0] == "aoc_framework"
    } >= PACKAGE_FOLDERS
    assert [item.message for item in found] == []


@pytest.mark.unit
def test_every_allow_list_entry_is_used(
    scanning: ModuleType, allowlists: ModuleType, scan_root: Path
) -> None:
    """Show that every allow-list entry is used by the real trees."""
    # Act / Assert
    assert scanning.stale_entries(root=scan_root, allow=allowlists) == []


@pytest.mark.unit
def test_the_allow_lists_and_the_distribution_table_agree(
    allowlists: ModuleType,
) -> None:
    """Show that the allow-lists and the distribution table agree."""
    # Act / Assert
    imported = {name for name in allowlists.DISTRIBUTIONS.values() if name}

    assert imported == set(allowlists.THIRD_PARTY)
    assert set(allowlists.DYNAMIC_SITES) == {"site/__init__.py"}
