"""AST scanners for the framework boundary guards (feature 005, user story 1).

Rules checked on ``src/aoc_framework`` (B1 to B5) and on ``tests/aoc_framework``,
``tests/bdd`` and ``tests/support`` (T1, T2) are described in
``specs/005-installable-framework/contracts/boundary-rules.md``. The scanner only
parses files, it never imports them. This is a plain module: the package conftest (and
``tests/infrastructure``) load it by path.

The ``allow`` argument is the loaded ``allowlists`` module (or any object with the same
attributes): ``THIRD_PARTY``, ``THIRD_PARTY_EXCEPTIONS``, ``REFERENCES``,
``DYNAMIC_SITES`` and ``TEST_EXCEPTIONS``. Entries are keyed by files relative to the
scanned ``src/aoc_framework`` folder (source entries) or to ``tests/`` (test
exceptions, for example ``aoc_framework/users/paths/unit/test_paths.py``).
"""

# Standard libraries
import ast
import sys
from collections.abc import Iterator
from dataclasses import dataclass, field
from pathlib import Path
from typing import Protocol

# Third-party packages
# None

# Local application
# None

HINT = "see tests/aoc_framework/package/allowlists.py"
TEST_ROOTS = ("aoc_framework", "bdd", "support")
FORBIDDEN_TOP_LEVEL = frozenset({"aoc", "utils", "tools"})
# The patterns are searched for, never opened: "/tmp" here is not a temporary file.
STRING_PATTERNS = (
    "pyproject.toml",
    "/etc",
    "/usr",
    "/home",
    "/tmp",  # noqa: S108  # a path string, not a temp file
    "~",
    "XDG_",
)
DOTTED_PATTERNS = ("Path.home", "Path.cwd", "os.getcwd")
HOME_SUBSCRIPT = 'os.environ["HOME"]'
IMPORT_CALLS = frozenset({"importlib.import_module", "__import__"})
OTHER_DYNAMIC_CALLS = frozenset(
    {"importlib.util.spec_from_file_location", "exec", "eval"}
)
PROCESS_CALLS = frozenset({"os.system", "os.popen"})
Used = set[tuple[str, object]]


class AllowLists(Protocol):
    """The allow-lists a scan reads: the ``allowlists`` module or any object like it."""

    THIRD_PARTY: frozenset[str]
    THIRD_PARTY_EXCEPTIONS: dict[tuple[str, str], str]
    REFERENCES: dict[tuple[str, str], str]
    DYNAMIC_SITES: dict[str, str]
    TEST_EXCEPTIONS: dict[str, str]


@dataclass(frozen=True)
class Violation:
    """One broken rule: the file (relative), the line, the rule id and the full text."""

    file: str
    line: int
    rule: str
    message: str


@dataclass(frozen=True)
class ImportRecord:
    """One absolute import: the file (relative), the line and the top-level module."""

    file: str
    line: int
    module: str


@dataclass
class _Outcome:
    """Violations found in one scan and the allow-list entries that it used."""

    violations: list[Violation] = field(default_factory=list)
    used: Used = field(default_factory=set)

    def add(self, *, file: str, line: int, rule: str, text: str) -> None:
        """Record a violation with the standard ``<file>:<line>: <text>`` message."""
        self.violations.append(
            Violation(file=file, line=line, rule=rule, message=f"{file}:{line}: {text}")
        )


def source_files(*, root: Path) -> list[Path]:
    """Return every module of ``src/aoc_framework`` under ``root``, sorted."""
    return _python_files(base=root / "src" / "aoc_framework")


def test_files(*, root: Path) -> list[Path]:
    """Return the scanned test modules and support modules of ``tests/``, sorted.

    ``tests/aoc_framework`` and ``tests/bdd`` give their test modules and conftests;
    ``tests/support`` gives every module. The guard's own folder
    ``tests/aoc_framework/package`` is skipped: it holds planted sample text.
    """
    base = root / "tests"
    files: list[Path] = []
    for folder in TEST_ROOTS:
        for path in _python_files(base=base / folder):
            parts = path.relative_to(base).parts
            if parts[:2] == ("aoc_framework", "package"):
                continue
            if folder == "support" or (
                path.name.startswith("test_") or path.name == "conftest.py"
            ):
                files.append(path)
    return sorted(files)


def scan_source(*, root: Path, allow: AllowLists) -> list[Violation]:
    """Check ``src/aoc_framework`` under ``root`` against rules B1 to B5."""
    return _analyze_source(root=root, allow=allow).violations


