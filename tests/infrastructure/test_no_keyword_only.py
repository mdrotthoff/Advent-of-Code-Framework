"""Unit tests: no keyword-only parameter anywhere in the framework (FR-001, SC-001).

Every function, method, error class and data class of ``aoc_framework`` takes
positional-or-keyword parameters, public or private, so that an outside caller may pass
arguments by position. The source scan reads ``src/aoc_framework`` with ``ast`` (it
honours ``REPOSITORY_ROOT``); the run-time check inspects the exported names.
"""

from __future__ import annotations

# Standard libraries
import ast
import importlib
import inspect
from typing import TYPE_CHECKING

# Third-party packages
import pytest

# Local application
# None

if TYPE_CHECKING:
    from pathlib import Path

PACKAGES = ("users", "site", "cache")
MARKER = "keyword-only marker (FR-001)"
MINIMUM_FILES = 30


def is_bare_star(*, node: ast.AST) -> bool:
    """Tell whether a function or lambda has keyword-only parameters (a bare ``*``)."""
    if not isinstance(node, ast.FunctionDef | ast.AsyncFunctionDef | ast.Lambda):
        return False
    return bool(node.args.kwonlyargs) and node.args.vararg is None


def has_kw_only_flag(*, node: ast.AST) -> bool:
    """Tell whether a class decorator is a call with ``kw_only=True``."""
    if not isinstance(node, ast.ClassDef):
        return False
    return any(
        isinstance(decorator, ast.Call)
        and any(
            keyword.arg == "kw_only"
            and isinstance(keyword.value, ast.Constant)
            and keyword.value.value is True
            for keyword in decorator.keywords
        )
        for decorator in node.decorator_list
    )


def scan_markers(*, root: Path) -> tuple[int, list[str]]:
    """Return the number of scanned files and one message per keyword-only marker."""
    base = root / "src" / "aoc_framework"
    files = sorted(base.rglob("*.py")) if base.is_dir() else []
    found: list[str] = []
    for path in files:
        relative = path.relative_to(root).as_posix()
        tree = ast.parse(path.read_text(encoding="utf-8"))
        found += [
            f"{relative}:{getattr(node, 'lineno', 0)}: {MARKER}"
            for node in ast.walk(tree)
            if is_bare_star(node=node) or has_kw_only_flag(node=node)
        ]
    return len(files), found


def write(*, root: Path, text: str) -> Path:
    """Write ``text`` as one framework module under ``root`` and return ``root``."""
    path = root / "src" / "aoc_framework" / "planted.py"
    path.parent.mkdir(parents=True)
    path.write_text(text, encoding="utf-8")
    return root


@pytest.mark.infrastructure
@pytest.mark.parametrize(
    "source",
    [
        "def f(*, a):\n    return a\n",
        "def f(a, *, b=1):\n    return a\n",
        "g = lambda *, a: a\n",
        "def outer():\n    def inner(*, a):\n        return a\n    return inner\n",
        "class C:\n    def m(self, *, a):\n        return a\n",
        (
            "from dataclasses import dataclass\n\n\n"
            "@dataclass(frozen=True, kw_only=True)\nclass D:\n    x: int\n"
        ),
    ],
    ids=["function", "after-positional", "lambda", "nested", "method", "dataclass"],
)
def test_a_keyword_only_marker_is_found_with_file_and_line(
    tmp_path: Path, source: str
) -> None:
    """Show that a keyword only marker is found with file and line."""
    # Act
    scanned, found = scan_markers(root=write(root=tmp_path, text=source))

    # Assert
    assert scanned == 1
    assert len(found) == 1
    assert found[0].startswith("src/aoc_framework/planted.py:")
    assert found[0].endswith(MARKER)


@pytest.mark.infrastructure
@pytest.mark.parametrize(
    "source",
    [
        "def f(a, b=1):\n    return a\n",
        "def f(*args, **kwargs):\n    return args\n",
        "def f(*args, a):\n    return a\n",
        (
            "from dataclasses import dataclass\n\n\n@dataclass(frozen=True)\n"
            "class D:\n    x: int\n"
        ),
    ],
    ids=["plain", "variadic", "after-variadic", "dataclass"],
)
def test_ordinary_parameters_are_not_a_marker(tmp_path: Path, source: str) -> None:
    """Show that ordinary parameters are not a marker."""
    # Act
    _scanned, found = scan_markers(root=write(root=tmp_path, text=source))

    # Assert
    assert found == []


@pytest.mark.infrastructure
def test_the_framework_source_has_no_keyword_only_marker(
    repository_root: Path,
) -> None:
    """Show that the framework source has no keyword only marker."""
    # Act
    scanned, found = scan_markers(root=repository_root)

    # Assert
    assert scanned >= MINIMUM_FILES
    assert found == []


def public_callables() -> list[tuple[str, object]]:
    """Return every exported function and class, and the public methods of classes."""
    found: list[tuple[str, object]] = []
    for package in PACKAGES:
        module = importlib.import_module(f"aoc_framework.{package}")
        for name in module.__all__:
            item = getattr(module, name)
            if inspect.isfunction(item):
                found.append((f"{package}.{name}", item))
            elif inspect.isclass(item):
                found.append((f"{package}.{name}", item))
                found += [
                    (f"{package}.{name}.{method_name}", method)
                    for method_name, method in inspect.getmembers(
                        item, inspect.isfunction
                    )
                    if not method_name.startswith("_")
                    and method.__module__ == (item.__module__)
                ]
    return found


@pytest.mark.infrastructure
def test_no_exported_function_method_or_constructor_has_a_keyword_only_parameter() -> (
    None
):
    """Show that no exported callable has a keyword only parameter."""
    # Arrange
    offenders = []
    checked = 0

    # Act
    for name, item in public_callables():
        try:
            signature = inspect.signature(item)  # type: ignore[arg-type]  # item is any callable
        except (ValueError, TypeError):
            continue  # a class whose constructor has no Python signature
        checked += 1
        offenders += [
            f"{name}({parameter.name})"
            for parameter in signature.parameters.values()
            if parameter.kind is inspect.Parameter.KEYWORD_ONLY
        ]

    # Assert
    assert checked >= 60
    assert offenders == []
