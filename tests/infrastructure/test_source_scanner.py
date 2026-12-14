"""Unit tests: the shared source scanner of the syntax guards (feature 014).

The scanner (``source_scanner.py``) is tested on strings and temporary trees. Every
banned form below is built by concatenation or kept in a string, so this file itself
never uses a banned form.
"""

from __future__ import annotations

# Standard libraries
import ast
from typing import TYPE_CHECKING

# Third-party packages
import pytest

# Local application
# None

if TYPE_CHECKING:
    from pathlib import Path
    from types import ModuleType

LAZY = "la" + "zy"
FUTURE = "from __future__ import annotations\n"


@pytest.mark.infrastructure
def test_source_files_lists_python_files_sorted_and_skips_caches(
    source_scanner: ModuleType, tmp_path: Path
) -> None:
    """Show that source files lists python files sorted and skips caches."""
    # Arrange
    for name in ("pkg/b.py", "pkg/a.py", "pkg/__pycache__/c.py", "pkg/notes.md"):
        target = tmp_path / name
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text("x = 1\n", encoding="utf-8")

    # Act
    found = source_scanner.source_files(root=tmp_path, trees=("pkg",))

    # Assert
    assert [path.name for path in found] == ["a.py", "b.py"]


@pytest.mark.infrastructure
@pytest.mark.parametrize(
    ("source", "expected"),
    [
        (f"{LAZY} import os\n", [1]),
        (f"x = 1\n{LAZY} from os import path\n", [2]),
        (f"def f():\n    {LAZY} import os\n", [2]),
        (f"{LAZY} = 1\n", []),
        (f"# {LAZY} import os\n", []),
        (f'text = "{LAZY} import os"\n', []),
        (f"{LAZY}_import = 1\n", []),
        ("import os\n", []),
    ],
)
def test_lazy_import_lines_finds_only_the_keyword_before_an_import(
    source_scanner: ModuleType, source: str, expected: list[int]
) -> None:
    """Show that lazy import lines finds only the keyword before an import."""
    # Act
    found = source_scanner.lazy_import_lines(source=source)

    # Assert
    assert found == expected


@pytest.mark.infrastructure
@pytest.mark.parametrize(
    ("source", "expected"),
    [
        ("try:\n    pass\nexcept OSError, ValueError:\n    pass\n", [3]),
        ("try:\n    pass\nexcept (OSError, ValueError):\n    pass\n", []),
        ("try:\n    pass\nexcept OSError:\n    pass\n", []),
        ("try:\n    pass\nexcept (OSError, ValueError) as error:\n    pass\n", []),
        ("try:\n    pass\nexcept:\n    pass\n", []),
        ("text = 'except A, B:'\n", []),
    ],
)
def test_bare_except_lines_finds_a_tuple_without_parentheses(
    source_scanner: ModuleType, source: str, expected: list[int]
) -> None:
    """Show that bare except lines finds a tuple without parentheses."""
    # Act
    found = source_scanner.bare_except_lines(source=source)

    # Assert
    assert found == expected


@pytest.mark.infrastructure
def test_bare_except_lines_reports_a_file_that_does_not_parse(
    source_scanner: ModuleType,
) -> None:
    """Show that bare except lines reports a file that does not parse."""
    # Act
    found = source_scanner.bare_except_lines(source="def broken(:\n")

    # Assert
    assert found == [1]


@pytest.mark.infrastructure
@pytest.mark.parametrize(
    ("source", "expected"),
    [
        ("from typing import TYPE_CHECKING\nif TYPE_CHECKING:\n    import os\n", True),
        ("import typing\nif typing.TYPE_CHECKING:\n    import os\n", True),
        ("class A:\n    item: A | None = None\n", True),
        ("class A:\n    def f(self) -> A:\n        return self\n", True),
        ("def f() -> B:\n    pass\n\n\nclass B:\n    pass\n", True),
        ("class B:\n    pass\n\n\ndef f() -> B:\n    pass\n", False),
        ("def f() -> 'B':\n    pass\n\n\nclass B:\n    pass\n", False),
        ("import os\n\n\ndef f(path: os.PathLike) -> int:\n    return 1\n", False),
        ("x = 1\n", False),
    ],
)
def test_needs_future_import_for_type_checking_and_forward_names(
    source_scanner: ModuleType, source: str, expected: bool
) -> None:
    """Show that a future import is needed for type checking and forward names."""
    # Act
    found = source_scanner.needs_future_import(source=source)

    # Assert
    assert found is expected


