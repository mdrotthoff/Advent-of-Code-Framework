"""Unit tests: the project calls the framework by keyword (FR-003, SC-002).

The scanner (``callsites.py``) is tested on temporary trees; the last tests scan the
real repository. Rules C1 (function) and C2 (constructor) are strict; C3 (a method
name that the framework defines) is a documented name heuristic with a short list of
excluded names, kept in ``excluded_names.py``.
"""

from __future__ import annotations

# Standard libraries
from typing import TYPE_CHECKING

# Third-party packages
import pytest

# Local application
# None

if TYPE_CHECKING:
    from pathlib import Path
    from types import ModuleType

PATHS = "src/aoc_framework/users/paths.py"
FRAMEWORK = {
    "src/aoc_framework/__init__.py": "",
    "src/aoc_framework/users/__init__.py": "",
    PATHS: (
        "def data_dir(folder):\n"
        "    return folder\n"
        "\n"
        "\n"
        "def helper(value):\n"
        "    return value\n"
        "\n"
        "\n"
        "def uses_helper():\n"
        "    return helper(value=1)\n"
        "\n"
        "\n"
        "class Layout:\n"
        "    def __init__(self, root):\n"
        "        self.root = root\n"
        "\n"
        "    def read(self, name):\n"
        "        return name\n"
    ),
}
IMPORTED = "from aoc_framework.users.paths import data_dir, Layout\n"
KEYWORDS = (
    IMPORTED
    + 'data_dir(folder="x")\nLayout(root="r")\nLayout(root="r").read(name="n")\n'
)
STANDARD_LIBRARY = (
    "import json\nfrom pathlib import Path\njson.dumps('x')\nPath('a').exists()\n"
)
DUNDER_SUPER = (
    "class E(Exception):\n"
    "    def __init__(self, m):\n"
    "        super().__init__('text', details={})\n"
)
MATCH_PATTERN = IMPORTED + "match value:\n    case Layout(r):\n        pass\n"
ALIAS = IMPORTED + "build = Layout\nbuild('r')\n"


def build(*, root: Path, files: dict[str, str]) -> Path:
    """Write the framework and ``files`` under ``root`` and return ``root``."""
    for name, text in {**FRAMEWORK, **files}.items():
        path = root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
    return root


def scan(
    *, root: Path, callsites: ModuleType, excluded: tuple[str, ...] = ()
) -> list[tuple[str, int, str]]:
    """Return the violations of ``root`` as ``(file, line, rule)`` triples."""
    found = callsites.scan_calls(root=root, excluded=excluded)
    return [(item.file, item.line, item.rule) for item in found]


@pytest.mark.infrastructure
@pytest.mark.parametrize(
    ("source", "rule"),
    [
        (IMPORTED + 'data_dir("x")\n', "C1"),
        ("from aoc_framework.users.paths import data_dir as d\nd('x')\n", "C1"),
        ("from aoc_framework.users import paths\npaths.data_dir('x')\n", "C1"),
        ("import aoc_framework.users.paths as p\np.data_dir('x')\n", "C1"),
        (
            (
                "import aoc_framework.users.paths\n"
                "aoc_framework.users.paths.data_dir('x')\n"
            ),
            "C1",
        ),
        (IMPORTED + 'Layout("r")\n', "C2"),
        ("from aoc_framework.users import paths\npaths.Layout('r')\n", "C2"),
        (IMPORTED + "data_dir(*things)\n", "C1"),
    ],
)
def test_a_positional_call_to_an_imported_framework_name_is_found(
    tmp_path: Path, callsites: ModuleType, source: str, rule: str
) -> None:
    """Show that a positional call to an imported framework name is found."""
    # Arrange
    root = build(root=tmp_path, files={"tests/test_a.py": source})

    # Act / Assert
    assert scan(root=root, callsites=callsites) == [("tests/test_a.py", 2, rule)]


