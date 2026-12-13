"""Unit tests: the behavior-file guard (feature 013, FR-024 and FR-025).

The scanner (``behavior_scanner.py``) is tested on temporary trees; the last tests run
the whole guard on the real repository, with its legacy list ``legacy_behavior.toml``,
and check that the skill that writes the files describes the Tests column.
"""

from pathlib import Path
from typing import TYPE_CHECKING

import pytest

if TYPE_CHECKING:
    from types import ModuleType

REPOSITORY = Path(__file__).resolve().parents[2]
SKILL = REPOSITORY / ".claude" / "skills" / "extract-python-behavior" / "SKILL.md"
MODULE = "src/aoc_framework/users/naming.py"
FILE = "behavior/src/aoc_framework/users/naming.md"
PACKAGE_INIT = "src/aoc_framework/users/__init__.py"
TOOL = "tools/release.py"
GOOD_TABLE = (
    "| case | expected | tests | note |\n"
    "| ---- | -------- | ----- | ---- |\n"
    "| plain_name | `alex` | test_derive_plain_name_alex | happy |\n"
)


def write(*, root: Path, relative: str, text: str) -> None:
    """Write ``text`` to ``relative`` under ``root``, creating its folders."""
    target = root / relative
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(text, encoding="utf-8")


def behavior_text(*, table: str = GOOD_TABLE) -> str:
    """Return the text of a behavior file with one section and ``table``."""
    return f"# `{MODULE}`\n\n## `derive()`\n\nDerives a name.\n\n{table}"


def legacy_text(*, maximum: int, modules: tuple[str, ...]) -> str:
    """Return the text of a legacy list with ``modules`` and the given ``maximum``."""
    entries = "".join(
        f'\n[[entry]]\nmodule = "{module}"\nreason = "made up"\nbranch = "B999"\n'
        for module in modules
    )
    return f"maximum = {maximum}\n{entries}"


def build_tree(
    *,
    root: Path,
    modules: tuple[str, ...] = (MODULE,),
    behavior: dict[str, str] | None = None,
    legacy: str | None = None,
) -> None:
    """Build a made-up repository: source modules, behavior files and a legacy list."""
    for module in modules:
        write(root=root, relative=module, text="VALUE = 1\n")
    for relative, text in (behavior or {}).items():
        write(root=root, relative=relative, text=text)
    write(
        root=root,
        relative="tests/infrastructure/legacy_behavior.toml",
        text=legacy if legacy is not None else legacy_text(maximum=0, modules=()),
    )


@pytest.mark.infrastructure
def test_problems_module_with_a_complete_file_has_none(
    behavior_scanner: ModuleType, tmp_path: Path
) -> None:
    """A module with a behavior file whose rows all name a test passes."""
    # Arrange
    build_tree(root=tmp_path, behavior={FILE: behavior_text()})

    # Act
    found = behavior_scanner.problems(root=tmp_path)

    # Assert
    assert found == []


@pytest.mark.infrastructure
def test_problems_module_without_a_file_is_named(
    behavior_scanner: ModuleType, tmp_path: Path
) -> None:
    """A module that has no behavior file and is not listed is named."""
    # Arrange
    build_tree(root=tmp_path)

    # Act
    found = behavior_scanner.problems(root=tmp_path)

    # Assert
    assert found == [f"missing behavior file for {MODULE}"]


@pytest.mark.infrastructure
def test_problems_file_whose_module_is_gone_is_named_as_orphan(
    behavior_scanner: ModuleType, tmp_path: Path
) -> None:
    """A behavior file with no module behind it is reported as an orphan."""
    # Arrange
    build_tree(
        root=tmp_path,
        behavior={
            FILE: behavior_text(),
            "behavior/tools/gone.md": "# `tools/gone.py`\n",
        },
    )

    # Act
    found = behavior_scanner.problems(root=tmp_path)

    # Assert
    assert found == ["orphan behavior file behavior/tools/gone.md"]