@pytest.mark.infrastructure
@pytest.mark.parametrize(
    ("source", "expected"),
    [
        (f'"""Doc."""\n\n{FUTURE}\nimport os\n', True),
        (f"{FUTURE}import os\n", True),
        ("import os\n", False),
        ("from __future__ import division\n", False),
    ],
)
def test_has_future_import_finds_the_annotations_import(
    source_scanner: ModuleType, source: str, expected: bool
) -> None:
    """Show that has future import finds the annotations import."""
    # Act
    found = source_scanner.has_future_import(source=source)

    # Assert
    assert found is expected


SECTIONED = (
    '"""Doc."""\n\n'
    "# Standard libraries\nimport os\n\n"
    "# Third-party packages\nimport pytest\n\n"
    "# Local application\nfrom aoc_framework import users\n\n"
    "X = os, pytest, users\n"
)
EMPTY_THIRD = (
    '"""Doc."""\n\n'
    "# Standard libraries\nimport os\n\n"
    "# Third-party packages\n# None\n"
    "# Local application\nfrom aoc_framework import users\n\n"
    "X = os, users\n"
)
ALL_EMPTY = (
    '"""Doc."""\n\n'
    "# Standard libraries\n# None\n\n"
    "# Third-party packages\n# None\n\n"
    "# Local application\n# None\n\n"
    "def load() -> None:\n    import os  # noqa: PLC0415\n\n    os.getcwd()\n"
)


def sections(*, scanner: ModuleType, source: str) -> list[str]:
    """Return the messages of the import section check for ``source``."""
    return [message for _, message in scanner.import_section_problems(source=source)]


@pytest.mark.infrastructure
@pytest.mark.parametrize("source", [SECTIONED, EMPTY_THIRD, ALL_EMPTY])
def test_a_correct_module_has_no_section_problem(
    source_scanner: ModuleType, source: str
) -> None:
    """Show that a module with the three sections (empty ones marked) is correct."""
    # Act / Assert
    assert sections(scanner=source_scanner, source=source) == []


@pytest.mark.infrastructure
@pytest.mark.parametrize("source", ["", '"""Doc."""\n', FUTURE, "X = 1\n"])
def test_a_module_without_imports_has_no_sections(
    source_scanner: ModuleType, source: str
) -> None:
    """Show that a module without imports (even an empty one) needs no sections."""
    # Act / Assert
    assert sections(scanner=source_scanner, source=source) == []


@pytest.mark.infrastructure
def test_a_future_import_stands_before_the_sections(
    source_scanner: ModuleType,
) -> None:
    """Show that the future import is outside the sections and comes first."""
    # Arrange
    source = SECTIONED.replace('"""Doc."""\n\n', f'"""Doc."""\n\n{FUTURE}\n', 1)

    # Act / Assert
    assert sections(scanner=source_scanner, source=source) == []


@pytest.mark.infrastructure
def test_a_type_checking_block_is_not_a_section(source_scanner: ModuleType) -> None:
    """Show that a type checking block after the sections is not a section."""
    # Arrange
    source = (
        '"""Doc."""\n\n'
        "# Standard libraries\nfrom typing import TYPE_CHECKING\n\n"
        "# Third-party packages\n# None\n"
        "# Local application\n# None\n\n"
        "if TYPE_CHECKING:\n    from pathlib import Path\n\n"
        "X: Path\n"
    )

    # Act / Assert
    assert sections(scanner=source_scanner, source=source) == []


