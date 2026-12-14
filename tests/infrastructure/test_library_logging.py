"""Unit tests: guards L-1, L-2 and L-3, the library logs politely (feature 014).

The contract is ``specs/014-python-standards/contracts/guards.md``. A library never
configures logging, the application does:

* **L-1** (``src/aoc_framework``): no ``addHandler``, ``setLevel``, ``basicConfig`` or
  ``logging.disable`` call and no construction of a handler class, except the one
  ``NullHandler`` that ``aoc_framework/__init__.py`` adds to the package logger.
* **L-2** (``src/aoc_framework``): a module that logs has exactly one module logger,
  ``logger = logging.getLogger(__name__)``, and no other ``getLogger`` call; the one
  allow-listed module is ``users/redaction.py``, which does not log but attaches a
  filter to aocd's loggers, so it must name them.
* **L-3** (``src/aoc_framework`` and ``tools``): no argument of a log call formats a
  token: an identifier or attribute whose name contains ``token``, ``session``,
  ``cookie``, ``secret`` or ``password`` (any case), except a name ending ``_count``,
  ``_file`` or ``_path``, and except an argument that is a call to ``mask_token`` or
  ``mask_text`` (a masked value is safe).

The scanner is in this module because no script shares it. Each rule is proved on
strings and by planting a violation in a temporary copy of each tree, never in the
working tree.
"""

from __future__ import annotations

# Standard libraries
import ast
import shutil
from typing import TYPE_CHECKING

# Third-party packages
import pytest

# Local application
# None

if TYPE_CHECKING:
    from pathlib import Path
    from types import ModuleType

HANDLER_TREES = ("src/aoc_framework",)
TOKEN_TREES = ("src/aoc_framework", "tools")
NULL_HANDLER_FILE = "src/aoc_framework/__init__.py"
# The one module that may name a logger other than its own: it attaches the
# token-masking filter to aocd's loggers and never logs.
LOGGER_NAME_ALLOWED = frozenset({"src/aoc_framework/users/redaction.py"})
LEVELS = frozenset(
    {
        "debug",
        "info",
        "warning",
        "warn",
        "error",
        "exception",
        "critical",
        "fatal",
        "log",
    }
)
SETTERS = frozenset({"addHandler", "setLevel", "basicConfig"})
TOKEN_TERMS = ("token", "session", "cookie", "secret", "password")
TOKEN_EXCEPTIONS = ("_count", "_file", "_path")
MASKS = frozenset({"mask_token", "mask_text"})
LOGGER_VARIABLES = frozenset({"logger", "log", "logging"})

Problem = tuple[int, str, str]


def call_name(*, node: ast.Call) -> str:
    """Return the last name of the thing called: ``x.y.z()`` gives ``z``."""
    if isinstance(node.func, ast.Attribute):
        return node.func.attr
    return node.func.id if isinstance(node.func, ast.Name) else ""


def is_module_logger(*, node: ast.stmt) -> bool:
    """Tell whether ``node`` is exactly ``logger = logging.getLogger(__name__)``."""
    return (
        isinstance(node, ast.Assign)
        and len(node.targets) == 1
        and isinstance(node.targets[0], ast.Name)
        and node.targets[0].id == "logger"
        and isinstance(node.value, ast.Call)
        and call_name(node=node.value) == "getLogger"
        and len(node.value.args) == 1
        and not node.value.keywords
        and isinstance(node.value.args[0], ast.Name)
        and node.value.args[0].id == "__name__"
    )


def logger_names(*, tree: ast.Module) -> frozenset[str]:
    """Return the names that stand for a logger in ``tree``."""
    assigned = {
        target.id
        for node in ast.walk(tree)
        if isinstance(node, ast.Assign)
        and isinstance(node.value, ast.Call)
        and call_name(node=node.value) == "getLogger"
        for target in node.targets
        if isinstance(target, ast.Name)
    }
    return LOGGER_VARIABLES | assigned


