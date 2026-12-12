"""The style guard's scanner: docstrings and labels of tests, docstrings of BDD steps.

Standard library only. ``tests/infra/unit/test_test_style.py`` loads it by path (the
suite runs in ``importlib`` mode, so siblings cannot be imported). Ruff checks the
annotations; this module checks what Ruff cannot see (the ``# Arrange`` / ``# Act`` /
``# Assert`` comments) and repeats the docstring check so that one legacy list covers
both rules and a message names the test.
"""

import ast
import io
import re
import tokenize
import tomllib
from pathlib import Path
from typing import Any

LEGACY_FILE = "tests/infra/legacy_style.toml"
SCAN_ROOTS = (
    "tests/aoc_framework",
    "tests/tools",
    "tests/bdd",
    "tests/infra",
    "tests/repository",
    "tests/infrastructure",
)
STEP_DECORATORS = frozenset({"given", "when", "then"})
LABEL = re.compile(r"# (Arrange|Act / Assert|Act|Assert)")
NO_DOCSTRING = "no docstring"


def decorator_name(*, decorator: ast.expr) -> str:
    """Return the plain name of a decorator, called or not (``@a.b(x)`` gives ``b``)."""
    target = decorator.func if isinstance(decorator, ast.Call) else decorator
    if isinstance(target, ast.Attribute):
        return target.attr
    return target.id if isinstance(target, ast.Name) else ""


def is_step(*, function: ast.FunctionDef | ast.AsyncFunctionDef) -> bool:
    """Return whether ``function`` is a BDD step (``given``, ``when`` or ``then``)."""
    names = {decorator_name(decorator=item) for item in function.decorator_list}
    return bool(names & STEP_DECORATORS)


def nested_ranges(
    *, function: ast.FunctionDef | ast.AsyncFunctionDef
) -> list[tuple[int, int]]:
    """Return the line ranges of the functions and classes inside ``function``."""
    return [
        (node.lineno, node.end_lineno or node.lineno)
        for node in ast.walk(function)
        if node is not function
        and isinstance(node, ast.FunctionDef | ast.AsyncFunctionDef | ast.ClassDef)
    ]


def own_comments(
    *,
    function: ast.FunctionDef | ast.AsyncFunctionDef,
    comments: list[tuple[int, str]],
) -> list[tuple[int, str]]:
    """Return the comments of ``function``'s own body, not those of nested functions."""
    skipped = nested_ranges(function=function)
    end = function.end_lineno or function.lineno
    return [
        (line, text)
        for line, text in comments
        if function.body[0].lineno <= line <= end
        and not any(start <= line <= stop for start, stop in skipped)
    ]


def labels_are_valid(*, comments: list[tuple[int, str]]) -> bool:
    """Return whether the labels of ``comments`` form valid Arrange/Act/Assert cycles.

    A cycle is ``[Arrange] Act Assert`` or ``[Arrange] Act / Assert``; cycles may
    repeat. ``# Arrange`` may be left out of the first cycle only when its Act label is
    the first comment of the body, so a reader can tell it was left out on purpose.
    """
    labelled = [
        (line, match[1]) for line, text in comments if (match := LABEL.fullmatch(text))
    ]
    names = [name for _, name in labelled]
    position = 0
    first = True
    while position < len(names):
        has_arrange = names[position] == "Arrange"
        position += has_arrange
        if first and not has_arrange and comments[0][0] != labelled[position][0]:
            return False
        if names[position : position + 1] == ["Act / Assert"]:
            position += 1
        elif names[position : position + 2] == ["Act", "Assert"]:
            position += 2
        else:
            return False
        first = False
    return bool(names)


def file_violations(*, source: str, path: str) -> list[str]:
    """Return one message per style problem in ``source``, named ``path::function``.

    Args:
        source: The text of a test file.
        path: Its repository-relative path; a ``bdd`` folder in it makes the BDD steps
            of the file subject to the docstring rule.

    Returns:
        The messages, in file order; empty when the file complies.
    """
    tree = ast.parse(source)
    comments = [
        (token.start[0], token.string.rstrip())
        for token in tokenize.generate_tokens(io.StringIO(source).readline)
        if token.type == tokenize.COMMENT
    ]
    in_bdd = "bdd" in Path(path).parts
    found: list[str] = []

    def visit(*, body: list[ast.stmt]) -> None:
        for node in body:
            if isinstance(node, ast.ClassDef):
                visit(body=node.body)
            elif not isinstance(node, ast.FunctionDef | ast.AsyncFunctionDef):
                continue
            elif is_step(function=node):
                if in_bdd and not ast.get_docstring(node):
                    found.append(f"{path}::{node.name}: {NO_DOCSTRING}")
            elif node.name.startswith("test_"):
                if not ast.get_docstring(node):
                    found.append(f"{path}::{node.name}: {NO_DOCSTRING}")
                own = own_comments(function=node, comments=comments)
                if not labels_are_valid(comments=own):
                    seen = ", ".join(
                        match[1] for _, text in own if (match := LABEL.fullmatch(text))
                    )
                    found.append(
                        f"{path}::{node.name}: labels missing or out of order "
                        f"(found: {seen or 'none'})"
                    )

    visit(body=tree.body)
    return found


def tree_violations(*, root: Path) -> dict[str, list[str]]:
    """Return ``{path: messages}`` for each scanned test file that has problems."""
    result: dict[str, list[str]] = {}
    for scan_root in SCAN_ROOTS:
        for file in sorted((root / scan_root).rglob("test_*.py")):
            relative = file.relative_to(root).as_posix()
            messages = file_violations(
                source=file.read_text(encoding="utf-8"), path=relative
            )
            if messages:
                result[relative] = messages
    return result


def legacy_problems(
    *, root: Path, violations: dict[str, list[str]], legacy: dict[str, Any]
) -> list[str]:
    """Compare the violations with the legacy list and return what is wrong with it.

    A listed file must exist, lie under a scan root, be listed once and still violate;
    an unlisted violation is a failure; the recorded maximum equals the entry count.
    """
    entries = [str(entry["path"]) for entry in legacy.get("entry", [])]
    problems: list[str] = []
    for path in sorted(set(entries)):
        if entries.count(path) > 1:
            problems.append(f"{path}: listed twice in the legacy list")
        if not (root / path).is_file():
            problems.append(f"{path}: listed in the legacy list but does not exist")
        elif not path.startswith(tuple(f"{scan}/" for scan in SCAN_ROOTS)):
            problems.append(
                f"{path}: listed in the legacy list but outside the scan roots"
            )
        elif path not in violations:
            problems.append(f"{path}: complies already, remove its legacy entry")
    for path, messages in violations.items():
        if path not in entries:
            problems.extend(messages)
    if legacy.get("maximum") != len(entries):
        problems.append(
            f"legacy list: the recorded maximum is {legacy.get('maximum')} "
            f"but it has {len(entries)} entries"
        )
    return problems


def problems(*, root: Path) -> list[str]:
    """Run the whole guard on the tree under ``root`` and return its failures."""
    legacy = tomllib.loads((root / LEGACY_FILE).read_text(encoding="utf-8"))
    return legacy_problems(
        root=root, violations=tree_violations(root=root), legacy=legacy
    )