@pytest.mark.infrastructure
def test_a_missing_section_comment_is_reported(source_scanner: ModuleType) -> None:
    """Show that a module whose imports have no section comments is reported."""
    # Arrange
    source = '"""Doc."""\n\nimport os\n\nX = os\n'

    # Act
    found = sections(scanner=source_scanner, source=source)

    # Assert
    assert found == [
        "missing section comment '# Standard libraries'",
        "missing section comment '# Third-party packages'",
        "missing section comment '# Local application'",
    ]


@pytest.mark.infrastructure
def test_sections_out_of_order_are_reported(source_scanner: ModuleType) -> None:
    """Show that the three comments must come in the documented order."""
    # Arrange
    source = (
        SECTIONED.replace("# Third-party packages", "# Temp")
        .replace("# Local application", "# Third-party packages")
        .replace("# Temp", "# Local application")
    )

    # Act
    found = sections(scanner=source_scanner, source=source)

    # Assert
    assert found == ["section comments are out of order"]


@pytest.mark.infrastructure
def test_an_import_under_the_wrong_comment_is_reported(
    source_scanner: ModuleType,
) -> None:
    """Show that an import under the wrong comment is reported with its group."""
    # Arrange
    source = SECTIONED.replace("import os\n", "import pytest\n", 1).replace(
        "import pytest\n\n# Local", "import os\n\n# Local", 1
    )

    # Act
    found = sections(scanner=source_scanner, source=source)

    # Assert
    assert found == [
        "'pytest' belongs under '# Third-party packages'",
        "'os' belongs under '# Standard libraries'",
    ]


@pytest.mark.infrastructure
def test_an_empty_section_without_the_marker_is_reported(
    source_scanner: ModuleType,
) -> None:
    """Show that an empty section must say ``# None``."""
    # Arrange
    source = EMPTY_THIRD.replace("# None\n", "")

    # Act
    found = sections(scanner=source_scanner, source=source)

    # Assert
    assert found == ["empty section '# Third-party packages' lacks '# None'"]


@pytest.mark.infrastructure
def test_the_marker_in_a_section_with_imports_is_reported(
    source_scanner: ModuleType,
) -> None:
    """Show that ``# None`` under a section that has imports is reported."""
    # Arrange
    source = SECTIONED.replace(
        "# Standard libraries\n", "# Standard libraries\n# None\n"
    )

    # Act
    found = sections(scanner=source_scanner, source=source)

    # Assert
    assert found == ["'# None' stands in the non-empty section '# Standard libraries'"]


@pytest.mark.infrastructure
def test_an_import_after_code_is_reported(source_scanner: ModuleType) -> None:
    """Show that a top-level import after code is reported."""
    # Arrange
    source = SECTIONED + "import json\n"

    # Act
    found = sections(scanner=source_scanner, source=source)

    # Assert
    assert found == ["import after code: 'json'"]


@pytest.mark.infrastructure
def test_sections_in_a_module_without_imports_are_reported(
    source_scanner: ModuleType,
) -> None:
    """Show that section comments in a module without any import are reported."""
    # Arrange
    source = '"""Doc."""\n\n# Standard libraries\n# None\n\nX = 1\n'

    # Act
    found = sections(scanner=source_scanner, source=source)

    # Assert
    assert found == ["section comments in a module without imports"]


@pytest.mark.infrastructure
@pytest.mark.parametrize(
    ("statement", "group"),
    [
        ("import os", 0),
        ("from collections.abc import Mapping", 0),
        ("import pytest", 1),
        ("from aocd import models", 1),
        ("import aoc_framework", 2),
        ("from tools import release", 2),
        ("from tests.support import clocks", 2),
        ("from . import sibling", 2),
    ],
)
def test_an_import_is_classified_by_its_top_level_module(
    source_scanner: ModuleType, statement: str, group: int
) -> None:
    """Show that standard, third-party and local imports land in groups 0, 1 and 2."""
    # Arrange
    layout = source_scanner.section_layout(source=statement + "\n")

    # Act / Assert
    assert [entry.group for entry in layout.imports] == [group]