def log_calls(*, tree: ast.Module) -> list[ast.Call]:
    """Return the calls of a level method on a logger or on the ``logging`` module."""
    names = logger_names(tree=tree)
    return [
        node
        for node in ast.walk(tree)
        if isinstance(node, ast.Call)
        and isinstance(node.func, ast.Attribute)
        and node.func.attr in LEVELS
        and isinstance(node.func.value, ast.Name)
        and node.func.value.id in names
    ]


def allowed_null_handlers(*, tree: ast.Module) -> set[int]:
    """Return the ids of the nodes of the one allowed ``NullHandler`` statement.

    That is ``logging.getLogger("aoc_framework").addHandler(logging.NullHandler())``.
    """
    for node in ast.walk(tree):
        if (
            isinstance(node, ast.Call)
            and call_name(node=node) == "addHandler"
            and isinstance(node.func, ast.Attribute)
            and isinstance(node.func.value, ast.Call)
            and call_name(node=node.func.value) == "getLogger"
            and [getattr(arg, "value", None) for arg in node.func.value.args]
            == ["aoc_framework"]
            and len(node.args) == 1
            and isinstance(node.args[0], ast.Call)
            and call_name(node=node.args[0]) == "NullHandler"
        ):
            return {id(node), id(node.args[0]), id(node.func.value)}
    return set()


def handler_problems(*, source: str, path: str) -> list[Problem]:
    """Return ``(line, rule, message)`` for every way ``source`` breaks guard L-1."""
    tree = ast.parse(source)
    allowed = allowed_null_handlers(tree=tree) if path == NULL_HANDLER_FILE else set()
    problems: list[Problem] = []
    for node in ast.walk(tree):
        if not isinstance(node, ast.Call) or id(node) in allowed:
            continue
        name = call_name(node=node)
        is_disable = (
            name == "disable"
            and isinstance(node.func, ast.Attribute)
            and isinstance(node.func.value, ast.Name)
            and node.func.value.id == "logging"
        )
        if name in SETTERS or is_disable or name.endswith("Handler"):
            problems.append((node.lineno, "L-1", f"the library calls {name}()"))
    return sorted(problems)


def logger_problems(*, source: str, path: str) -> list[Problem]:
    """Return ``(line, rule, message)`` for every way ``source`` breaks guard L-2."""
    tree = ast.parse(source)
    allowed = allowed_null_handlers(tree=tree) if path == NULL_HANDLER_FILE else set()
    canonical = [node for node in tree.body if is_module_logger(node=node)]
    canonical_calls = [node.value for node in canonical if isinstance(node, ast.Assign)]
    problems: list[Problem] = []
    if path not in LOGGER_NAME_ALLOWED:
        problems.extend(
            (node.lineno, "L-2", "a getLogger call that is not the module logger")
            for node in ast.walk(tree)
            if isinstance(node, ast.Call)
            and call_name(node=node) == "getLogger"
            and id(node) not in allowed
            and not any(node is item for item in canonical_calls)
        )
        if len(canonical) > 1:
            problems.append((canonical[1].lineno, "L-2", "more than one module logger"))
    calls = log_calls(tree=tree)
    if calls and not canonical and path not in LOGGER_NAME_ALLOWED:
        problems.append(
            (calls[0].lineno, "L-2", "logs without logger = getLogger(__name__)")
        )
    problems.extend(
        (call.lineno, "L-2", "logs through the logging module, the root logger")
        for call in calls
        if isinstance(call.func, ast.Attribute)
        and isinstance(call.func.value, ast.Name)
        and call.func.value.id == "logging"
    )
    return sorted(problems)


def is_token_name(*, name: str) -> bool:
    """Tell whether an identifier names a token, a session, a cookie or a secret."""
    lowered = name.lower()
    return any(term in lowered for term in TOKEN_TERMS) and not lowered.endswith(
        TOKEN_EXCEPTIONS
    )