def scan_tests(*, root: Path, allow: AllowLists) -> list[Violation]:
    """Check ``tests/aoc_framework``, ``bdd`` and ``support`` against T1 and T2."""
    return _analyze_tests(root=root, allow=allow).violations


def imports(*, root: Path) -> list[ImportRecord]:
    """List the absolute imports of ``src/aoc_framework`` (used by rule B6)."""
    base = root / "src" / "aoc_framework"
    records = []
    for path in source_files(root=root):
        rel = path.relative_to(base).as_posix()
        tree = _parse(path=path)
        records.extend(
            ImportRecord(file=rel, line=line, module=name.split(".")[0])
            for line, level, name in _module_references(tree=tree)
            if level == 0
        )
    return sorted(records, key=lambda item: (item.file, item.line, item.module))


def stale_entries(*, root: Path, allow: AllowLists) -> list[str]:
    """Return a message for every allow-list entry that nothing uses any more."""
    used = _analyze_source(root=root, allow=allow).used
    used |= _analyze_tests(root=root, allow=allow).used
    entries: Used = set()
    entries |= {("third party", name) for name in allow.THIRD_PARTY}
    entries |= {("third party in file", key) for key in allow.THIRD_PARTY_EXCEPTIONS}
    entries |= {("reference", key) for key in allow.REFERENCES}
    entries |= {("dynamic site", key) for key in allow.DYNAMIC_SITES}
    entries |= {("test exception", key) for key in allow.TEST_EXCEPTIONS}
    return [
        f"stale allow-list entry ({kind}) {key!r}: delete it from "
        "tests/aoc_framework/package/allowlists.py"
        for kind, key in sorted(entries - used, key=repr)
    ]


def _python_files(*, base: Path) -> list[Path]:
    """Return the sorted ``.py`` files below ``base``, skipping caches."""
    return sorted(
        path for path in base.rglob("*.py") if "__pycache__" not in path.parts
    )


def _parse(*, path: Path) -> ast.Module:
    """Parse one file."""
    return ast.parse(path.read_text(encoding="utf-8"), filename=str(path))


def _docstring_ids(*, tree: ast.AST) -> set[int]:
    """Return ``id()`` of every constant node that is a docstring."""
    found: set[int] = set()
    for node in ast.walk(tree):
        if isinstance(
            node, ast.Module | ast.ClassDef | ast.FunctionDef | ast.AsyncFunctionDef
        ):
            first = node.body[0] if node.body else None
            if (
                isinstance(first, ast.Expr)
                and isinstance(first.value, ast.Constant)
                and isinstance(first.value.value, str)
            ):
                found.add(id(first.value))
    return found


def _dotted_name(*, node: ast.AST) -> str | None:
    """Return ``a.b.c`` for a chain of names and attributes, else ``None``."""
    parts: list[str] = []
    while isinstance(node, ast.Attribute):
        parts.append(node.attr)
        node = node.value
    if isinstance(node, ast.Name):
        parts.append(node.id)
        return ".".join(reversed(parts))
    return None


def _import_aliases(*, tree: ast.AST) -> dict[str, str]:
    """Map every locally bound import name to the qualified name it stands for."""
    aliases: dict[str, str] = {}
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for item in node.names:
                top = item.name.split(".")[0]
                aliases[item.asname or top] = item.name if item.asname else top
        elif isinstance(node, ast.ImportFrom) and node.level == 0 and node.module:
            for item in node.names:
                aliases[item.asname or item.name] = f"{node.module}.{item.name}"
    return aliases


def _canonical_call(*, node: ast.Call, aliases: dict[str, str]) -> str | None:
    """Return the qualified name of a called function, resolving import aliases."""
    name = _dotted_name(node=node.func)
    if name is None:
        return None
    head, _, rest = name.partition(".")
    resolved = aliases.get(head)
    if resolved is None:
        return name
    return f"{resolved}.{rest}" if rest else resolved


def _module_references(*, tree: ast.AST) -> Iterator[tuple[int, int, str]]:
    """Yield ``(line, relative level, module name)`` for every imported module."""
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for item in node.names:
                yield node.lineno, 0, item.name
        elif isinstance(node, ast.ImportFrom):
            yield node.lineno, node.level, node.module or ""


