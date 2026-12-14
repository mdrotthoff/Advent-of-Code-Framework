"""Unit tests for the test-tree boundary scanner, rules T1 and T2 (FR-006).

The stale-entry check of the allow-lists is tested here too (it covers every category).
"""

# Standard libraries
from collections.abc import Callable
from pathlib import Path
from types import ModuleType, SimpleNamespace

# Third-party packages
import pytest

# Local application
# None

TreeMaker = Callable[..., Path]
AllowMaker = Callable[..., SimpleNamespace]
HINT = "see tests/aoc_framework/package/allowlists.py"


def make_tests(make_tree: TreeMaker, files: dict[str, str]) -> Path:
    """Write ``files`` below ``tests/`` of a temporary repository; return its root."""
    return make_tree(files, kind="tests")


@pytest.mark.unit
@pytest.mark.parametrize("code", ["import utils\n", "from aoc.y2025 import day_01\n"])
def test_scan_tests_flags_an_import_of_solution_or_helper_code(
    code: str, scanning: ModuleType, make_tree: TreeMaker, make_allow: AllowMaker
) -> None:
    """Show that a test importing solution or helper code is flagged (rule T1)."""
    # Arrange
    root = make_tests(make_tree, {"aoc_framework/users/unit/test_x.py": code})

    # Act
    found = scanning.scan_tests(root=root, allow=make_allow())

    # Assert
    assert [item.rule for item in found] == ["T1"]
    name = code.split()[1].split(".", maxsplit=1)[0]
    assert found[0].message == (
        f"aoc_framework/users/unit/test_x.py:1: test imports {name} (rule T1)"
    )


T2_TRIGGERS = [
    ("subprocess call", "import subprocess\nsubprocess.run(['x'], check=True)\n"),
    ("imported name", "from subprocess import run\nrun(['x'], check=True)\n"),
    ("os.system", "import os\nos.system('x')\n"),
    ("os.popen", "import os\nos.popen('x')\n"),
    (
        "multiprocessing",
        "import multiprocessing\nmultiprocessing.Process(target=print)\n",
    ),
    ("sys.executable", "import sys\nargs = [sys.executable, '-c', 'pass']\n"),
    ("project file", "from pathlib import Path\nPath('pyproject.toml').read_text()\n"),
]


@pytest.mark.unit
@pytest.mark.parametrize(
    "code", [case[1] for case in T2_TRIGGERS], ids=[case[0] for case in T2_TRIGGERS]
)
def test_scan_tests_flags_a_fresh_process_or_project_file_test_not_listed(
    *,
    code: str,
    scanning: ModuleType,
    make_tree: TreeMaker,
    make_allow: AllowMaker,
) -> None:
    """Show that an unlisted fresh-process or project-file test is flagged (rule T2)."""
    # Arrange
    root = make_tests(make_tree, {"aoc_framework/users/unit/test_x.py": code})

    # Act
    found = scanning.scan_tests(root=root, allow=make_allow())

    # Assert
    assert [item.rule for item in found] == ["T2"]
    assert found[0].message.endswith(
        "fresh-process or project-file test not on the exception list "
        f"(rule T2; {HINT})"
    )


@pytest.mark.unit
def test_scan_tests_accepts_a_listed_exception(
    scanning: ModuleType, make_tree: TreeMaker, make_allow: AllowMaker
) -> None:
    """Show that a listed fresh-process test is accepted."""
    # Arrange
    code = "import subprocess\nsubprocess.run(['x'], check=True)\n"
    root = make_tests(make_tree, {"aoc_framework/users/unit/test_x.py": code})
    allow = make_allow(
        TEST_EXCEPTIONS={"aoc_framework/users/unit/test_x.py": "starts a process"}
    )

    # Act / Assert
    assert scanning.scan_tests(root=root, allow=allow) == []


@pytest.mark.unit
def test_scan_tests_ignores_docstrings_and_plain_constants(
    scanning: ModuleType, make_tree: TreeMaker, make_allow: AllowMaker
) -> None:
    """Show that docstrings and plain constants do not trigger rule T2."""
    # Arrange
    code = (
        '"""Mentions subprocess, sys.executable and pyproject.toml."""\n'
        "import subprocess\n"
        "def test_it():\n"
        '    """Also pyproject.toml."""\n'
        "    return subprocess.DEVNULL\n"
    )
    root = make_tests(make_tree, {"aoc_framework/users/unit/test_x.py": code})

    # Act / Assert
    assert scanning.scan_tests(root=root, allow=make_allow()) == []


