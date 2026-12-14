"""The call-site guard: no positional argument in a call to the framework (FR-003).

The rules are described in ``specs/006-publishable-foundations/contracts/
call-site-guard.md``. The scanner only parses files with ``ast``; it never imports
them. A scan cannot know the type of an object, so it recognises a framework call by
name:

* **C1** a function of ``src/aoc_framework`` reached as an imported name, as
  ``module.name`` of an imported framework module, or as a module-level name of the
  framework file that defines it;
* **C2** the same for a class (a constructor);
* **C3** an attribute call ``obj.method(...)`` whose method name is defined in a
  framework class and is not one of the excluded names (a documented heuristic).

C1 and C2 are strict. A call that goes through a local alias (``build = PrivatePath``
then ``build(path)``) is not followed: that is the one documented form of a
deliberate positional call, and the known limit of a scan by name. This is a plain
module: ``tests/infrastructure/conftest.py`` loads it by path.
"""

# Standard libraries
import ast
from collections.abc import Collection, Iterator
from dataclasses import dataclass
from pathlib import Path

# Third-party packages
# None

# Local application
# None

SCANNED = ("src", "tests", "tools")
FRAMEWORK = ("src", "aoc_framework")
SKIPPED_PARTS = frozenset({"__pycache__", ".venv", "node_modules"})


@dataclass(frozen=True)
class Violation:
    """One positional argument in a call to the framework."""

    file: str
    line: int
    rule: str
    message: str


@dataclass(frozen=True)
class Names:
    """What ``src/aoc_framework`` defines, collected by name."""

    functions: frozenset[str]
    classes: frozenset[str]
    methods: frozenset[str]
    modules: frozenset[str]


def python_files(*, root: Path) -> list[Path]:
    """Return every ``.py`` file under the scanned folders, sorted."""
    found: list[Path] = []
    for folder in SCANNED:
        base = root / folder
        if base.is_dir():
            found += [
                path
                for path in base.rglob("*.py")
                if not SKIPPED_PARTS.intersection(path.parts)
            ]
    return sorted(found)


def _is_dunder(*, name: str) -> bool:
    """Tell whether ``name`` is a special method such as ``__init__``."""
    return name.startswith("__") and name.endswith("__")


def _module_name(*, root: Path, path: Path) -> str:
    """Return the dotted module name of a file below ``root/src``."""
    parts = list(path.relative_to(root / "src").with_suffix("").parts)
    if parts[-1] == "__init__":
        parts.pop()
    return ".".join(parts)


def collect_names(*, root: Path) -> Names:
    """Collect the functions, classes, methods and modules of ``src/aoc_framework``."""
    functions: set[str] = set()
    classes: set[str] = set()
    methods: set[str] = set()
    modules: set[str] = set()
    base = root.joinpath(*FRAMEWORK)
    for path in sorted(base.rglob("*.py")) if base.is_dir() else []:
        if SKIPPED_PARTS.intersection(path.parts):
            continue
        modules.add(_module_name(root=root, path=path))
        for node in ast.parse(path.read_text(encoding="utf-8")).body:
            if isinstance(node, ast.FunctionDef | ast.AsyncFunctionDef):
                functions.add(node.name)
            elif isinstance(node, ast.ClassDef):
                classes.add(node.name)
                methods.update(
                    member.name
                    for member in node.body
                    if isinstance(member, ast.FunctionDef | ast.AsyncFunctionDef)
                    and not _is_dunder(name=member.name)
                )
    return Names(
        functions=frozenset(functions),
        classes=frozenset(classes),
        methods=frozenset(methods),
        modules=frozenset(modules),
    )


def _dotted(*, node: ast.expr) -> list[str] | None:
    """Return ``["a", "b", "c"]`` for the expression ``a.b.c``, else ``None``."""
    parts: list[str] = []
    while isinstance(node, ast.Attribute):
        parts.append(node.attr)
        node = node.value
    if not isinstance(node, ast.Name):
        return None
    parts.append(node.id)
    return parts[::-1]


@dataclass
class _Imports:
    """The framework names one file brings in."""

    names: dict[str, str]  # local name -> name in the framework
    modules: dict[str, str]  # local name -> dotted framework module
    local: set[str]  # module-level names of a framework file


