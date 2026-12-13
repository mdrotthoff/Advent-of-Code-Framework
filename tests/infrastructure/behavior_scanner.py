"""The behavior-file guard's scanner: files for modules, and tests named in rows.

Standard library only. ``tests/infrastructure/test_behavior_files.py`` loads it by path
(the suite runs in ``importlib`` mode, so siblings cannot be imported). It maps every
in-scope source module to ``behavior/<path without .py>.md``, reports a module without
a file and a file without a module, and checks that every table row of a behavior file
names at least one test. A legacy list names the modules whose files are not written
yet; it can only shrink.
"""

import re
import tomllib
from typing import Any
lazy from pathlib import Path

LEGACY_FILE = "tests/infrastructure/legacy_behavior.toml"
SOURCE_ROOTS = ("src/aoc_framework", "tools")
BEHAVIOR_ROOT = "behavior"
UNESCAPED_PIPE = re.compile(r"(?<!\\)\|")
SEPARATOR_ROW = re.compile(r"^\|[\s:|-]+\|\s*$")
TEST_NAME = re.compile(r"\btest_\w+")


def in_scope_modules(*, root: Path) -> list[str]:
    """List the modules that need a behavior file, as sorted repository paths.

    Every ``.py`` file under ``src/aoc_framework`` and ``tools``, except an
    ``__init__.py`` that holds nothing.
    """
    found: list[str] = []
    for source_root in SOURCE_ROOTS:
        for file in (root / source_root).rglob("*.py"):
            if "__pycache__" in file.parts:
                continue
            if file.name == "__init__.py" and not file.read_text("utf-8").strip():
                continue
            found.append(file.relative_to(root).as_posix())
    return sorted(found)


def behavior_path(*, module: str) -> str:
    """Return the behavior file of ``module``: ``behavior/<path without .py>.md``."""
    return f"{BEHAVIOR_ROOT}/{module.removesuffix('.py')}.md"


def split_row(*, line: str) -> list[str]:
    """Split one table row into stripped cells; an escaped pipe stays in its cell."""
    cells = [cell.strip() for cell in UNESCAPED_PIPE.split(line.strip())]
    return cells[1:-1]


def table_problems(*, text: str, path: str) -> list[str]:
    """Return what is wrong with the tables of one behavior file.

    Every table needs a ``tests`` column, and every row of it must name a test
    (``test_`` followed by a name; ``test_x (xfail #12)`` counts).
    """
    lines = text.splitlines()
    messages: list[str] = []
    index = 0
    while index < len(lines):
        is_table = (
            lines[index].startswith("|")
            and index + 1 < len(lines)
            and SEPARATOR_ROW.match(lines[index + 1]) is not None
        )
        if not is_table:
            index += 1
            continue
        header = [cell.lower() for cell in split_row(line=lines[index])]
        index += 2
        rows: list[list[str]] = []
        while index < len(lines) and lines[index].startswith("|"):
            rows.append(split_row(line=lines[index]))
            index += 1
        if "tests" not in header:
            messages.append(f"{path}: table without a Tests column")
            continue
        column = header.index("tests")
        messages.extend(
            f'{path}: row "{row[0]}" names no test'
            for row in rows
            if column >= len(row) or TEST_NAME.search(row[column]) is None
        )
    return messages


def legacy_problems(
    *, root: Path, modules: list[str], legacy: dict[str, Any]
) -> list[str]:
    """Compare the legacy list with the tree and return what is wrong with it.

    A listed module must be in scope, listed once and still without a file; the
    recorded maximum equals the entry count.
    """
    entries = [str(entry["module"]) for entry in legacy.get("entry", [])]
    messages: list[str] = []
    for module in sorted(set(entries)):
        if entries.count(module) > 1:
            messages.append(f"{module}: listed twice in the legacy list")
        if module not in modules:
            messages.append(f"{module}: listed in the legacy list but is not in scope")
        elif (root / behavior_path(module=module)).is_file():
            messages.append(f"{module}: covered already, remove its legacy entry")
    if legacy.get("maximum") != len(entries):
        messages.append(
            f"legacy list: the recorded maximum is {legacy.get('maximum')} "
            f"but it has {len(entries)} entries"
        )
    return messages


def problems(*, root: Path) -> list[str]:
    """Run the whole guard on the tree under ``root`` and return its failures."""
    legacy = tomllib.loads((root / LEGACY_FILE).read_text(encoding="utf-8"))
    listed = {str(entry["module"]) for entry in legacy.get("entry", [])}
    modules = in_scope_modules(root=root)
    expected = {behavior_path(module=module): module for module in modules}
    files = sorted(
        file.relative_to(root).as_posix()
        for file in (root / BEHAVIOR_ROOT).rglob("*.md")
    )
    messages = [
        f"missing behavior file for {module}"
        for path, module in expected.items()
        if path not in files and module not in listed
    ]
    messages.extend(
        f"orphan behavior file {path}" for path in files if path not in expected
    )
    for path in files:
        if path in expected:
            text = (root / path).read_text(encoding="utf-8")
            messages.extend(table_problems(text=text, path=path))
    messages.extend(legacy_problems(root=root, modules=modules, legacy=legacy))
    return messages