def _analyze_source(*, root: Path, allow: AllowLists) -> _Outcome:
    """Run rules B1 to B5 over every module of ``src/aoc_framework``."""
    outcome = _Outcome()
    base = root / "src" / "aoc_framework"
    for path in source_files(root=root):
        rel = path.relative_to(base).as_posix()
        tree = _parse(path=path)
        _check_imports(rel=rel, tree=tree, allow=allow, outcome=outcome)
        _check_dynamic(rel=rel, tree=tree, allow=allow, outcome=outcome)
        _check_references(rel=rel, tree=tree, allow=allow, outcome=outcome)
    outcome.violations.sort(key=lambda item: (item.file, item.line, item.rule))
    return outcome


def _check_imports(
    *, rel: str, tree: ast.AST, allow: AllowLists, outcome: _Outcome
) -> None:
    """Rules B1 (solution code), B2 (relative depth) and B3 (third-party libraries)."""
    depth = len(Path(rel).parent.parts)
    for line, level, name in _module_references(tree=tree):
        if level > 0:
            if level > depth + 1:
                outcome.add(
                    file=rel,
                    line=line,
                    rule="B2",
                    text="relative import leaves the package (rule B2)",
                )
            continue
        top = name.split(".")[0]
        if top in FORBIDDEN_TOP_LEVEL:
            outcome.add(
                file=rel,
                line=line,
                rule="B1",
                text=f"forbidden import of {top} (rule B1)",
            )
        elif top != "aoc_framework" and top not in sys.stdlib_module_names:
            _check_third_party(
                rel=rel, line=line, top=top, allow=allow, outcome=outcome
            )


def _check_third_party(
    *, rel: str, line: int, top: str, allow: AllowLists, outcome: _Outcome
) -> None:
    """Rule B3 for one third-party import."""
    if top in allow.THIRD_PARTY:
        outcome.used.add(("third party", top))
    elif (rel, top) in allow.THIRD_PARTY_EXCEPTIONS:
        outcome.used.add(("third party in file", (rel, top)))
    else:
        outcome.add(
            file=rel,
            line=line,
            rule="B3",
            text=f"third-party import {top} is not on the allow-list (rule B3; {HINT})",
        )


def _dynamic_kind(*, node: ast.Call, aliases: dict[str, str]) -> str | None:
    """Classify a call as ``"import"``, ``"other"`` dynamic loading, or neither."""
    name = _canonical_call(node=node, aliases=aliases)
    if name in IMPORT_CALLS:
        return "import"
    if name in OTHER_DYNAMIC_CALLS or (name or "").startswith("runpy."):
        return "other"
    if name == "getattr" and _first_argument_is_importlib(node=node, aliases=aliases):
        return "other"
    return None


def _first_argument_is_importlib(*, node: ast.Call, aliases: dict[str, str]) -> bool:
    """Return whether the first argument of a call is the ``importlib`` module."""
    if not node.args or not isinstance(node.args[0], ast.Name):
        return False
    return aliases.get(node.args[0].id, node.args[0].id) == "importlib"


def _check_dynamic(
    *, rel: str, tree: ast.AST, allow: AllowLists, outcome: _Outcome
) -> None:
    """Rule B4: dynamic imports only at a listed site, with package targets."""
    prefix = allow.DYNAMIC_SITES.get(rel)
    aliases = _import_aliases(tree=tree)
    for node in ast.walk(tree):
        if not isinstance(node, ast.Call):
            continue
        kind = _dynamic_kind(node=node, aliases=aliases)
        if kind is None:
            continue
        if kind == "import" and prefix is not None:
            outcome.used.add(("dynamic site", rel))
            _check_literal_target(rel=rel, node=node, prefix=prefix, outcome=outcome)
        else:
            outcome.add(
                file=rel,
                line=node.lineno,
                rule="B4",
                text=f"dynamic import not allowed here (rule B4; {HINT})",
            )
    if prefix is not None:
        _check_lazy_tables(rel=rel, tree=tree, prefix=prefix, outcome=outcome)


def _check_literal_target(
    *, rel: str, node: ast.Call, prefix: str, outcome: _Outcome
) -> None:
    """Rule B4 for a literal first argument of a dynamic import at the listed site."""
    if node.args and isinstance(node.args[0], ast.Constant):
        target = str(node.args[0].value)
        if not target.startswith(prefix):
            _target_violation(rel=rel, line=node.lineno, target=target, outcome=outcome)


def _check_lazy_tables(
    *, rel: str, tree: ast.AST, prefix: str, outcome: _Outcome
) -> None:
    """Rule B4 for the lazy-export table: every string value starts with ``prefix``."""
    for node in ast.walk(tree):
        if not isinstance(node, ast.Dict) or not node.values:
            continue
        constants = [item for item in node.values if isinstance(item, ast.Constant)]
        if len(constants) != len(node.values):
            continue
        for item in constants:
            target = str(item.value)
            if isinstance(item.value, str) and not target.startswith(prefix):
                _target_violation(
                    rel=rel, line=item.lineno, target=target, outcome=outcome
                )