def token_names(*, node: ast.AST) -> list[str]:
    """Return the token-named identifiers in ``node``, leaving masked calls out."""
    if isinstance(node, ast.Call) and call_name(node=node) in MASKS:
        return []
    found: list[str] = []
    if isinstance(node, ast.Name) and is_token_name(name=node.id):
        found.append(node.id)
    if isinstance(node, ast.Attribute) and is_token_name(name=node.attr):
        found.append(node.attr)
    for child in ast.iter_child_nodes(node):
        found.extend(token_names(node=child))
    return found


def token_problems(*, source: str) -> list[Problem]:
    """Return ``(line, rule, message)`` for every way ``source`` breaks guard L-3."""
    tree = ast.parse(source)
    problems: list[Problem] = []
    for call in log_calls(tree=tree):
        arguments = [*call.args, *(keyword.value for keyword in call.keywords)]
        problems.extend(
            (call.lineno, "L-3", f"a log call formats {name!r}")
            for argument in arguments
            for name in token_names(node=argument)
        )
    return sorted(problems)


def problems(
    *, scanner: ModuleType, root: Path, trees: tuple[str, ...], rule: str
) -> list[str]:
    """Return one ``file:line: rule message`` per violation of ``rule`` in ``trees``."""
    files = scanner.source_files(root=root, trees=trees)
    if not files:
        return [f"{rule} found no file to scan"]
    found: list[str] = []
    for file in files:
        path = file.relative_to(root).as_posix()
        source = file.read_text(encoding="utf-8")
        if rule == "L-1":
            items = handler_problems(source=source, path=path)
        elif rule == "L-2":
            items = logger_problems(source=source, path=path)
        else:
            items = token_problems(source=source)
        found.extend(
            f"{path}:{line}: {name} {message}" for line, name, message in items
        )
    return found


@pytest.mark.infrastructure
@pytest.mark.parametrize(
    ("rule", "trees"),
    [("L-1", HANDLER_TREES), ("L-2", HANDLER_TREES), ("L-3", TOKEN_TREES)],
)
def test_the_library_trees_pass_each_logging_rule(
    repository_root: Path, source_scanner: ModuleType, rule: str, trees: tuple[str, ...]
) -> None:
    """Show that the real trees have no violation of each logging rule."""
    # Act
    found = problems(
        scanner=source_scanner, root=repository_root, trees=trees, rule=rule
    )

    # Assert
    assert found == []


@pytest.mark.infrastructure
@pytest.mark.parametrize(
    ("rule", "trees"),
    [("L-1", HANDLER_TREES), ("L-2", HANDLER_TREES), ("L-3", TOKEN_TREES)],
)
def test_a_tree_without_files_fails_each_logging_rule(
    source_scanner: ModuleType, tmp_path: Path, rule: str, trees: tuple[str, ...]
) -> None:
    """Show that a tree without files fails instead of passing."""
    # Act
    found = problems(scanner=source_scanner, root=tmp_path, trees=trees, rule=rule)

    # Assert
    assert found == [f"{rule} found no file to scan"]


@pytest.mark.infrastructure
@pytest.mark.parametrize(
    "statement",
    [
        "logging.basicConfig()",
        "logging.getLogger('x').addHandler(logging.NullHandler())",
        "logging.getLogger('aoc_framework').addHandler(logging.StreamHandler())",
        "logging.getLogger('aoc_framework').setLevel(10)",
        "logging.disable(logging.CRITICAL)",
        "handler = logging.FileHandler('x.log')",
        "handler = StreamHandler()",
    ],
)
def test_l1_flags_each_way_of_configuring_logging(statement: str) -> None:
    """Show that handlers, levels, basicConfig and disable are each reported."""
    # Arrange
    source = f"import logging\n{statement}\n"

    # Act
    found = handler_problems(source=source, path="src/aoc_framework/other.py")

    # Assert
    assert [rule for _, rule, _ in found] == ["L-1"] * len(found)
    assert found


