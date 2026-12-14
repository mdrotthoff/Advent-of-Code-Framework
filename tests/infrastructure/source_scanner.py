"""The shared source scanner of the syntax guards (feature 014).

Standard library only. The guard tests of this folder load it by path (the suite runs in
``importlib`` mode, so siblings cannot be imported). It finds the files of a tree and
answers the questions of guard G-0 (the code runs on Python 3.13): where a ``lazy``
import stands, where an ``except`` clause lists several exceptions without parentheses,
and whether a module needs ``from __future__ import annotations``. The import-section
and class-member helpers of guards G-1 and G-2 are added to this module by their
branches, so the rules have one definition.

The module uses none of the forms it looks for, so it also runs on 3.13.
"""

from __future__ import annotations

import ast
import io
import tokenize
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from collections.abc import Iterator
    from pathlib import Path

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