@pytest.mark.infrastructure
def test_the_layout_reports_where_the_sections_start_and_end(
    source_scanner: ModuleType,
) -> None:
    """Show that the layout names the first and last line the sections may use."""
    # Arrange
    source = f'"""Doc."""\n{FUTURE}\nimport os\n\nX = os\n'

    # Act
    layout = source_scanner.section_layout(source=source)

    # Assert
    assert (layout.start, layout.end) == (3, 6)
    assert layout.has_imports is True


@pytest.mark.infrastructure
def test_a_late_import_is_accepted_only_with_the_file_marker(
    source_scanner: ModuleType,
) -> None:
    """Show that imports after code pass only under the file-level E402 marker."""
    # Arrange
    marked = "# ruff: noqa: E402  # configure first\n" + SECTIONED + "import json\n"

    # Act
    found = sections(scanner=source_scanner, source=marked)

    # Assert
    assert found == []
    assert source_scanner.allows_late_imports(source=marked) is True
    assert source_scanner.allows_late_imports(source=SECTIONED) is False


GOOD_CLASS = '''class Sample:
    """Doc."""

    LIMIT = 1

    # Initialization
    def __init__(self) -> None:
        """Init."""

    # Public methods
    def alpha(self) -> None:
        """Alpha."""

    def beta(self) -> None:
        """Beta."""

    # Properties
    @property
    def size(self) -> int:
        """Size."""
        return 1

    # Private methods
    def _hidden(self) -> None:
        """Hidden."""

    # Dunder methods
    def __repr__(self) -> str:
        """Repr."""
        return "Sample"
'''


def layout_problems(*, scanner: ModuleType, source: str) -> list[str]:
    """Return the class-layout messages of ``source`` without their line numbers."""
    return [message for _, message in scanner.class_layout_problems(source=source)]


@pytest.mark.infrastructure
@pytest.mark.parametrize(
    ("definition", "group"),
    [
        ("def __init__(self): pass", 0),
        ("def __new__(cls): pass", 0),
        ("def __post_init__(self): pass", 0),
        ("def run(self): pass", 1),
        ("async def fetch(self): pass", 1),
        ("@classmethod\ndef make(cls): pass", 1),
        ("@staticmethod\ndef util(): pass", 1),
        ("@property\ndef size(self): pass", 2),
        ("@functools.cached_property\ndef size(self): pass", 2),
        ("@size.setter\ndef size(self, value): pass", 2),
        ("@property\ndef _size(self): pass", 2),
        ("def _hidden(self): pass", 3),
        ("@staticmethod\ndef _helper(): pass", 3),
        ("def __mangled(self): pass", 3),
        ("def __repr__(self): pass", 4),
        ("def __init_subclass__(cls): pass", 4),
    ],
)
def test_member_group_places_each_method_in_one_of_the_five_groups(
    source_scanner: ModuleType, definition: str, group: int
) -> None:
    """Show that a method lands in one of the five groups."""
    # Arrange
    node = ast.parse(definition).body[0]

    # Act
    found = source_scanner.member_group(node=node)

    # Assert
    assert found == group


@pytest.mark.infrastructure
def test_the_class_section_labels_are_the_five_agreed_texts(
    source_scanner: ModuleType,
) -> None:
    """Show that the five section comments are the agreed texts, in order."""
    # Act
    labels = source_scanner.CLASS_SECTIONS

    # Assert
    assert labels == (
        "# Initialization",
        "# Public methods",
        "# Properties",
        "# Private methods",
        "# Dunder methods",
    )


@pytest.mark.infrastructure
def test_class_members_include_decorators_and_the_comment_block_above(
    source_scanner: ModuleType,
) -> None:
    """Show that a member's segment starts at its decorator or its own comment block."""
    # Arrange
    source = (
        "class A:\n"  # 1
        "    # why this one\n"  # 2
        "    # is special\n"  # 3
        "    @property\n"  # 4
        "    def size(self) -> int:\n"  # 5
        "        return 1\n"  # 6
        "\n"  # 7
        "    def run(self) -> None:\n"  # 8
        "        pass\n"  # 9
    )
    node = ast.parse(source).body[0]

    # Act
    members = source_scanner.class_members(node=node, lines=source.splitlines())

    # Assert
    assert [(m.name, m.group, m.start, m.end) for m in members] == [
        ("size", 2, 2, 6),
        ("run", 1, 8, 9),
    ]