@pytest.mark.infrastructure
def test_l1_allows_only_the_null_handler_of_the_package_init() -> None:
    """Show that the NullHandler line passes in ``__init__`` and nowhere else."""
    # Arrange
    source = (
        "import logging\n"
        "logging.getLogger('aoc_framework').addHandler(logging.NullHandler())\n"
    )

    # Act
    in_init = handler_problems(source=source, path=NULL_HANDLER_FILE)
    elsewhere = handler_problems(source=source, path="src/aoc_framework/other.py")
    twice = handler_problems(source=source + source, path=NULL_HANDLER_FILE)

    # Assert
    assert in_init == []
    assert len(elsewhere) == 2
    assert len(twice) == 2


@pytest.mark.infrastructure
def test_l1_allows_adding_a_filter() -> None:
    """Show that attaching a filter, which the token redaction does, is not reported."""
    # Arrange
    source = "import logging\nlogging.getLogger('aocd').addFilter(object())\n"

    # Act
    found = handler_problems(source=source, path="src/aoc_framework/other.py")

    # Assert
    assert found == []


@pytest.mark.infrastructure
@pytest.mark.parametrize(
    ("source", "flagged"),
    [
        (
            "import logging\nlogger = logging.getLogger(__name__)\nlogger.info('x')\n",
            False,
        ),
        ("import logging\nlogger = logging.getLogger(__name__)\n", False),
        ("x = 1\n", False),
        ("import logging\nlog = logging.getLogger(__name__)\nlog.info('x')\n", True),
        (
            "import logging\nlogger = logging.getLogger('other')\nlogger.info('x')\n",
            True,
        ),
        (
            (
                "import logging\nlogger = logging.getLogger(__name__)\n"
                "other = logging.getLogger(__name__)\n"
            ),
            True,
        ),
        ("import logging\nlogging.info('x')\n", True),
        (
            (
                "import logging\nlogger = logging.getLogger(__name__)\n"
                "def f():\n    return logging.getLogger(__name__)\n"
            ),
            True,
        ),
    ],
)
def test_l2_requires_exactly_one_module_logger_named_logger(
    source: str, *, flagged: bool
) -> None:
    """Show that the module logger rule reports each deviation."""
    # Act
    found = logger_problems(source=source, path="src/aoc_framework/other.py")

    # Assert
    assert bool(found) is flagged


@pytest.mark.infrastructure
def test_l2_allows_the_redaction_module_to_name_aocds_loggers() -> None:
    """Show that the one allow-listed module may call getLogger with another name."""
    # Arrange
    source = "import logging\ndef attach(name):\n    return logging.getLogger(name)\n"

    # Act
    allowed = logger_problems(
        source=source, path="src/aoc_framework/users/redaction.py"
    )
    refused = logger_problems(source=source, path="src/aoc_framework/users/other.py")

    # Assert
    assert allowed == []
    assert len(refused) == 1


@pytest.mark.infrastructure
def test_l2_allows_the_package_logger_of_the_null_handler_only_in_the_init() -> None:
    """Show that the NullHandler's getLogger passes in ``__init__`` and nowhere else."""
    # Arrange
    source = (
        "import logging\n"
        "logging.getLogger('aoc_framework').addHandler(logging.NullHandler())\n"
    )

    # Act
    in_init = logger_problems(source=source, path=NULL_HANDLER_FILE)
    elsewhere = logger_problems(source=source, path="src/aoc_framework/other.py")

    # Assert
    assert in_init == []
    assert len(elsewhere) == 1


