"""Unit tests: guard G-2, every production class has its members in order (feature 014).

The contract is ``specs/014-python-standards/contracts/guards.md``. A class of
``src/aoc_framework`` or ``tools`` that defines a method keeps its docstring, fields,
``__slots__`` and nested classes first. Its methods follow in five groups, each opened
by its comment and alphabetized: ``# Initialization``, ``# Public methods``,
``# Properties``, ``# Private methods`` and ``# Dunder methods``. A group without a
member has no comment. A class with only fields or a docstring is not scanned, and test
classes are not scanned at all. The rules are those of ``source_scanner.py``, shared
with the one-off script that ordered the classes. Each rule is proved by planting a
violation in a temporary copy of each tree, never in the working tree.
"""

from __future__ import annotations

# Standard libraries
import ast
import shutil
from typing import TYPE_CHECKING

# Third-party packages
import pytest

# Local application
# None

if TYPE_CHECKING:
    from pathlib import Path
    from types import ModuleType

SCANNED = ("src/aoc_framework", "tools")
PLANTED = {
    "missing": (
        '"""Doc."""\n\n\nclass Planted:\n    """Doc."""\n\n'
        "    def run(self) -> None:\n        pass\n"
    ),
    "out-of-order": (
        '"""Doc."""\n\n\nclass Planted:\n    """Doc."""\n\n'
        "    # Private methods\n    def _b(self) -> None:\n        pass\n\n"
        "    # Public methods\n    def a(self) -> None:\n        pass\n"
    ),
    "not-alphabetized": (
        '"""Doc."""\n\n\nclass Planted:\n    """Doc."""\n\n'
        "    # Public methods\n    def b(self) -> None:\n        pass\n\n"
        "    def a(self) -> None:\n        pass\n"
    ),
    "field-after-method": (
        '"""Doc."""\n\n\nclass Planted:\n    """Doc."""\n\n'
        "    # Public methods\n    def a(self) -> None:\n        pass\n\n"
        "    late: int = 1\n"
    ),
}
EXPECTED = {
    "missing": "missing section comment '# Public methods'",
    "out-of-order": "is out of order",
    "not-alphabetized": "is out of order",
    "field-after-method": "statement after the first method",
}


def problems(
    *, scanner: ModuleType, root: Path, trees: tuple[str, ...] = SCANNED
) -> list[str]:
    """Return one ``file:line: G-2 message`` per violation of guard G-2 in ``trees``."""
    files = scanner.source_files(root=root, trees=trees)
    if not files:
        return ["G-2 found no file to scan"]
    return [
        f"{file.relative_to(root).as_posix()}:{line}: G-2 {message}"
        for file in files
        for line, message in scanner.class_layout_problems(
            source=file.read_text(encoding="utf-8")
        )
    ]


@pytest.mark.infrastructure
def test_the_production_classes_keep_their_members_in_order(
    repository_root: Path, source_scanner: ModuleType
) -> None:
    """Show that every production class has its sections, in order and alphabetized."""
    # Act
    found = problems(scanner=source_scanner, root=repository_root)

    # Assert
    assert found == []


@pytest.mark.infrastructure
def test_the_guard_finds_files_to_scan(
    repository_root: Path, source_scanner: ModuleType
) -> None:
    """Show that the guard finds files to scan, so a moved folder cannot pass."""
    # Act
    files = source_scanner.source_files(root=repository_root, trees=SCANNED)

    # Assert
    assert len(files) > 40


@pytest.mark.infrastructure
def test_the_guard_selects_the_production_classes_with_a_method(
    repository_root: Path, source_scanner: ModuleType
) -> None:
    """Show that the guard has classes to check, so it cannot pass on nothing."""
    # Arrange
    files = source_scanner.source_files(root=repository_root, trees=SCANNED)

    # Act
    selected = [
        node
        for file in files
        for node in source_scanner.layout_classes(
            tree=ast.parse(file.read_text(encoding="utf-8"))
        )
    ]

    # Assert
    assert len(selected) >= 60


@pytest.mark.infrastructure
def test_a_tree_without_files_fails(source_scanner: ModuleType, tmp_path: Path) -> None:
    """Show that a tree without files fails instead of passing."""
    # Act
    found = problems(scanner=source_scanner, root=tmp_path)

    # Assert
    assert found == ["G-2 found no file to scan"]


@pytest.mark.infrastructure
@pytest.mark.parametrize("tree", SCANNED)
@pytest.mark.parametrize("rule", sorted(PLANTED))
def test_a_planted_violation_in_each_tree_is_reported(
    repository_root: Path,
    source_scanner: ModuleType,
    tmp_path: Path,
    tree: str,
    rule: str,
) -> None:
    """Show that a violation planted in a copy of each tree is reported."""
    # Arrange
    for scanned in SCANNED:
        shutil.copytree(
            repository_root / scanned,
            tmp_path / scanned,
            ignore=shutil.ignore_patterns("__pycache__"),
        )
    (tmp_path / tree / "planted_module.py").write_text(PLANTED[rule], encoding="utf-8")

    # Act
    found = problems(scanner=source_scanner, root=tmp_path)

    # Assert
    planted = [line for line in found if "planted_module.py" in line]
    assert planted
    assert any(EXPECTED[rule] in line for line in planted)
    assert len(planted) == len(found)
