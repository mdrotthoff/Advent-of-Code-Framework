"""Unit tests for the source boundary scanner, rules B1 to B5 (FR-001 to FR-005).

Every case plants a violation into a temporary tree, so the real tree is never needed.
"""

# Standard libraries
from collections.abc import Callable
from pathlib import Path
from types import ModuleType, SimpleNamespace
from typing import Any

# Third-party packages
import pytest

# Local application
# None

TreeMaker = Callable[..., Path]
AllowMaker = Callable[..., SimpleNamespace]
HINT = "see tests/aoc_framework/package/allowlists.py"

B1_CASES = [
    ("top level", "users/mod.py", "import utils\n", "utils"),
    ("from form", "mod.py", "from aoc.y2025 import day_01\n", "aoc"),
    ("in a function", "mod.py", "def run():\n    import aoc\n", "aoc"),
    ("repository tool", "users/mod.py", "import tools.session_snapshot\n", "tools"),
    ("repository tool, from form", "mod.py", "from tools import x\n", "tools"),
    (
        "under TYPE_CHECKING",
        "mod.py",
        (
            "from typing import TYPE_CHECKING\n\n"
            "if TYPE_CHECKING:\n    from utils import x\n"
        ),
        "utils",
    ),
]


@pytest.mark.unit
@pytest.mark.parametrize(
    ("name", "code", "module"),
    [case[1:] for case in B1_CASES],
    ids=[case[0] for case in B1_CASES],
)
def test_scan_source_flags_forbidden_imports(
    *,
    name: str,
    code: str,
    module: str,
    scan_files: Callable[..., list[Any]],
) -> None:
    """Show that an import of solution or helper code is flagged (rule B1)."""
    # Act
    found = scan_files({name: code})

    # Assert
    assert [(item.rule, item.file) for item in found] == [("B1", name)]
    assert (
        found[0].message
        == f"{name}:{found[0].line}: forbidden import of {module} (rule B1)"
    )


@pytest.mark.unit
def test_scan_source_compares_the_exact_top_level_module(
    scanning: ModuleType, make_tree: TreeMaker, make_allow: AllowMaker
) -> None:
    """Show that only the exact top-level module name is compared."""
    # Arrange
    code = "import aocd\nimport aoc_framework.users\nfrom aoc_framework import site\n"
    root = make_tree({"mod.py": code})

    # Act
    found = scanning.scan_source(
        root=root, allow=make_allow(THIRD_PARTY=frozenset({"aocd"}))
    )

    # Assert
    assert found == []


B2_CASES = [
    ("module leaves the package", "users/mod.py", "from ... import x\n", True),
    ("module stays inside", "users/mod.py", "from .. import x\n", False),
    ("module sibling", "users/mod.py", "from . import x\n", False),
    ("init leaves the package", "users/__init__.py", "from ... import x\n", True),
    ("init stays inside", "users/__init__.py", "from .. import x\n", False),
    ("top module leaves", "mod.py", "from .. import x\n", True),
]


@pytest.mark.unit
@pytest.mark.parametrize(
    ("name", "code", "violates"),
    [case[1:] for case in B2_CASES],
    ids=[case[0] for case in B2_CASES],
)
def test_scan_source_checks_the_relative_import_depth(
    *,
    name: str,
    code: str,
    violates: bool,
    scan_files: Callable[..., list[Any]],
) -> None:
    """Show that a relative import that leaves the package is flagged (rule B2)."""
    # Act
    found = scan_files({name: code})

    # Assert
    if violates:
        assert [item.rule for item in found] == ["B2"]
        assert (
            found[0].message
            == f"{name}:1: relative import leaves the package (rule B2)"
        )
    else:
        assert found == []