@pytest.mark.infrastructure
def test_a_class_in_the_agreed_layout_has_no_problem(
    source_scanner: ModuleType,
) -> None:
    """Show that a class with its sections in order and alphabetized passes."""
    # Act
    found = layout_problems(scanner=source_scanner, source=GOOD_CLASS)

    # Assert
    assert found == []


@pytest.mark.infrastructure
@pytest.mark.parametrize(
    ("source", "expected"),
    [
        ('class A:\n    """Doc."""\n', []),
        ("class A:\n    x: int = 1\n    y: str = ''\n", []),
        ("x = 1\n\n\ndef f() -> None:\n    pass\n", []),
        (
            "class A:\n    def f(self) -> None:\n        class B:\n            y = 1\n",
            ["A"],
        ),
        (
            "class A:\n    class B:\n        def g(self) -> None:\n            pass\n",
            ["B"],
        ),
    ],
)
def test_only_a_class_with_a_method_is_selected(
    source_scanner: ModuleType, source: str, expected: list[str]
) -> None:
    """Show that a class with only fields or a docstring is skipped."""
    # Act
    selected = source_scanner.layout_classes(tree=ast.parse(source))

    # Assert
    assert [node.name for node in selected] == expected


@pytest.mark.infrastructure
def test_an_exception_class_with_one_init_needs_the_initialization_section(
    source_scanner: ModuleType,
) -> None:
    """Show that a custom method of an exception class is ordered like any other."""
    # Arrange
    bare = "class E(Exception):\n    def __init__(self) -> None:\n        pass\n"
    marked = bare.replace("    def", "    # Initialization\n    def")

    # Act
    without = layout_problems(scanner=source_scanner, source=bare)
    with_label = layout_problems(scanner=source_scanner, source=marked)

    # Assert
    assert [m for m in without if "missing section comment" in m] == [
        "class E: missing section comment '# Initialization' before '__init__'"
    ]
    assert with_label == []


@pytest.mark.infrastructure
def test_a_missing_section_comment_is_reported_with_class_and_member(
    source_scanner: ModuleType,
) -> None:
    """Show that a missing section comment names the class and its first member."""
    # Arrange
    source = GOOD_CLASS.replace("    # Public methods\n", "")

    # Act
    found = layout_problems(scanner=source_scanner, source=source)

    # Assert
    assert found == [
        "class Sample: missing section comment '# Public methods' before 'alpha'"
    ]


@pytest.mark.infrastructure
def test_a_section_comment_for_an_empty_group_is_reported(
    source_scanner: ModuleType,
) -> None:
    """Show that a header without members under it is reported."""
    # Arrange
    source = GOOD_CLASS.replace(
        "    # Dunder methods\n    def __repr__(self) -> str:\n"
        '        """Repr."""\n        return "Sample"\n',
        "    # Dunder methods\n",
    )

    # Act
    found = layout_problems(scanner=source_scanner, source=source)

    # Assert
    assert found == ["class Sample: unexpected section comment '# Dunder methods'"]


@pytest.mark.infrastructure
def test_a_method_in_a_later_group_before_an_earlier_one_is_out_of_order(
    source_scanner: ModuleType,
) -> None:
    """Show that a private method before a public one is reported by name."""
    # Arrange
    source = (
        "class A:\n"
        "    # Private methods\n"
        "    def _b(self) -> None:\n        pass\n\n"
        "    # Public methods\n"
        "    def a(self) -> None:\n        pass\n"
    )

    # Act
    found = layout_problems(scanner=source_scanner, source=source)

    # Assert
    assert found == ["class A: 'a' is out of order, it comes after '_b'"]