@pytest.mark.infrastructure
def test_problems_row_without_a_named_test_is_named(
    behavior_scanner: ModuleType, tmp_path: Path
) -> None:
    """A table row whose Tests cell names no test is reported with its case."""
    # Arrange
    table = GOOD_TABLE + "| odd_name | `x` | | edge |\n"
    build_tree(root=tmp_path, behavior={FILE: behavior_text(table=table)})

    # Act
    found = behavior_scanner.problems(root=tmp_path)

    # Assert
    assert found == [f'{FILE}: row "odd_name" names no test']


@pytest.mark.infrastructure
def test_problems_row_with_text_but_no_test_name_is_named(
    behavior_scanner: ModuleType, tmp_path: Path
) -> None:
    """A Tests cell that holds words but no ``test_`` name does not count."""
    # Arrange
    table = GOOD_TABLE.replace("test_derive_plain_name_alex", "covered elsewhere")
    build_tree(root=tmp_path, behavior={FILE: behavior_text(table=table)})

    # Act
    found = behavior_scanner.problems(root=tmp_path)

    # Assert
    assert found == [f'{FILE}: row "plain_name" names no test']


@pytest.mark.infrastructure
def test_problems_xfail_row_with_its_issue_names_a_test(
    behavior_scanner: ModuleType, tmp_path: Path
) -> None:
    """A defect row names its strict ``xfail`` test and the issue; that counts."""
    # Arrange
    table = GOOD_TABLE.replace(
        "test_derive_plain_name_alex", "test_derive_odd_name_x (xfail #12)"
    )
    build_tree(root=tmp_path, behavior={FILE: behavior_text(table=table)})

    # Act
    found = behavior_scanner.problems(root=tmp_path)

    # Assert
    assert found == []


@pytest.mark.infrastructure
def test_problems_table_without_a_tests_column_is_named(
    behavior_scanner: ModuleType, tmp_path: Path
) -> None:
    """A table whose header has no Tests column is reported once."""
    # Arrange
    table = "| case | expected | note |\n| --- | --- | --- |\n| a | `1` | happy |\n"
    build_tree(root=tmp_path, behavior={FILE: behavior_text(table=table)})

    # Act
    found = behavior_scanner.problems(root=tmp_path)

    # Assert
    assert found == [f"{FILE}: table without a Tests column"]


@pytest.mark.infrastructure
def test_problems_escaped_pipe_does_not_split_a_cell(
    behavior_scanner: ModuleType, tmp_path: Path
) -> None:
    """An escaped pipe inside a cell stays in that cell, so the Tests cell is found."""
    # Arrange
    table = GOOD_TABLE.replace("`alex`", "`a \\| b`")
    build_tree(root=tmp_path, behavior={FILE: behavior_text(table=table)})

    # Act
    found = behavior_scanner.problems(root=tmp_path)

    # Assert
    assert found == []


@pytest.mark.infrastructure
def test_problems_file_that_documents_no_behavior_passes(
    behavior_scanner: ModuleType, tmp_path: Path
) -> None:
    """A file with only a heading and the no-behavior note has no table to check."""
    # Arrange
    text = (
        f"# `{MODULE}`\n\nNo behavior to document: the module only re-exports names.\n"
    )
    build_tree(root=tmp_path, behavior={FILE: text})

    # Act
    found = behavior_scanner.problems(root=tmp_path)

    # Assert
    assert found == []


@pytest.mark.infrastructure
def test_in_scope_modules_empty_init_is_skipped_and_other_folders_are_ignored(
    behavior_scanner: ModuleType, tmp_path: Path
) -> None:
    """An empty ``__init__.py`` is out of scope, and so are ``src/aoc`` and tests."""
    # Arrange
    build_tree(root=tmp_path, modules=(MODULE, TOOL, "src/aoc/y2025/day_01.py"))
    write(root=tmp_path, relative="src/aoc_framework/users/__init__.py", text="")
    write(root=tmp_path, relative="tests/test_x.py", text="VALUE = 1\n")

    # Act
    found = behavior_scanner.in_scope_modules(root=tmp_path)

    # Assert
    assert found == [MODULE, TOOL]


