"""The shared source scanner of the syntax guards (feature 014).

Standard library only. The guard tests of this folder load it by path (the suite runs in
``importlib`` mode, so siblings cannot be imported). It finds the files of a tree and
answers the questions of guard G-0 (the code runs on Python 3.13): where a ``lazy``
import stands, where an ``except`` clause lists several exceptions without parentheses,
and whether a module needs ``from __future__ import annotations``. The import-section
and class-member helpers of guards G-1 and G-2 are added to this module by their
branches, so the rules have one definition. Guard G-1 (the three import sections) is
here too: :func:`section_layout` is the one definition of "section" that the guard and
the one-off insert script share.

The module uses none of the forms it looks for, so it also runs on 3.13.
"""

from __future__ import annotations

# Standard libraries
import ast
import io
import sys
import tokenize
from typing import TYPE_CHECKING, NamedTuple

# Third-party packages
# None

# Local application
# None

if TYPE_CHECKING:
    from collections.abc import Iterator
    from pathlib import Path

# The three import sections of a module, in order, and the marker of an empty one.
SECTION_LABELS = (
    "# Standard libraries",
    "# Third-party packages",
    "# Local application",
)
EMPTY_MARKER = "# None"
# A module may import after code only when it says so for the whole file; the one case
# is the module that configures aocd before it imports it.
LATE_IMPORT_MARKER = "# ruff: noqa: E402"
# The top-level packages of this repository: the "local application" group.
LOCAL_PACKAGES = frozenset({"aoc_framework", "tools", "tests"})

# Tokens that may stand in front of the first token of a statement.
LINE_STARTS = frozenset(
    {
        tokenize.NEWLINE,
        tokenize.NL,
        tokenize.INDENT,
        tokenize.DEDENT,
        tokenize.ENCODING,
        tokenize.COMMENT,
    }
)


def source_files(*, root: Path, trees: tuple[str, ...]) -> list[Path]:
    """List the ``.py`` files under the ``trees`` of ``root``, sorted, no caches."""
    found: list[Path] = []
    for tree in trees:
        found.extend(
            file
            for file in (root / tree).rglob("*.py")
            if "__pycache__" not in file.parts
        )
    return sorted(found)


def lazy_import_lines(*, source: str) -> list[int]:
    """Return the line of every ``lazy`` import statement in ``source``.

    The keyword counts only as the first token of a statement and only when an
    ``import`` or ``from`` follows, so a name, a comment or a string is not matched.
    """
    found: list[int] = []
    previous = tokenize.ENCODING
    pending: tokenize.TokenInfo | None = None
    for token in tokenize.generate_tokens(io.StringIO(source).readline):
        if pending is not None:
            if token.type == tokenize.NAME and token.string in {"import", "from"}:
                found.append(pending.start[0])
            pending = None
        elif (
            token.type == tokenize.NAME
            and token.string == "lazy"
            and previous in LINE_STARTS
        ):
            pending = token
        if token.type not in {tokenize.COMMENT, tokenize.NL}:
            previous = token.type
    return found


def bare_except_lines(*, source: str) -> list[int]:
    """Return the line of every ``except A, B:`` clause without parentheses.

    A tuple written in parentheses starts with ``(`` at its ``col_offset``; one that
    does not is reported. A file that does not parse is reported at the line of the
    error, because on this interpreter it cannot be read as a whole.
    """
    try:
        tree = ast.parse(source)
    except SyntaxError as error:
        return [error.lineno or 1]
    lines = source.splitlines()
    return sorted(
        node.type.lineno
        for node in ast.walk(tree)
        if isinstance(node, ast.ExceptHandler)
        and isinstance(node.type, ast.Tuple)
        and not lines[node.type.lineno - 1][node.type.col_offset :].startswith("(")
    )


def has_future_import(*, source: str) -> bool:
    """Tell whether the module starts with ``from __future__ import annotations``."""
    try:
        tree = ast.parse(source)
    except SyntaxError:
        return False
    return any(
        isinstance(node, ast.ImportFrom)
        and node.module == "__future__"
        and any(alias.name == "annotations" for alias in node.names)
        for node in tree.body
    )


