"""Static guards: one module owns the stored files, and no ambient user exists.

The checks parse the source with ``ast`` and look at exact string constants outside
docstrings, so a name built by concatenation would not be seen (the runtime tests in
the registry remain the main safety net).
"""

import ast
from pathlib import Path

import pytest

SRC = Path(__file__).resolve().parents[5] / "src" / "aoc_framework"
FILE_NAMES = {"accounts.json", "tokens.json", "users.json"}
FILE_NAME_OWNERS = {"users/accounts.py", "users/store_core.py"}
AMBIENT = {"AOC_SESSION", "default_user"}


def docstring_nodes(tree: ast.AST) -> set[int]:
    """Return the ids of the constant nodes that are docstrings."""
    found: set[int] = set()
    for node in ast.walk(tree):
        if isinstance(
            node, (ast.Module, ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef)
        ):
            body = node.body
            first = body[0] if body else None
            if (
                isinstance(first, ast.Expr)
                and isinstance(first.value, ast.Constant)
                and isinstance(first.value.value, str)
            ):
                found.add(id(first.value))
    return found


def code_strings(source: str) -> list[str]:
    """Return every string constant in ``source`` that is not a docstring."""
    tree = ast.parse(source)
    skip = docstring_nodes(tree)
    return [
        node.value
        for node in ast.walk(tree)
        if isinstance(node, ast.Constant)
        and isinstance(node.value, str)
        and id(node) not in skip
    ]


def code_names(source: str) -> set[str]:
    """Return every identifier and attribute name used in ``source``."""
    tree = ast.parse(source)
    names = {node.id for node in ast.walk(tree) if isinstance(node, ast.Name)}
    names |= {node.attr for node in ast.walk(tree) if isinstance(node, ast.Attribute)}
    return names


def sources() -> dict[str, str]:
    """Return the relative path and text of every source file of the framework."""
    return {
        str(path.relative_to(SRC)): path.read_text(encoding="utf-8")
        for path in sorted(SRC.rglob("*.py"))
    }


@pytest.mark.unit
def test_the_scanner_sees_a_string_in_code_but_not_in_a_docstring() -> None:
    source = (
        '"""Mentions accounts.json."""\n\n'
        "def f():\n"
        '    """Also accounts.json."""\n'
        '    return "accounts.json"\n'
    )

    assert code_strings(source) == ["accounts.json"]
    assert code_names("x = default_user\ny = a.AOC_SESSION") >= AMBIENT


@pytest.mark.unit
def test_the_stored_file_names_appear_only_in_the_two_owning_modules() -> None:
    offenders = {
        path
        for path, text in sources().items()
        if FILE_NAMES & set(code_strings(text)) and path not in FILE_NAME_OWNERS
    }

    assert offenders == set()
    owners_with_names = {
        path for path, text in sources().items() if FILE_NAMES & set(code_strings(text))
    }
    assert owners_with_names == FILE_NAME_OWNERS


@pytest.mark.unit
def test_only_the_combined_file_module_reads_the_old_files() -> None:
    importers = {
        path
        for path, text in sources().items()
        if "aoc_framework.users.legacy" in text
        and path != "users/legacy.py"
        and any(
            isinstance(node, ast.ImportFrom)
            and node.module == "aoc_framework.users.legacy"
            for node in ast.walk(ast.parse(text))
        )
    }

    assert importers == {"users/accounts.py"}


@pytest.mark.unit
def test_the_old_file_readers_never_write() -> None:
    names = code_names(sources()["users/legacy.py"])

    assert not {"write", "write_text", "write_bytes", "unlink", "replace"} & names


@pytest.mark.unit
def test_no_code_uses_an_ambient_user() -> None:
    offenders = {
        path
        for path, text in sources().items()
        if AMBIENT & (code_names(text) | set(code_strings(text)))
    }

    assert offenders == set()
    assert not hasattr(
        __import__("aoc_framework.users", fromlist=["x"]), "default_user"
    )