@pytest.mark.unit
def test_scan_tests_skips_the_guard_folder_and_non_test_files(
    scanning: ModuleType, make_tree: TreeMaker, make_allow: AllowMaker
) -> None:
    """Show that the guard folder and modules that are not tests are skipped."""
    # Arrange
    files = {
        "aoc_framework/package/unit/test_sample.py": "import utils\n",
        "aoc_framework/users/helpers.py": "import utils\n",
        "aoc_framework/users/conftest.py": "import utils\n",
    }
    root = make_tests(make_tree, files)

    # Act
    found = scanning.scan_tests(root=root, allow=make_allow())

    # Assert
    assert [item.file for item in found] == ["aoc_framework/users/conftest.py"]


@pytest.mark.unit
def test_stale_entries_name_every_unused_entry_and_say_how_to_fix_it(
    scanning: ModuleType, make_tree: TreeMaker, make_allow: AllowMaker
) -> None:
    """Show that every unused allow-list entry is named with the fix."""
    # Arrange
    root = make_tree({"mod.py": "import aocd\n"})
    allow = make_allow(
        THIRD_PARTY=frozenset({"aocd", "urllib3"}),
        THIRD_PARTY_EXCEPTIONS={("mod.py", "bs4"): "temporary"},
        REFERENCES={("mod.py", "~"): "old"},
        DYNAMIC_SITES={"site/__init__.py": "aoc_framework."},
        TEST_EXCEPTIONS={"aoc_framework/users/unit/test_gone.py": "old"},
    )

    # Act
    stale = scanning.stale_entries(root=root, allow=allow)

    # Assert
    assert len(stale) == 5
    assert all(
        "delete it from tests/aoc_framework/package/allowlists.py" in text
        for text in stale
    )
    joined = "\n".join(stale)
    for expected in ("urllib3", "bs4", "'~'", "site/__init__.py", "test_gone.py"):
        assert expected in joined


@pytest.mark.unit
def test_stale_entries_are_empty_when_every_entry_is_used(
    scanning: ModuleType, make_tree: TreeMaker, make_allow: AllowMaker
) -> None:
    """Show that no entry is stale when every entry is used."""
    # Arrange
    root = make_tree({"mod.py": "import aocd\nx = '~'\n"})
    tests_root = make_tree(
        {"aoc_framework/users/unit/test_x.py": "import os\nos.system('x')\n"},
        kind="tests",
    )
    assert tests_root == root
    allow = make_allow(
        THIRD_PARTY=frozenset({"aocd"}),
        REFERENCES={("mod.py", "~"): "reason"},
        TEST_EXCEPTIONS={"aoc_framework/users/unit/test_x.py": "reason"},
    )

    # Act / Assert
    assert scanning.stale_entries(root=root, allow=allow) == []


@pytest.mark.unit
@pytest.mark.parametrize(
    "name",
    [
        "bdd/001-multi-user-support/test_sign_in_bdd.py",
        "bdd/001-multi-user-support/conftest.py",
        "support/fake_site.py",
        "support/steps/users.py",
    ],
)
def test_scan_tests_covers_the_bdd_and_support_trees(
    name: str, scanning: ModuleType, make_tree: TreeMaker, make_allow: AllowMaker
) -> None:
    """A forbidden import is flagged in a moved BDD file and in any support module."""
    # Arrange
    root = make_tests(make_tree, {name: "import aoc\n"})

    # Act
    found = scanning.scan_tests(root=root, allow=make_allow())

    # Assert
    assert [(item.file, item.rule) for item in found] == [(name, "T1")]


@pytest.mark.unit
def test_scan_tests_reads_a_support_module_that_is_not_named_like_a_test(
    scanning: ModuleType, make_tree: TreeMaker, make_allow: AllowMaker
) -> None:
    """Every ``*.py`` under ``tests/support`` is scanned, unlike the module folders."""
    # Arrange
    files = {"support/helper.py": "import subprocess\nsubprocess.run(['x'])\n"}
    root = make_tests(make_tree, files)

    # Act
    found = scanning.scan_tests(root=root, allow=make_allow())

    # Assert
    assert [(item.file, item.rule) for item in found] == [("support/helper.py", "T2")]


@pytest.mark.unit
def test_scan_tests_accepts_a_listed_exception_of_a_support_module(
    scanning: ModuleType, make_tree: TreeMaker, make_allow: AllowMaker
) -> None:
    """The exception list is keyed by the path relative to ``tests/``."""
    # Arrange
    files = {"support/helper.py": "import subprocess\nsubprocess.run(['x'])\n"}
    root = make_tests(make_tree, files)
    allow = make_allow(TEST_EXCEPTIONS={"support/helper.py": "starts a process"})

    # Act / Assert
    assert scanning.scan_tests(root=root, allow=allow) == []
