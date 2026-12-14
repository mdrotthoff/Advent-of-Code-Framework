"""Unit tests: guard G-0, the code runs on Python 3.13 (feature 014).

The contract is ``specs/014-python-standards/contracts/guards.md``. The guard scans
``src/aoc_framework``, ``tools`` and the whole of ``tests`` for three things: no
``lazy`` import, no ``except A, B:`` without parentheses, and
``from __future__ import annotations`` in every module whose annotations need it.
Each rule is proved by planting a violation in a temporary copy of the tree, never in
the working tree. The banned forms are built by concatenation, so this file never uses
one.
"""

from __future__ import annotations

# Standard libraries
import shutil
from typing import TYPE_CHECKING

# Third-party packages
import pytest

# Local application
# None

if TYPE_CHECKING:
    from pathlib import Path
    from types import ModuleType

SCANNED = ("src/aoc_framework", "tools", "tests")
LAZY = "la" + "zy"
PLANTED = {
    "lazy": f"{LAZY} import os\n",
    "except": "try:\n    pass\nexcept OSError, ValueError:\n    pass\n",
    "future": (
        "from typing import TYPE_CHECKING\n\nif TYPE_CHECKING:\n    import os\n"
    ),
}
EXPECTED_MESSAGE = {
    "lazy": "G-0 lazy import",
    "except": "G-0 except clause without parentheses",
    "future": "G-0 missing from __future__ import annotations",
}


def problems(
    *, scanner: ModuleType, root: Path, trees: tuple[str, ...] = SCANNED
) -> list[str]:
    """Return one ``file:line: message`` per violation of guard G-0 under ``trees``."""
    files = scanner.source_files(root=root, trees=trees)
    if not files:
        return ["G-0 found no file to scan"]
    found: list[str] = []
    for file in files:
        source = file.read_text(encoding="utf-8")
        name = file.relative_to(root).as_posix()
        lazy_lines = scanner.lazy_import_lines(source=source)
        found += [f"{name}:{line}: {EXPECTED_MESSAGE['lazy']}" for line in lazy_lines]
        # On 3.13 and 3.14 a `lazy` import is a syntax error that stops the parse, so
        # the except check (which parses) would repeat it as a second, wrong finding.
        if not lazy_lines:
            found += [
                f"{name}:{line}: {EXPECTED_MESSAGE['except']}"
                for line in scanner.bare_except_lines(source=source)
            ]
        if scanner.needs_future_import(source=source) and not scanner.has_future_import(
            source=source
        ):
            found.append(f"{name}:1: {EXPECTED_MESSAGE['future']}")
    return found


def copy_tree(*, root: Path, target: Path) -> None:
    """Copy the scanned trees of ``root`` under ``target`` without caches."""
    for tree in SCANNED:
        shutil.copytree(
            root / tree,
            target / tree,
            ignore=shutil.ignore_patterns("__pycache__"),
        )


@pytest.mark.infrastructure
def test_the_scanned_trees_have_no_newer_syntax(
    repository_root: Path, source_scanner: ModuleType
) -> None:
    """Show that the scanned trees use no newer syntax and import the future flag."""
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
def test_a_tree_without_files_fails(source_scanner: ModuleType, tmp_path: Path) -> None:
    """Show that a tree without files fails instead of passing."""
    # Act
    found = problems(scanner=source_scanner, root=tmp_path)

    # Assert
    assert found == ["G-0 found no file to scan"]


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
    copy_tree(root=repository_root, target=tmp_path)
    planted = tmp_path / tree / "planted_module.py"
    planted.write_text(PLANTED[rule], encoding="utf-8")

    # Act
    found = problems(scanner=source_scanner, root=tmp_path)

    # Assert
    assert [line for line in found if "planted_module" in line]
    assert all(EXPECTED_MESSAGE[rule] in line for line in found)
    assert len(found) == 1
