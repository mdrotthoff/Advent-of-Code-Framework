"""The support scanner: shared fixtures and BDD steps are defined once and registered.

Standard library only. ``test_support_registration.py`` loads it by path (the suite runs
in ``importlib`` mode, so siblings cannot be imported). Rules, all on the syntax tree:

* a fixture module of ``tests/support`` defines ``__all__`` naming exactly its fixtures;
* a step module of ``tests/support/steps`` defines no ``__all__`` and imports no
  conftest;
* a fixture is defined in one place (support modules, conftests of the framework tests
  and of ``tests/bdd``);
* one conftest registers one definition per step text and kind;
* a star import of ``tests.support`` carries ``# noqa: F403`` and a name imported
  from it is listed in the conftest's ``__all__`` (or Ruff would remove the import);
* every autouse isolation fixture is defined in ``tests/support`` and registered.
"""

from __future__ import annotations

# Standard libraries
import ast
from typing import TYPE_CHECKING

# Third-party packages
# None

# Local application
# None

if TYPE_CHECKING:
    from pathlib import Path

SUPPORT = "tests/support"
STEPS = "tests/support/steps"
PREFIX = "tests.support"
AUTOUSE = ("aocd_state", "quiet_policy", "site_state", "isolated_places")
STEP_KINDS = frozenset({"given", "when", "then"})
CONFTEST_SCOPES = ("tests/aoc_framework", "tests/bdd")
PARSERS = frozenset({"parse", "re", "cfparse"})


def decorator_parts(*, decorator: ast.expr) -> tuple[str, ast.Call | None]:
    """Return a decorator's plain name and its call, if it is called."""
    call = decorator if isinstance(decorator, ast.Call) else None
    target = call.func if call else decorator
    if isinstance(target, ast.Attribute):
        return target.attr, call
    return (target.id if isinstance(target, ast.Name) else ""), call


def fixtures_of(*, tree: ast.Module) -> dict[str, bool]:
    """Return ``{fixture name: autouse}`` for the fixtures defined at module level."""
    found: dict[str, bool] = {}
    for node in tree.body:
        if not isinstance(node, ast.FunctionDef | ast.AsyncFunctionDef):
            continue
        for decorator in node.decorator_list:
            name, call = decorator_parts(decorator=decorator)
            if name == "fixture":
                autouse = bool(
                    call
                    and any(
                        keyword.arg == "autouse"
                        and isinstance(keyword.value, ast.Constant)
                        and keyword.value.value is True
                        for keyword in call.keywords
                    )
                )
                found[node.name] = autouse
    return found


def steps_of(*, tree: ast.Module) -> list[tuple[str, str]]:
    """Return ``(kind, text)`` of every step defined at module level."""
    found: list[tuple[str, str]] = []
    for node in tree.body:
        if not isinstance(node, ast.FunctionDef | ast.AsyncFunctionDef):
            continue
        for decorator in node.decorator_list:
            kind, call = decorator_parts(decorator=decorator)
            if kind in STEP_KINDS and call and call.args:
                text = call.args[0]
                if isinstance(text, ast.Call) and text.args:
                    text = text.args[0]
                if isinstance(text, ast.Constant) and isinstance(text.value, str):
                    found.append((kind, text.value))
    return found


def all_of(*, tree: ast.Module) -> list[str] | None:
    """Return the names in ``__all__`` of a module, or ``None`` if it has none."""
    for node in tree.body:
        if isinstance(node, ast.Assign) and any(
            isinstance(target, ast.Name) and target.id == "__all__"
            for target in node.targets
        ):
            value = node.value
            if isinstance(value, ast.List | ast.Tuple):
                return [
                    item.value
                    for item in value.elts
                    if isinstance(item, ast.Constant) and isinstance(item.value, str)
                ]
            return []
    return None


def parse(*, path: Path) -> ast.Module:
    """Parse the file at ``path``."""
    return ast.parse(path.read_text(encoding="utf-8"))


def relative(*, root: Path, path: Path) -> str:
    """Return ``path`` relative to ``root`` in posix form."""
    return path.relative_to(root).as_posix()


def module_file(*, root: Path, module: str) -> Path:
    """Return the file of the dotted ``module`` under ``root``."""
    return root / (module.replace(".", "/") + ".py")


def support_problems(*, root: Path) -> list[str]:
    """Check the fixture modules and the step modules of ``tests/support``."""
    problems: list[str] = []
    for path in sorted((root / SUPPORT).glob("*.py")):
        if path.name == "__init__.py":
            continue
        name = relative(root=root, path=path)
        tree = parse(path=path)
        listed = all_of(tree=tree)
        defined = fixtures_of(tree=tree)
        if listed is None:
            problems.append(f"{name}: no __all__")
            continue
        problems.extend(
            f"{name}: __all__ names {item}, which is not a fixture defined here"
            for item in listed
            if item not in defined
        )
        problems.extend(
            f"{name}: fixture {item} is not listed in __all__"
            for item in defined
            if item not in listed
        )
    for path in sorted((root / STEPS).glob("*.py")):
        name = relative(root=root, path=path)
        tree = parse(path=path)
        if all_of(tree=tree) is not None:
            problems.append(f"{name}: a step module must not define __all__")
        problems.extend(
            f"{name}: imports from a conftest ({module})"
            for module in imported_modules(tree=tree)
            if module.split(".")[-1] == "conftest"
        )
    return problems


