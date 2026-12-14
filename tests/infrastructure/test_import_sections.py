"""Unit tests: guard G-1, every module has the three import sections (feature 014).

The contract is ``specs/014-python-standards/contracts/guards.md``. After the docstring
(and a ``from __future__`` line) a module that imports anything has the comments
``# Standard libraries``, ``# Third-party packages`` and ``# Local application`` in this
order, each followed by its imports or by ``# None``. The guard scans
``src/aoc_framework``, ``tools``, ``tests/aoc_framework`` and ``tests/tools`` (the rest
of ``tests`` joins it in the same feature 014-009); the rules
are those of ``source_scanner.py``, shared with the one-off script that inserted the
comments. Each rule is proved by planting a violation in a temporary copy of the tree,
never in the working tree.
"""

from __future__ import annotations

import shutil
from typing import TYPE_CHECKING

import pytest

if TYPE_CHECKING:
    from pathlib import Path
    from types import ModuleType

SCANNED = ("src/aoc_framework", "tools", "tests/aoc_framework", "tests/tools")
PLANTED = {
    "missing": '"""Doc."""\n\nimport os\n\nX = os\n',
    "wrong-comment": (
        '"""Doc."""\n\n'
        "# Standard libraries\nimport os\nimport pytest\n\n"
        "# Third-party packages\n# None\n"
        "# Local application\n# None\n\nX = os, pytest\n"
    ),
    "no-marker": (
        '"""Doc."""\n\n'
        "# Standard libraries\nimport os\n\n"
        "# Third-party packages\n"
        "# Local application\n# None\n\nX = os\n"
    ),
}
EXPECTED = {
    "missing": "missing section comment",
    "wrong-comment": "belongs under",
    "no-marker": "lacks '# None'",
}


def problems(
    *, scanner: ModuleType, root: Path, trees: tuple[str, ...] = SCANNED
) -> list[str]:
    """Return one ``file:line: G-1 message`` per violation of guard G-1 in ``trees``."""
    files = scanner.source_files(root=root, trees=trees)
    if not files:
        return ["G-1 found no file to scan"]
    return [
        f"{file.relative_to(root).as_posix()}:{line}: G-1 {message}"
        for file in files
        for line, message in scanner.import_section_problems(
            source=file.read_text(encoding="utf-8")
        )
    ]


@pytest.mark.infrastructure
def test_the_scanned_trees_have_the_three_import_sections(
    repository_root: Path, source_scanner: ModuleType
) -> None:
    """Show that every scanned module has its import sections in order."""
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
    assert found == ["G-1 found no file to scan"]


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
    planted = [line for line in found if "planted_module" in line]
    assert planted
    assert any(EXPECTED[rule] in line for line in planted)
    assert len(planted) == len(found)