@pytest.mark.unit
def test_scan_source_flags_an_undeclared_library_and_knows_the_standard_library(
    scanning: ModuleType, make_tree: TreeMaker, make_allow: AllowMaker
) -> None:
    """Show that an undeclared library is flagged and the standard library is not."""
    # Arrange
    code = "import json\nimport requests\nfrom urllib3 import PoolManager\n"
    root = make_tree({"mod.py": code})
    allow = make_allow(THIRD_PARTY=frozenset({"urllib3"}))

    # Act
    found = scanning.scan_source(root=root, allow=allow)

    # Assert
    assert [item.rule for item in found] == ["B3"]
    assert found[0].message == (
        "mod.py:2: third-party import requests is not on the allow-list "
        f"(rule B3; {HINT})"
    )


@pytest.mark.unit
def test_scan_source_accepts_a_library_listed_for_one_file_only(
    scanning: ModuleType, make_tree: TreeMaker, make_allow: AllowMaker
) -> None:
    """Show that a library listed for one file is accepted there only."""
    # Arrange
    root = make_tree({"a.py": "import bs4\n", "b.py": "import bs4\n"})
    allow = make_allow(THIRD_PARTY_EXCEPTIONS={("a.py", "bs4"): "temporary"})

    # Act
    found = scanning.scan_source(root=root, allow=allow)

    # Assert
    assert [item.file for item in found] == ["b.py"]


B4_CASES = [
    ("import_module", "import importlib\nimportlib.import_module('os')\n"),
    ("alias", "from importlib import import_module as load\nload('os')\n"),
    ("module alias", "import importlib as il\nil.import_module('os')\n"),
    ("dunder import", "__import__('os')\n"),
    ("getattr", "import importlib\ngetattr(importlib, 'import_module')('os')\n"),
    (
        "spec_from_file_location",
        "import importlib.util\nimportlib.util.spec_from_file_location('m', 'p')\n",
    ),
    ("runpy", "import runpy\nrunpy.run_path('p')\n"),
    ("exec", "exec('x = 1')\n"),
    ("eval", "eval('1')\n"),
]


@pytest.mark.unit
@pytest.mark.parametrize(
    "code", [case[1] for case in B4_CASES], ids=[case[0] for case in B4_CASES]
)
def test_scan_source_flags_a_dynamic_import_at_an_unlisted_site(
    *,
    code: str,
    scanning: ModuleType,
    make_tree: TreeMaker,
    make_allow: AllowMaker,
) -> None:
    """Show that a dynamic import at an unlisted site is flagged (rule B4)."""
    # Arrange
    root = make_tree({"mod.py": code})

    # Act
    found = scanning.scan_source(root=root, allow=make_allow())

    # Assert
    assert [item.rule for item in found] == ["B4"]
    assert found[0].message.endswith(
        f"dynamic import not allowed here (rule B4; {HINT})"
    )


@pytest.mark.unit
def test_scan_source_accepts_a_dynamic_import_at_the_listed_site(
    scanning: ModuleType, make_tree: TreeMaker, make_allow: AllowMaker
) -> None:
    """Show that a dynamic import at the listed site is accepted."""
    # Arrange
    code = (
        "import importlib\n"
        "_EXPORTS: dict[str, str] = {'A': 'aoc_framework.site.a'}\n"
        "def load(module):\n"
        "    return importlib.import_module(module)\n"
    )
    root = make_tree({"site/__init__.py": code})
    allow = make_allow(DYNAMIC_SITES={"site/__init__.py": "aoc_framework."})

    # Act / Assert
    assert scanning.scan_source(root=root, allow=allow) == []


@pytest.mark.unit
def test_scan_source_flags_a_foreign_target_in_the_lazy_export_table(
    scanning: ModuleType, make_tree: TreeMaker, make_allow: AllowMaker
) -> None:
    """Show that a foreign target in the lazy export table is flagged."""
    # Arrange
    code = (
        "import importlib\n"
        "_EXPORTS: dict[str, str] = {\n"
        "    'A': 'aoc_framework.site.a',\n"
        "    'B': 'other.module',\n"
        "}\n"
        "importlib.import_module('other.module')\n"
    )
    root = make_tree({"site/__init__.py": code})
    allow = make_allow(DYNAMIC_SITES={"site/__init__.py": "aoc_framework."})

    # Act
    found = scanning.scan_source(root=root, allow=allow)

    # Assert
    assert [(item.rule, item.line) for item in found] == [("B4", 4), ("B4", 6)]
    assert "target other.module" in found[0].message