@pytest.mark.infrastructure
@pytest.mark.parametrize(
    "call",
    [
        "logger.info('x %s', token)",
        "logger.info('x %s', self._token)",
        "logger.info(f'x {token}')",
        "logger.info('x %s', session)",
        "logger.info('x %s', session_id)",
        "logger.info('x %s', cookie)",
        "logger.info('x %s', secret)",
        "logger.info('x %s', password)",
        "logger.info('x %s', TOKEN)",
        "logger.info('x %s', user.session_token)",
        "logger.info('x', extra={'value': token})",
        "logger.warning('x %s %s', name, token)",
        "logger.error('x %s', token[-4:])",
        "logger.debug('x %s', str(token))",
        "logger.info('x %s', mask_token(token=token) + token)",
    ],
)
def test_l3_flags_a_token_in_any_form_of_log_argument(call: str) -> None:
    """Show that each term and each way of passing a token is reported."""
    # Arrange
    source = f"import logging\nlogger = logging.getLogger(__name__)\n{call}\n"

    # Act
    found = token_problems(source=source)

    # Assert
    assert found
    assert {rule for _, rule, _ in found} == {"L-3"}


@pytest.mark.infrastructure
@pytest.mark.parametrize(
    "call",
    [
        "logger.info('x %s', token_count)",
        "logger.info('x %s', session_file)",
        "logger.info('x %s', token_path)",
        "logger.info('x %s', COOKIE_FILE)",
        "logger.info('x %s', mask_token(token=token))",
        "logger.info('x %s', mask_text(text=session))",
        "logger.info('the token file %s is damaged', path.name)",
        "logger.info('x %s', name)",
        "logger.info('x %s', account_name)",
        "logger.info('x')",
        "other.info('x %s', token)",
    ],
)
def test_l3_allows_the_exceptions_and_the_masked_values(call: str) -> None:
    """Show that the three suffixes, masked calls and plain words pass."""
    # Arrange
    source = f"import logging\nlogger = logging.getLogger(__name__)\n{call}\n"

    # Act
    found = token_problems(source=source)

    # Assert
    assert found == []


@pytest.mark.infrastructure
def test_l3_also_checks_a_logger_with_another_name() -> None:
    """Show that a logger variable of any name is checked, so renaming hides nothing."""
    # Arrange
    source = "import logging\nlog = logging.getLogger(__name__)\nlog.info('x', token)\n"

    # Act
    found = token_problems(source=source)

    # Assert
    assert len(found) == 1


PLANTS = {
    ("L-1", "src/aoc_framework"): "import logging\nlogging.basicConfig()\n",
    ("L-2", "src/aoc_framework"): (
        "import logging\nlog = logging.getLogger(__name__)\nlog.info('x')\n"
    ),
    ("L-3", "src/aoc_framework"): (
        "import logging\nlogger = logging.getLogger(__name__)\n"
        "logger.info('x %s', token)\n"
    ),
    ("L-3", "tools"): (
        "import logging\nlogger = logging.getLogger(__name__)\n"
        "logger.info('x %s', token)\n"
    ),
}


@pytest.mark.infrastructure
@pytest.mark.parametrize(("rule", "tree"), sorted(PLANTS))
def test_a_planted_violation_in_each_tree_is_reported(
    repository_root: Path,
    source_scanner: ModuleType,
    tmp_path: Path,
    rule: str,
    tree: str,
) -> None:
    """Show that a violation planted in a copy of each tree is reported."""
    # Arrange
    trees = HANDLER_TREES if rule != "L-3" else TOKEN_TREES
    for scanned in TOKEN_TREES:
        shutil.copytree(
            repository_root / scanned,
            tmp_path / scanned,
            ignore=shutil.ignore_patterns("__pycache__"),
        )
    (tmp_path / tree / "planted_module.py").write_text(
        PLANTS[rule, tree], encoding="utf-8"
    )

    # Act
    found = problems(scanner=source_scanner, root=tmp_path, trees=trees, rule=rule)

    # Assert
    planted = [line for line in found if "planted_module.py" in line]
    assert planted
    assert all(f" {rule} " in line for line in planted)
    assert len(planted) == len(found)
