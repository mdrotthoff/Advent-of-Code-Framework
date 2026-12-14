"""Unit tests: the shared source scanner of the syntax guards (feature 014).

The scanner (``source_scanner.py``) is tested on strings and temporary trees. Every
banned form below is built by concatenation or kept in a string, so this file itself
never uses a banned form.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

import pytest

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