@pytest.mark.infrastructure
def test_a_positional_call_inside_the_defining_framework_file_is_found(
    tmp_path: Path, callsites: ModuleType
) -> None:
    """Show that a positional call inside the defining framework file is found."""
    # Arrange
    paths = FRAMEWORK[PATHS].replace("helper(value=1)", "helper(1)")
    root = build(root=tmp_path, files={PATHS: paths})

    # Act / Assert
    assert scan(root=root, callsites=callsites) == [(PATHS, 10, "C1")]


@pytest.mark.infrastructure
def test_a_method_with_a_framework_method_name_is_found_unless_excluded(
    tmp_path: Path, callsites: ModuleType
) -> None:
    """Show that a method with a framework method name is found unless excluded."""
    # Arrange
    source = "def f(layout):\n    return layout.read('x')\n"
    root = build(root=tmp_path, files={"tests/test_a.py": source})

    # Act / Assert
    assert scan(root=root, callsites=callsites) == [("tests/test_a.py", 2, "C3")]
    assert scan(root=root, callsites=callsites, excluded=("read",)) == []


@pytest.mark.infrastructure
def test_the_messages_name_the_file_the_line_the_callee_and_the_rule(
    tmp_path: Path, callsites: ModuleType
) -> None:
    """Show that the messages name the file the line the callee and the rule."""
    # Arrange
    source = IMPORTED + 'data_dir("x")\nLayout("r")\nlayout = None\nlayout.read("n")\n'
    root = build(root=tmp_path, files={"tests/test_a.py": source})

    # Act
    messages = [item.message for item in callsites.scan_calls(root=root, excluded=())]

    # Assert
    assert messages == [
        "tests/test_a.py:2: positional argument in call to data_dir (rule C1)",
        (
            "tests/test_a.py:3: positional argument in call to constructor Layout "
            "(rule C2)"
        ),
        "tests/test_a.py:5: positional argument in call to method read (rule C3)",
    ]


@pytest.mark.infrastructure
@pytest.mark.parametrize(
    "source",
    [KEYWORDS, STANDARD_LIBRARY, DUNDER_SUPER, MATCH_PATTERN, ALIAS],
    ids=["keywords", "standard-library", "dunder-super", "match-pattern", "alias"],
)
def test_calls_that_are_not_positional_framework_calls_are_not_found(
    tmp_path: Path, callsites: ModuleType, source: str
) -> None:
    """Show that calls that are not positional framework calls are not found."""
    # Arrange
    root = build(root=tmp_path, files={"tests/test_a.py": source})

    # Act / Assert
    assert scan(root=root, callsites=callsites) == []


@pytest.mark.infrastructure
def test_the_excluded_names_have_a_reason_and_are_framework_methods(
    callsites: ModuleType, excluded_names: ModuleType, repository_root: Path
) -> None:
    """Show that the excluded names have a reason and are framework methods."""
    # Arrange
    methods = callsites.collect_names(root=repository_root).methods

    # Act / Assert
    for name, reason in excluded_names.EXCLUDED_NAMES:
        assert reason.strip(), f"{name}: an excluded name needs a reason"
        assert name in methods, f"{name}: stale, the framework defines no such method"


@pytest.mark.infrastructure
def test_the_real_repository_calls_the_framework_by_keyword(
    callsites: ModuleType, excluded_names: ModuleType, repository_root: Path
) -> None:
    """Show that the real repository calls the framework by keyword."""
    # Arrange
    names = callsites.collect_names(root=repository_root)
    scanned = callsites.python_files(root=repository_root)
    excluded = tuple(name for name, _reason in excluded_names.EXCLUDED_NAMES)

    # Act / Assert
    assert len(scanned) >= 200
    assert len(names.functions) >= 50
    assert len(names.classes) >= 20
    assert len(names.methods) >= 20
    found = callsites.scan_calls(root=repository_root, excluded=excluded)
    assert [item.message for item in found] == []
