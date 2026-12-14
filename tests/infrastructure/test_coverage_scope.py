"""Unit tests: the test tree matches the coverage scope (feature 013, B002).

``src/aoc`` and ``src/utils`` have no tests; coverage covers ``src/aoc_framework`` and
``tools`` only, and their tests keep ``unit/`` and ``integration/`` folders below them.
"""

# Standard libraries
from pathlib import Path

# Third-party packages
import pytest

# Local application
# None

TESTS_ROOT = Path(__file__).resolve().parents[1]
REMOVED_FOLDERS = ("aoc", "utils", "src")
KEPT_FOLDERS = ("aoc_framework", "tools")
KIND_FOLDERS = ("unit", "integration")


def scope_violations(*, tests_root: Path) -> list[str]:
    """List the ways the tree under ``tests_root`` leaves the coverage scope."""
    violations = [
        f"tests/{name} must not exist"
        for name in REMOVED_FOLDERS
        if (tests_root / name).exists()
    ]
    violations.extend(
        f"tests/{name} holds no {kind} folder"
        for name in KEPT_FOLDERS
        for kind in KIND_FOLDERS
        if not any(path.is_dir() for path in (tests_root / name).rglob(kind))
    )
    return violations


def make_tree(*, root: Path, folders: tuple[str, ...]) -> Path:
    """Create the made-up folders under ``root`` and return it."""
    for folder in folders:
        (root / folder).mkdir(parents=True)
    return root


@pytest.mark.infrastructure
def test_scope_violations_real_tree_is_inside_the_coverage_scope() -> None:
    """The real test tree has no removed folder and keeps its kind folders."""
    # Act
    violations = scope_violations(tests_root=TESTS_ROOT)

    # Assert
    assert violations == []


@pytest.mark.infrastructure
def test_scope_violations_made_up_tree_with_removed_folders_lists_them(
    tmp_path: Path,
) -> None:
    """Each removed folder that exists is listed."""
    # Arrange
    folders = ("aoc/y1", "utils/x", "src/a")
    folders += tuple(f"{n}/{k}" for n in KEPT_FOLDERS for k in KIND_FOLDERS)
    tests_root = make_tree(root=tmp_path, folders=folders)

    # Act
    violations = scope_violations(tests_root=tests_root)

    # Assert
    assert violations == [
        "tests/aoc must not exist",
        "tests/utils must not exist",
        "tests/src must not exist",
    ]


@pytest.mark.infrastructure
def test_scope_violations_made_up_tree_without_kind_folders_lists_them(
    tmp_path: Path,
) -> None:
    """A kept package without a unit or integration folder is listed."""
    # Arrange
    tests_root = make_tree(root=tmp_path, folders=("aoc_framework/unit", "tools"))

    # Act
    violations = scope_violations(tests_root=tests_root)

    # Assert
    assert violations == [
        "tests/aoc_framework holds no integration folder",
        "tests/tools holds no unit folder",
        "tests/tools holds no integration folder",
    ]