def _from_imports(*, node: ast.ImportFrom, names: Names, found: _Imports) -> None:
    """Record the framework names (or modules) a ``from ... import`` brings in."""
    if node.level != 0 or not node.module:
        return
    if node.module.split(".")[0] != "aoc_framework":
        return
    for alias in node.names:
        local_name = alias.asname or alias.name
        if f"{node.module}.{alias.name}" in names.modules:
            found.modules[local_name] = f"{node.module}.{alias.name}"
        else:
            found.names[local_name] = alias.name


def _plain_imports(*, node: ast.Import, found: _Imports) -> None:
    """Record the framework modules an ``import ...`` brings in."""
    for alias in node.names:
        if alias.name.split(".")[0] != "aoc_framework":
            continue
        if alias.asname:
            found.modules[alias.asname] = alias.name
        else:
            found.modules["aoc_framework"] = "aoc_framework"


def _imports(*, tree: ast.Module, names: Names, own: bool) -> _Imports:
    """Collect what a file imports from ``aoc_framework`` (and, if ``own``, defines)."""
    found = _Imports(names={}, modules={}, local=set())
    for node in ast.walk(tree):
        if isinstance(node, ast.ImportFrom):
            _from_imports(node=node, names=names, found=found)
        elif isinstance(node, ast.Import):
            _plain_imports(node=node, found=found)
    if own:
        found.local = {
            node.name
            for node in tree.body
            if isinstance(node, ast.FunctionDef | ast.AsyncFunctionDef | ast.ClassDef)
        }
    return found


def _classify(*, name: str, names: Names) -> tuple[str, str] | None:
    """Return the rule and the message kind for a framework name, or ``None``."""
    if name in names.classes:
        return "C2", "constructor "
    if name in names.functions:
        return "C1", ""
    return None


def _violation(
    *, relative: str, node: ast.Call, rule: str, kind: str, callee: str
) -> Violation:
    """Build the violation for one call."""
    message = (
        f"{relative}:{node.lineno}: positional argument in call to {kind}{callee} "
        f"(rule {rule})"
    )
    return Violation(file=relative, line=node.lineno, rule=rule, message=message)


def _check_call(
    *,
    node: ast.Call,
    relative: str,
    names: Names,
    imports: _Imports,
    excluded: Collection[str],
) -> Violation | None:
    """Return the violation for one call with a positional argument, or ``None``."""
    parts = _dotted(node=node.func)
    if parts is None:
        return None
    if len(parts) == 1:
        original = imports.names.get(parts[0])
        if original is None and parts[0] in imports.local:
            original = parts[0]
        found = None if original is None else _classify(name=original, names=names)
        if found is None or original is None:
            return None
        return _violation(
            relative=relative, node=node, rule=found[0], kind=found[1], callee=original
        )
    attribute = parts[-1]
    base = imports.modules.get(parts[0])
    if base is not None:
        module = ".".join([base, *parts[1:-1]])
        found = (
            _classify(name=attribute, names=names) if module in names.modules else None
        )
        if found is not None:
            return _violation(
                relative=relative,
                node=node,
                rule=found[0],
                kind=found[1],
                callee=attribute,
            )
    if (
        attribute in names.methods
        and attribute not in excluded
        and not _is_dunder(name=attribute)
    ):
        return _violation(
            relative=relative, node=node, rule="C3", kind="method ", callee=attribute
        )
    return None


def _calls(*, tree: ast.Module) -> Iterator[ast.Call]:
    """Yield every call that has at least one positional argument."""
    for node in ast.walk(tree):
        if isinstance(node, ast.Call) and node.args:
            yield node


def scan_calls(*, root: Path, excluded: Collection[str]) -> list[Violation]:
    """Return every positional argument in a call to the framework under ``root``.

    Args:
        root: The repository (or a copy of it) with ``src/``, ``tests/``, ``tools/``.
        excluded: Method names that the framework defines and that the standard
            library, aocd or the test tools also define (rule C3 skips them).

    Returns:
        The violations, sorted by file and line.
    """
    names = collect_names(root=root)
    framework = root.joinpath(*FRAMEWORK)
    found: list[Violation] = []
    for path in python_files(root=root):
        tree = ast.parse(path.read_text(encoding="utf-8"))
        imports = _imports(tree=tree, names=names, own=framework in path.parents)
        relative = path.relative_to(root).as_posix()
        for node in _calls(tree=tree):
            violation = _check_call(
                node=node,
                relative=relative,
                names=names,
                imports=imports,
                excluded=excluded,
            )
            if violation is not None:
                found.append(violation)
    return sorted(found, key=lambda item: (item.file, item.line, item.rule))