def needs_future_import(*, source: str) -> bool:
    """Tell whether the module needs ``from __future__ import annotations``.

    It does when it has a ``TYPE_CHECKING`` block, or when an unquoted annotation
    names a class of the same module that is defined at or after the annotation, or
    whose body holds the annotation (a self-reference): on 3.13 such a name is not
    bound yet when the annotation is evaluated.
    """
    try:
        tree = ast.parse(source)
    except SyntaxError:
        return False
    if any(_is_type_checking_block(node=node) for node in tree.body):
        return True
    classes = {
        node.name: node
        for node in ast.walk(tree)
        if isinstance(node, ast.ClassDef) and node in tree.body
    }
    for annotation in _annotations(tree=tree):
        for name in ast.walk(annotation):
            owner = classes.get(name.id) if isinstance(name, ast.Name) else None
            if owner is not None and _binds_later(owner=owner, annotation=annotation):
                return True
    return False


def _is_type_checking_block(*, node: ast.stmt) -> bool:
    """Tell whether ``node`` is an ``if TYPE_CHECKING:`` block (also ``typing.``)."""
    if not isinstance(node, ast.If):
        return False
    test = node.test
    return (isinstance(test, ast.Name) and test.id == "TYPE_CHECKING") or (
        isinstance(test, ast.Attribute) and test.attr == "TYPE_CHECKING"
    )


def _binds_later(*, owner: ast.ClassDef, annotation: ast.expr) -> bool:
    """Tell whether class ``owner`` is not bound yet where ``annotation`` stands."""
    # An annotation before the class, or inside its body, sees the name unbound.
    return annotation.lineno <= (owner.end_lineno or owner.lineno)


def _annotations(*, tree: ast.Module) -> Iterator[ast.expr]:
    """Yield every unquoted annotation of a function, argument or variable."""
    for node in ast.walk(tree):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            arguments = node.args
            every = [
                *arguments.posonlyargs,
                *arguments.args,
                *arguments.kwonlyargs,
                arguments.vararg,
                arguments.kwarg,
            ]
            for argument in every:
                if argument is not None and argument.annotation is not None:
                    yield argument.annotation
            if node.returns is not None:
                yield node.returns
        elif isinstance(node, ast.AnnAssign):
            yield node.annotation


class ImportEntry(NamedTuple):
    """One top-level import statement: its group (0, 1, 2), lines and module name.

    A named tuple, not a dataclass: the module is loaded by path and is not in
    ``sys.modules``, where a dataclass of 3.13 looks up its string annotations.
    """

    group: int
    first: int
    last: int
    module: str


class SectionLayout(NamedTuple):
    """Where the import sections of a module stand.

    ``start`` is the first line after the docstring and the ``__future__`` imports,
    ``end`` the line of the first statement that is not an import (or one past the last
    line), so the section comments lie in ``start`` to ``end - 1``. ``imports`` are the
    leading top-level imports, ``late`` the lines of top-level imports that come after
    code, and ``has_imports`` tells whether the module imports anything but
    ``__future__`` anywhere (a function-level import counts).
    """

    start: int
    end: int
    imports: list[ImportEntry]
    late: list[tuple[int, str]]
    has_imports: bool


def import_group(*, node: ast.Import | ast.ImportFrom) -> tuple[int, str]:
    """Return the group (0 standard, 1 third-party, 2 local) and name of an import."""
    if isinstance(node, ast.ImportFrom):
        if node.level:
            return 2, "." * node.level + (node.module or "")
        name = node.module or ""
    else:
        name = node.names[0].name
    top = name.split(".")[0]
    if top in LOCAL_PACKAGES:
        return 2, name
    return (0 if top in sys.stdlib_module_names else 1), name