def imported_modules(*, tree: ast.Module) -> list[str]:
    """Return the module names that ``tree`` imports, in source order."""
    found: list[str] = []
    for node in ast.walk(tree):
        if isinstance(node, ast.ImportFrom) and node.module:
            found.append(node.module)
        elif isinstance(node, ast.Import):
            found.extend(alias.name for alias in node.names)
    return found


def conftests(*, root: Path) -> list[Path]:
    """Return every conftest under ``tests`` in path order."""
    return sorted((root / "tests").rglob("conftest.py"))


def registrations(*, tree: ast.Module) -> list[ast.ImportFrom]:
    """Return the imports of ``tests.support`` modules in a conftest."""
    return [
        node
        for node in tree.body
        if isinstance(node, ast.ImportFrom)
        and node.module is not None
        and (node.module == PREFIX or node.module.startswith(PREFIX + "."))
    ]


def duplicate_fixture_problems(*, root: Path) -> list[str]:
    """Return one message per fixture that is defined in more than one place."""
    places: dict[str, list[str]] = {}
    files = [
        path
        for path in sorted((root / SUPPORT).glob("*.py"))
        if path.name != "__init__.py"
    ]
    files += [
        path
        for path in conftests(root=root)
        if relative(root=root, path=path).startswith(CONFTEST_SCOPES)
    ]
    for path in files:
        for name in fixtures_of(tree=parse(path=path)):
            places.setdefault(name, []).append(relative(root=root, path=path))
    return [
        f"fixture {name} is defined more than once: {', '.join(sorted(where))}"
        for name, where in sorted(places.items())
        if len(where) > 1
    ]


def import_problems(
    *, root: Path, name: str, node: ast.ImportFrom, lines: list[str], listed: set[str]
) -> tuple[list[str], set[str]]:
    """Check one registering import of a conftest; return the problems and names."""
    problems: list[str] = []
    registered: set[str] = set()
    target = module_file(root=root, module=node.module or "")
    if not target.is_file():
        return problems, registered
    module_tree = parse(path=target)
    for alias in node.names:
        if alias.name == "*":
            registered |= set(fixtures_of(tree=module_tree))
            if "noqa: F403" not in lines[node.lineno - 1]:
                problems.append(
                    f"{name}:{node.lineno}: a star import of tests.support "
                    "needs # noqa: F403"
                )
        else:
            registered.add(alias.name)
            if alias.name not in listed:
                problems.append(
                    f"{name}: imports {alias.name} from tests.support but "
                    "does not list it in __all__"
                )
    return problems, registered


def conftest_problems(*, root: Path) -> tuple[list[str], set[str]]:
    """Check the registrations of every conftest; also return the registered names."""
    problems: list[str] = []
    registered: set[str] = set()
    for path in conftests(root=root):
        name = relative(root=root, path=path)
        tree = parse(path=path)
        lines = path.read_text(encoding="utf-8").splitlines()
        listed = set(all_of(tree=tree) or [])
        texts: dict[tuple[str, str], str] = {}
        for node in registrations(tree=tree):
            found, names = import_problems(
                root=root, name=name, node=node, lines=lines, listed=listed
            )
            problems.extend(found)
            registered |= names
            target = module_file(root=root, module=node.module or "")
            module_name = relative(root=root, path=target)
            if target.is_file() and module_name.startswith(STEPS + "/"):
                for step in steps_of(tree=parse(path=target)):
                    owner = texts.setdefault(step, module_name)
                    if owner != module_name:
                        pair = " and ".join(sorted((owner, module_name)))
                        problems.append(
                            f"{name}: step {step[0]} '{step[1]}' is defined by both "
                            f"{pair}"
                        )
    return problems, registered


def autouse_problems(
    *, root: Path, autouse: tuple[str, ...], registered: set[str]
) -> list[str]:
    """Check that every autouse fixture is defined in support and registered."""
    defined: dict[str, bool] = {}
    for path in (root / SUPPORT).glob("*.py"):
        defined.update(fixtures_of(tree=parse(path=path)))
    problems = []
    for name in sorted(autouse):
        if name not in defined:
            problems.append(f"autouse fixture {name} is not defined in {SUPPORT}")
        elif name not in registered:
            problems.append(f"autouse fixture {name} is not registered by any conftest")
    return problems


def bdd_autouse_problems(*, root: Path, autouse: tuple[str, ...]) -> list[str]:
    """Check that ``tests/bdd/conftest.py`` registers every autouse fixture."""
    conftest = root / "tests" / "bdd" / "conftest.py"
    if not conftest.is_file():
        return ["tests/bdd/conftest.py is missing"]
    lines = conftest.read_text(encoding="utf-8").splitlines()
    tree = parse(path=conftest)
    listed = set(all_of(tree=tree) or [])
    registered: set[str] = set()
    for node in registrations(tree=tree):
        _, names = import_problems(
            root=root,
            name="tests/bdd/conftest.py",
            node=node,
            lines=lines,
            listed=listed,
        )
        registered |= names
    return [
        f"autouse fixture {name} is not registered by tests/bdd/conftest.py"
        for name in sorted(autouse)
        if name not in registered
    ]


def problems(*, root: Path, autouse: tuple[str, ...] = AUTOUSE) -> list[str]:
    """Run every support rule on the tree under ``root`` and return the failures."""
    found = support_problems(root=root)
    found.extend(duplicate_fixture_problems(root=root))
    registration, registered = conftest_problems(root=root)
    found.extend(registration)
    found.extend(autouse_problems(root=root, autouse=autouse, registered=registered))
    return found