B5_CASES = [
    ("pyproject.toml", "from pathlib import Path\nPath('pyproject.toml')\n"),
    ("Path.home", "from pathlib import Path\nPath.home()\n"),
    ("expanduser", "import os\nos.path.expanduser('x')\n"),
    ("/etc", "x = '/etc/hosts'\n"),
    ("/usr", "x = '/usr/lib'\n"),
    ("/home", "x = '/home/someone'\n"),
    ("/tmp", "x = '/tmp/work'\n"),  # noqa: S108  # a path string, not a temp file
    ("~", "x = '~/data'\n"),
    ("Path.cwd", "from pathlib import Path\nPath.cwd()\n"),
    ("os.getcwd", "import os\nos.getcwd()\n"),
    ('os.environ["HOME"]', "import os\nx = os.environ['HOME']\n"),
    ("XDG_", "x = 'XDG_CONFIG_HOME'\n"),
    ("__file__", "x = __file__\n"),
]


@pytest.mark.unit
@pytest.mark.parametrize(("pattern", "code"), B5_CASES, ids=[c[0] for c in B5_CASES])
def test_scan_source_flags_a_new_reference_outside_the_tree(
    *,
    pattern: str,
    code: str,
    scanning: ModuleType,
    make_tree: TreeMaker,
    make_allow: AllowMaker,
) -> None:
    """Show that a new reference to a place outside the tree is flagged (rule B5)."""
    # Arrange
    root = make_tree({"users/mod.py": code})

    # Act
    found = scanning.scan_source(root=root, allow=make_allow())

    # Assert
    assert [item.rule for item in found] == ["B5"], pattern
    assert found[0].message.startswith("users/mod.py:")
    assert found[0].message.endswith(f"(rule B5; {HINT})")
    assert f"[{pattern}]" in found[0].message


@pytest.mark.unit
def test_scan_source_accepts_a_listed_reference_and_skips_docstrings(
    scanning: ModuleType, make_tree: TreeMaker, make_allow: AllowMaker
) -> None:
    """Show that a listed reference is accepted and docstrings are skipped."""
    # Arrange
    code = (
        '"""Mentions pyproject.toml, /usr and ~ in prose only."""\n'
        "def find():\n"
        '    """Also /etc and Path.home."""\n'
        "    return 'pyproject.toml'\n"
    )
    root = make_tree({"users/mod.py": code})
    allow = make_allow(REFERENCES={("users/mod.py", "pyproject.toml"): "lookup"})

    # Act / Assert
    assert scanning.scan_source(root=root, allow=allow) == []


@pytest.mark.unit
def test_scan_source_reports_files_relative_to_the_package_and_sorted(
    scanning: ModuleType, make_tree: TreeMaker, make_allow: AllowMaker
) -> None:
    """Show that violations name files relative to the package, sorted."""
    # Arrange
    root = make_tree({"b/y.py": "import utils\n", "a/x.py": "import aoc\n"})

    # Act
    found = scanning.scan_source(root=root, allow=make_allow())

    # Assert
    assert [item.file for item in found] == ["a/x.py", "b/y.py"]


@pytest.mark.unit
def test_imports_lists_the_absolute_top_level_modules(
    scanning: ModuleType, make_tree: TreeMaker
) -> None:
    """Show that the import listing names the absolute top-level modules only."""
    # Arrange
    code = (
        "import aocd.models\nfrom urllib3 import PoolManager\nfrom . import sibling\n"
    )
    root = make_tree({"mod.py": code})

    # Act
    records = scanning.imports(root=root)

    # Assert
    assert [(item.file, item.line, item.module) for item in records] == [
        ("mod.py", 1, "aocd"),
        ("mod.py", 2, "urllib3"),
    ]