@pytest.mark.infrastructure
def test_methods_of_one_group_must_be_alphabetized(
    source_scanner: ModuleType,
) -> None:
    """Show that two public methods in the wrong alphabetical order are reported."""
    # Arrange
    source = GOOD_CLASS.replace("def alpha", "def zeta")

    # Act
    found = layout_problems(scanner=source_scanner, source=source)

    # Assert
    assert found == ["class Sample: 'beta' is out of order, it comes after 'zeta'"]


@pytest.mark.infrastructure
def test_a_getter_and_its_setter_stay_together_in_one_section(
    source_scanner: ModuleType,
) -> None:
    """Show that property pairs of one name do not break the alphabetical order."""
    # Arrange
    source = (
        "class A:\n"
        "    # Properties\n"
        "    @property\n    def size(self) -> int:\n        return 1\n\n"
        "    @size.setter\n    def size(self, value: int) -> None:\n        pass\n"
    )

    # Act
    found = layout_problems(scanner=source_scanner, source=source)

    # Assert
    assert found == []


@pytest.mark.infrastructure
def test_a_field_after_the_first_method_is_reported(
    source_scanner: ModuleType,
) -> None:
    """Show that a field below a method breaks the fields-first rule."""
    # Arrange
    source = GOOD_CLASS + "\n    late: int = 1\n"

    # Act
    found = layout_problems(scanner=source_scanner, source=source)

    # Assert
    assert found == ["class Sample: statement after the first method"]


@pytest.mark.infrastructure
def test_fields_slots_and_nested_classes_come_before_the_first_section(
    source_scanner: ModuleType,
) -> None:
    """Show that slots, fields and a nested class before the sections pass."""
    # Arrange
    source = (
        "class A:\n"
        '    """Doc."""\n\n'
        '    __slots__ = ("x",)\n'
        "    LIMIT = 1\n\n"
        "    class Inner:\n        y = 1\n\n"
        "    # Public methods\n"
        "    def run(self) -> None:\n        pass\n"
    )

    # Act
    found = layout_problems(scanner=source_scanner, source=source)

    # Assert
    assert found == []


@pytest.mark.infrastructure
def test_a_member_comment_block_travels_below_the_section_comment(
    source_scanner: ModuleType,
) -> None:
    """Show that a comment about a method may stand between the label and the def."""
    # Arrange
    source = (
        "class A:\n"
        "    # Public methods\n"
        "    # Why this runs first.\n"
        "    def run(self) -> None:\n        pass\n"
    )

    # Act
    found = layout_problems(scanner=source_scanner, source=source)

    # Assert
    assert found == []


@pytest.mark.infrastructure
def test_a_nested_class_with_methods_is_checked_on_its_own(
    source_scanner: ModuleType,
) -> None:
    """Show that the labels of a nested class are not read as the outer class's."""
    # Arrange
    source = (
        "class Outer:\n"
        "    class Inner:\n"
        "        # Public methods\n"
        "        def run(self) -> None:\n            pass\n\n"
        "    # Public methods\n"
        "    def go(self) -> None:\n        pass\n"
    )

    # Act
    found = layout_problems(scanner=source_scanner, source=source)

    # Assert
    assert found == []


@pytest.mark.infrastructure
def test_a_section_comment_with_the_wrong_indentation_is_not_a_label(
    source_scanner: ModuleType,
) -> None:
    """Show that a header must stand at the class-body indentation."""
    # Arrange
    source = "class A:\n# Public methods\n    def run(self) -> None:\n        pass\n"

    # Act
    found = layout_problems(scanner=source_scanner, source=source)

    # Assert
    assert found == ["class A: missing section comment '# Public methods' before 'run'"]


@pytest.mark.infrastructure
def test_a_module_that_does_not_parse_is_reported(
    source_scanner: ModuleType,
) -> None:
    """Show that a syntax error is a problem, not a crash."""
    # Act
    found = source_scanner.class_layout_problems(source="class A(:\n")

    # Assert
    assert [message for _, message in found] == ["does not parse"]
