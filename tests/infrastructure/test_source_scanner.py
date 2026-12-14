"""Unit tests: the shared source scanner of the syntax guards (feature 014).

The scanner (``source_scanner.py``) is tested on strings and temporary trees. Every
banned form below is built by concatenation or kept in a string, so this file itself
never uses a banned form.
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