@pytest.mark.infrastructure
def test_problems_non_empty_init_needs_a_file(
    behavior_scanner: ModuleType, tmp_path: Path
) -> None:
    """A package ``__init__.py`` with content is in scope and needs its file."""
    # Arrange
    build_tree(root=tmp_path, modules=(PACKAGE_INIT,))

    # Act
    found = behavior_scanner.problems(root=tmp_path)

    # Assert
    assert found == [f"missing behavior file for {PACKAGE_INIT}"]


@pytest.mark.infrastructure
def test_problems_listed_module_without_a_file_passes(
    behavior_scanner: ModuleType, tmp_path: Path
) -> None:
    """A module on the legacy list is allowed to have no file yet."""
    # Arrange
    build_tree(root=tmp_path, legacy=legacy_text(maximum=1, modules=(MODULE,)))

    # Act
    found = behavior_scanner.problems(root=tmp_path)

    # Assert
    assert found == []


@pytest.mark.infrastructure
def test_problems_listed_module_that_is_covered_already_fails(
    behavior_scanner: ModuleType, tmp_path: Path
) -> None:
    """A listed module that has its file already must be removed from the list."""
    # Arrange
    build_tree(
        root=tmp_path,
        behavior={FILE: behavior_text()},
        legacy=legacy_text(maximum=1, modules=(MODULE,)),
    )

    # Act
    found = behavior_scanner.problems(root=tmp_path)

    # Assert
    assert found == [f"{MODULE}: covered already, remove its legacy entry"]


@pytest.mark.infrastructure
def test_problems_listed_module_that_no_longer_exists_fails(
    behavior_scanner: ModuleType, tmp_path: Path
) -> None:
    """A listed module that is not an in-scope module any more is reported."""
    # Arrange
    build_tree(
        root=tmp_path,
        behavior={FILE: behavior_text()},
        legacy=legacy_text(maximum=1, modules=("tools/gone.py",)),
    )

    # Act
    found = behavior_scanner.problems(root=tmp_path)

    # Assert
    assert found == ["tools/gone.py: listed in the legacy list but is not in scope"]


@pytest.mark.infrastructure
def test_problems_module_listed_twice_fails(
    behavior_scanner: ModuleType, tmp_path: Path
) -> None:
    """A module that appears twice in the legacy list is reported once."""
    # Arrange
    build_tree(root=tmp_path, legacy=legacy_text(maximum=2, modules=(MODULE, MODULE)))

    # Act
    found = behavior_scanner.problems(root=tmp_path)

    # Assert
    assert found == [f"{MODULE}: listed twice in the legacy list"]


@pytest.mark.infrastructure
def test_problems_maximum_different_from_the_entry_count_fails(
    behavior_scanner: ModuleType, tmp_path: Path
) -> None:
    """A recorded maximum that differs from the number of entries is reported."""
    # Arrange
    build_tree(root=tmp_path, legacy=legacy_text(maximum=5, modules=(MODULE,)))

    # Act
    found = behavior_scanner.problems(root=tmp_path)

    # Assert
    assert found == ["legacy list: the recorded maximum is 5 but it has 1 entries"]


@pytest.mark.infrastructure
def test_in_scope_modules_real_repository_has_41(behavior_scanner: ModuleType) -> None:
    """The real repository has the 41 in-scope modules the standard names."""
    # Act
    found = behavior_scanner.in_scope_modules(root=REPOSITORY)

    # Assert
    assert len(found) == 41


@pytest.mark.infrastructure
def test_problems_real_repository_matches_its_legacy_list(
    behavior_scanner: ModuleType,
) -> None:
    """Every in-scope module has a file, except the modules the list names."""
    # Act
    found = behavior_scanner.problems(root=REPOSITORY)

    # Assert
    assert found == []


@pytest.mark.infrastructure
def test_the_skill_describes_a_tests_column_that_a_rerun_keeps() -> None:
    """The skill that writes behavior files names the Tests column and keeps it."""
    # Arrange
    text = SKILL.read_text(encoding="utf-8")

    # Act
    missing = [
        phrase
        for phrase in ("`tests`", "Carry over", "never delete a test name")
        if phrase not in text
    ]

    # Assert
    assert missing == []