def section_layout(*, source: str) -> SectionLayout:
    """Return the :class:`SectionLayout` of ``source`` (raises ``SyntaxError``)."""
    tree = ast.parse(source)
    body = list(tree.body)
    index = 1 if body and _is_docstring(node=body[0]) else 0
    while index < len(body) and _is_future(node=body[index]):
        index += 1
    start = (body[index - 1].end_lineno or 0) + 1 if index else 1
    imports: list[ImportEntry] = []
    late: list[tuple[int, str]] = []
    end = len(source.splitlines()) + 1
    seen_code = False
    for node in body[index:]:
        if isinstance(node, (ast.Import, ast.ImportFrom)):
            group, name = import_group(node=node)
            if seen_code:
                late.append((node.lineno, name))
            else:
                imports.append(
                    ImportEntry(
                        group, node.lineno, node.end_lineno or node.lineno, name
                    )
                )
        elif not seen_code:
            seen_code = True
            decorators = getattr(node, "decorator_list", [])
            end = min([node.lineno, *(item.lineno for item in decorators)])
    has_imports = any(
        isinstance(node, (ast.Import, ast.ImportFrom)) and not _is_future(node=node)
        for node in ast.walk(tree)
    )
    return SectionLayout(start, end, imports, late, has_imports)


def import_section_problems(*, source: str) -> list[tuple[int, str]]:
    """Return ``(line, message)`` for every way ``source`` breaks guard G-1."""
    try:
        layout = section_layout(source=source)
    except SyntaxError as error:
        return [(error.lineno or 1, "does not parse")]
    lines = source.splitlines()
    problems = [
        (line, f"import after code: {name!r}")
        for line, name in layout.late
        if not allows_late_imports(source=source)
    ]
    region = range(layout.start, layout.end)
    found = {
        label: [number for number in region if lines[number - 1] == label]
        for label in SECTION_LABELS
    }
    if not layout.has_imports:
        if any(found.values()):
            problems.append(
                (layout.start, "section comments in a module without imports")
            )
        return problems
    for label, positions in found.items():
        if not positions:
            problems.append((layout.start, f"missing section comment {label!r}"))
        elif len(positions) > 1:
            problems.append((positions[1], f"section comment {label!r} appears twice"))
    if any(len(positions) != 1 for positions in found.values()):
        return problems
    where = [found[label][0] for label in SECTION_LABELS]
    if where != sorted(where):
        return [*problems, (where[0], "section comments are out of order")]
    problems += _misplaced_imports(layout=layout, where=where)
    problems += _marker_problems(layout=layout, where=where, lines=lines)
    return sorted(problems)


def allows_late_imports(*, source: str) -> bool:
    """Tell whether the module carries the file-level marker for imports after code."""
    return any(line.startswith(LATE_IMPORT_MARKER) for line in source.splitlines())


def _misplaced_imports(
    *, layout: SectionLayout, where: list[int]
) -> list[tuple[int, str]]:
    """Return the imports that stand under the wrong section comment."""
    limits = [*where[1:], layout.end]
    return [
        (entry.first, f"{entry.module!r} belongs under {SECTION_LABELS[entry.group]!r}")
        for entry in layout.imports
        if not where[entry.group] < entry.first < limits[entry.group]
    ]


def _marker_problems(
    *, layout: SectionLayout, where: list[int], lines: list[str]
) -> list[tuple[int, str]]:
    """Return the empty sections without ``# None`` and ``# None`` where imports are."""
    problems: list[tuple[int, str]] = []
    for group, label in enumerate(SECTION_LABELS):
        below = lines[where[group]] if where[group] < len(lines) else ""
        members = [entry for entry in layout.imports if entry.group == group]
        if not members and below != EMPTY_MARKER:
            problems.append(
                (where[group], f"empty section {label!r} lacks {EMPTY_MARKER!r}")
            )
        elif members and below == EMPTY_MARKER:
            problems.append(
                (
                    where[group] + 1,
                    f"{EMPTY_MARKER!r} stands in the non-empty section {label!r}",
                )
            )
    return problems


def _is_docstring(*, node: ast.stmt) -> bool:
    """Tell whether ``node`` is a string expression statement (a docstring)."""
    return (
        isinstance(node, ast.Expr)
        and isinstance(node.value, ast.Constant)
        and isinstance(node.value.value, str)
    )


def _is_future(*, node: ast.stmt) -> bool:
    """Tell whether ``node`` is a ``from __future__ import`` statement."""
    return isinstance(node, ast.ImportFrom) and node.module == "__future__"