def _target_violation(*, rel: str, line: int, target: str, outcome: _Outcome) -> None:
    """Record a B4 violation for a dynamic-import target outside the package."""
    outcome.add(
        file=rel,
        line=line,
        rule="B4",
        text=f"dynamic import target {target} (rule B4; {HINT})",
    )


def _reference_matches(*, tree: ast.AST) -> Iterator[tuple[str, int]]:
    """Yield ``(pattern, line)`` for every reference outside the tree (rule B5)."""
    skip = _docstring_ids(tree=tree)
    for node in ast.walk(tree):
        line = getattr(node, "lineno", 0)
        if isinstance(node, ast.Constant) and isinstance(node.value, str):
            if id(node) not in skip:
                yield from ((p, line) for p in STRING_PATTERNS if p in node.value)
        elif isinstance(node, ast.Attribute):
            if node.attr == "expanduser":
                yield "expanduser", line
            name = _dotted_name(node=node) or ""
            yield from ((p, line) for p in DOTTED_PATTERNS if name.endswith(p))
        elif isinstance(node, ast.Name) and node.id == "__file__":
            yield "__file__", line
        elif isinstance(node, ast.Subscript) and _is_home_lookup(node=node):
            yield HOME_SUBSCRIPT, line


def _is_home_lookup(*, node: ast.Subscript) -> bool:
    """Return whether ``node`` is ``os.environ["HOME"]``."""
    return (
        _dotted_name(node=node.value) == "os.environ"
        and isinstance(node.slice, ast.Constant)
        and node.slice.value == "HOME"
    )


def _check_references(
    *, rel: str, tree: ast.AST, allow: AllowLists, outcome: _Outcome
) -> None:
    """Rule B5: project file, home or system paths, only at the listed pairs."""
    for pattern, line in sorted(set(_reference_matches(tree=tree)), key=lambda p: p[1]):
        key = (rel, pattern)
        if key in allow.REFERENCES:
            outcome.used.add(("reference", key))
        else:
            outcome.add(
                file=rel,
                line=line,
                rule="B5",
                text=f"new reference outside the tree [{pattern}] (rule B5; {HINT})",
            )


def _analyze_tests(*, root: Path, allow: AllowLists) -> _Outcome:
    """Run rules T1 and T2 over the scanned test modules (keys relative to tests/)."""
    outcome = _Outcome()
    base = root / "tests"
    for path in test_files(root=root):
        rel = path.relative_to(base).as_posix()
        tree = _parse(path=path)
        for line, level, name in _module_references(tree=tree):
            top = name.split(".")[0]
            if level == 0 and top in FORBIDDEN_TOP_LEVEL:
                outcome.add(
                    file=rel, line=line, rule="T1", text=f"test imports {top} (rule T1)"
                )
        _check_process_use(rel=rel, tree=tree, allow=allow, outcome=outcome)
    outcome.violations.sort(key=lambda item: (item.file, item.line, item.rule))
    return outcome


def _process_use_lines(*, tree: ast.AST) -> list[int]:
    """Return the lines where a test starts a process or reads the project file."""
    aliases = _import_aliases(tree=tree)
    skip = _docstring_ids(tree=tree)
    lines: list[int] = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Call):
            name = _canonical_call(node=node, aliases=aliases) or ""
            if name in PROCESS_CALLS or name.split(".")[0] in {
                "subprocess",
                "multiprocessing",
            }:
                lines.append(node.lineno)
        elif (
            isinstance(node, ast.Attribute)
            and _dotted_name(node=node) == "sys.executable"
        ) or (
            isinstance(node, ast.Constant)
            and isinstance(node.value, str)
            and id(node) not in skip
            and "pyproject.toml" in node.value
        ):
            lines.append(node.lineno)
    return sorted(lines)


def _check_process_use(
    *, rel: str, tree: ast.AST, allow: AllowLists, outcome: _Outcome
) -> None:
    """Rule T2: a fresh-process or project-file test must be on the exception list."""
    lines = _process_use_lines(tree=tree)
    if not lines:
        return
    if rel in allow.TEST_EXCEPTIONS:
        outcome.used.add(("test exception", rel))
        return
    outcome.add(
        file=rel,
        line=lines[0],
        rule="T2",
        text=(
            "fresh-process or project-file test not on the exception list "
            f"(rule T2; {HINT})"
        ),
    )
