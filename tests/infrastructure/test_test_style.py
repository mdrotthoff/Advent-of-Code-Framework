"""Unit tests: the style guard for tests and BDD steps (feature 013, FR-012).

The scanner (``style_scanner.py``) is tested on made-up source text and temporary
trees; the last test runs the whole guard on the real repository, with its legacy
list ``legacy_style.toml``.
"""

import textwrap
from pathlib import Path
from typing import TYPE_CHECKING

import pytest

if TYPE_CHECKING:
    from types import ModuleType

REPOSITORY = Path(__file__).resolve().parents[2]
TEST_PATH = "tests/tools/x/unit/test_x.py"
BDD_PATH = "tests/aoc_framework/cache/puzzle/bdd/test_puzzle.py"
NEW_BDD_PATH = "tests/bdd/001-multi-user/test_multi_user.py"
COMPLIANT = ("Arrange", "Act", "Assert")


def build_test(
    *,
    labels: tuple[str, ...] = COMPLIANT,
    docstring: bool = True,
    name: str = "test_x",
    prefix: str = "",
) -> str:
    """Return the source of one test function that carries ``labels`` as comments."""
    lines = [f"{prefix}def {name}() -> None:"]
    if docstring:
        lines.append('    """Show something."""')
    for label in labels:
        lines.extend([f"    # {label}", "    value = 1", ""])
    if not labels:
        lines.append("    value = 1")
    return "\n".join(lines) + "\n"


def build_step(*, decorator: str = "@given('a thing')", docstring: bool = True) -> str:
    """Return the source of one BDD step function."""
    body = '    """Create a thing."""\n' if docstring else "    value = 1\n"
    return f"{decorator}\ndef a_thing() -> None:\n{body}"


def write(*, root: Path, relative: str, text: str) -> None:
    """Write ``text`` to ``relative`` under ``root``, creating its folders."""
    target = root / relative
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(text, encoding="utf-8")


def legacy_text(*, maximum: int, paths: tuple[str, ...]) -> str:
    """Return the text of a legacy list with ``paths`` and the recorded ``maximum``."""
    entries = "".join(
        f'\n[[entry]]\npath = "{path}"\nreason = "made up"\nbranch = "B999"\n'
        for path in paths
    )
    return f"maximum = {maximum}\n{entries}"


@pytest.mark.infrastructure
@pytest.mark.parametrize(
    "labels",
    [
        pytest.param(("Arrange", "Act", "Assert"), id="arrange-act-assert"),
        pytest.param(("Arrange", "Act / Assert"), id="arrange-act-and-assert"),
        pytest.param(("Act", "Assert"), id="no-arrange-act-first"),
        pytest.param(("Act / Assert",), id="only-act-and-assert"),
        pytest.param(
            ("Arrange", "Act", "Assert", "Act", "Assert"), id="repeated-cycle"
        ),
        pytest.param(
            ("Arrange", "Act", "Assert", "Arrange", "Act / Assert"), id="two-cycles"
        ),
    ],
)
def test_file_violations_compliant_test_has_none(
    style_scanner: ModuleType, labels: tuple[str, ...]
) -> None:
    """A test with a docstring and valid labels has no violation."""
    # Arrange
    source = build_test(labels=labels)

    # Act
    found = style_scanner.file_violations(source=source, path=TEST_PATH)

    # Assert
    assert found == []


@pytest.mark.infrastructure
def test_file_violations_missing_docstring_is_named_with_file_and_function(
    style_scanner: ModuleType,
) -> None:
    """A test without a docstring is reported with its file and function."""
    # Arrange
    source = build_test(docstring=False)

    # Act
    found = style_scanner.file_violations(source=source, path=TEST_PATH)

    # Assert
    assert found == [f"{TEST_PATH}::test_x: no docstring"]


@pytest.mark.infrastructure
@pytest.mark.parametrize(
    ("labels", "found_text"),
    [
        pytest.param(("Act", "Assert"), None, id="no-arrange-after-other-comment"),
        pytest.param(("Arrange", "Assert"), "Arrange, Assert", id="no-act"),
        pytest.param(("Arrange", "Act"), "Arrange, Act", id="no-assert"),
        pytest.param(("Assert", "Act", "Arrange"), "Assert, Act, Arrange", id="order"),
        pytest.param((), "none", id="no-labels"),
        pytest.param(("Arrange", "Arrange", "Act", "Assert"), "x", id="two-arrange"),
    ],
)
def test_file_violations_wrong_labels_are_reported_with_what_was_found(
    style_scanner: ModuleType, labels: tuple[str, ...], found_text: str | None
) -> None:
    """Missing or misordered labels are reported with the labels that were found."""
    # Arrange
    source = build_test(labels=labels)
    if found_text is None:
        # An earlier comment means the first comment of the body is not ``# Act``.
        source = source.replace("    # Act", "    # why: a note\n    # Act", 1)
    expected = ", ".join(labels) or "none"

    # Act
    found = style_scanner.file_violations(source=source, path=TEST_PATH)

    # Assert
    assert found == [
        f"{TEST_PATH}::test_x: labels missing or out of order (found: {expected})"
    ]


@pytest.mark.infrastructure
def test_file_violations_arrange_may_be_left_out_when_act_is_the_first_comment(
    style_scanner: ModuleType,
) -> None:
    """Without ``# Arrange`` the first comment of the body must be the Act label."""
    # Arrange
    source = build_test(labels=("Act", "Assert"))

    # Act
    found = style_scanner.file_violations(source=source, path=TEST_PATH)

    # Assert
    assert found == []


@pytest.mark.infrastructure
def test_file_violations_other_comments_between_labels_are_allowed(
    style_scanner: ModuleType,
) -> None:
    """Comments that explain why do not disturb the labels."""
    # Arrange
    source = build_test().replace(
        "    value = 1", "    # why: a reason\n    value = 1", 1
    )

    # Act
    found = style_scanner.file_violations(source=source, path=TEST_PATH)

    # Assert
    assert found == []


@pytest.mark.infrastructure
def test_file_violations_nested_function_is_not_counted(
    style_scanner: ModuleType,
) -> None:
    """A function defined inside a test is neither a test nor part of its labels."""
    # Arrange
    nested = "    def test_inner() -> None:\n        pass\n\n"
    source = build_test().replace("    # Arrange", nested + "    # Arrange", 1)

    # Act
    found = style_scanner.file_violations(source=source, path=TEST_PATH)

    # Assert
    assert found == []


@pytest.mark.infrastructure
def test_file_violations_labels_inside_a_nested_function_do_not_count(
    style_scanner: ModuleType,
) -> None:
    """Labels of a nested function do not stand in for the labels of its test."""
    # Arrange
    source = (
        "def test_x() -> None:\n"
        '    """Show something."""\n'
        "    def helper() -> None:\n"
        "        # Arrange\n"
        "        # Act\n"
        "        # Assert\n"
        "        pass\n"
    )

    # Act
    found = style_scanner.file_violations(source=source, path=TEST_PATH)

    # Assert
    assert found == [
        f"{TEST_PATH}::test_x: labels missing or out of order (found: none)"
    ]


@pytest.mark.infrastructure
def test_file_violations_async_test_is_counted(style_scanner: ModuleType) -> None:
    """An ``async def`` test needs the same docstring and labels."""
    # Arrange
    source = build_test(docstring=False, prefix="async ")

    # Act
    found = style_scanner.file_violations(source=source, path=TEST_PATH)

    # Assert
    assert found == [f"{TEST_PATH}::test_x: no docstring"]


@pytest.mark.infrastructure
def test_file_violations_test_method_of_a_class_is_counted(
    style_scanner: ModuleType,
) -> None:
    """A test defined directly in a class needs the docstring and labels too."""
    # Arrange
    method = textwrap.indent(build_test(docstring=False), "    ")
    source = f"class TestX:\n{method}"

    # Act
    found = style_scanner.file_violations(source=source, path=TEST_PATH)

    # Assert
    assert found == [f"{TEST_PATH}::test_x: no docstring"]


@pytest.mark.infrastructure
def test_file_violations_function_that_is_not_a_test_is_ignored(
    style_scanner: ModuleType,
) -> None:
    """Helpers and fixtures are checked by Ruff, not by this guard."""
    # Arrange
    source = build_test(docstring=False, labels=(), name="helper")

    # Act
    found = style_scanner.file_violations(source=source, path=TEST_PATH)

    # Assert
    assert found == []


@pytest.mark.infrastructure
@pytest.mark.parametrize("path", [BDD_PATH, NEW_BDD_PATH])
@pytest.mark.parametrize(
    "decorator",
    [
        pytest.param("@given('a thing')", id="given"),
        pytest.param("@when(parsers.parse('I do {x}'))", id="when-called"),
        pytest.param("@then('it is done')", id="then"),
        pytest.param("@steps.given('a thing')", id="attribute"),
    ],
)
def test_file_violations_step_with_a_docstring_needs_no_labels(
    style_scanner: ModuleType, path: str, decorator: str
) -> None:
    """A BDD step needs a docstring only, in the old and the new BDD folders."""
    # Arrange
    source = build_step(decorator=decorator)

    # Act
    found = style_scanner.file_violations(source=source, path=path)

    # Assert
    assert found == []


@pytest.mark.infrastructure
@pytest.mark.parametrize("path", [BDD_PATH, NEW_BDD_PATH])
def test_file_violations_step_without_a_docstring_is_reported(
    style_scanner: ModuleType, path: str
) -> None:
    """A BDD step without a docstring is reported with its file and function."""
    # Arrange
    source = build_step(docstring=False)

    # Act
    found = style_scanner.file_violations(source=source, path=path)

    # Assert
    assert found == [f"{path}::a_thing: no docstring"]


@pytest.mark.infrastructure
def test_file_violations_step_outside_a_bdd_folder_is_not_checked(
    style_scanner: ModuleType,
) -> None:
    """The step rule applies to BDD test files only."""
    # Arrange
    source = build_step(docstring=False)

    # Act
    found = style_scanner.file_violations(source=source, path=TEST_PATH)

    # Assert
    assert found == []


@pytest.mark.infrastructure
def test_problems_unlisted_violation_fails_naming_the_file_and_the_function(
    style_scanner: ModuleType, tmp_path: Path
) -> None:
    """A file with a violation that the legacy list does not name is a failure."""
    # Arrange
    write(root=tmp_path, relative=TEST_PATH, text=build_test(docstring=False))
    write(
        root=tmp_path,
        relative=style_scanner.LEGACY_FILE,
        text=legacy_text(maximum=0, paths=()),
    )

    # Act
    found = style_scanner.problems(root=tmp_path)

    # Assert
    assert found == [f"{TEST_PATH}::test_x: no docstring"]


@pytest.mark.infrastructure
def test_problems_new_violating_file_fails_without_a_list_entry(
    style_scanner: ModuleType, tmp_path: Path
) -> None:
    """A test file created later must comply from the start."""
    # Arrange
    write(root=tmp_path, relative=TEST_PATH, text=build_test())
    write(
        root=tmp_path,
        relative="tests/infrastructure/test_new.py",
        text=build_test(labels=("Assert",)),
    )
    write(
        root=tmp_path,
        relative=style_scanner.LEGACY_FILE,
        text=legacy_text(maximum=0, paths=()),
    )

    # Act
    found = style_scanner.problems(root=tmp_path)

    # Assert
    expected = (
        "tests/infrastructure/test_new.py::test_x: labels missing or out of order "
        "(found: Assert)"
    )
    assert found == [expected]


@pytest.mark.infrastructure
def test_problems_listed_violating_file_passes(
    style_scanner: ModuleType, tmp_path: Path
) -> None:
    """A violation that the legacy list names (with the right count) is accepted."""
    # Arrange
    write(root=tmp_path, relative=TEST_PATH, text=build_test(docstring=False))
    write(
        root=tmp_path,
        relative=style_scanner.LEGACY_FILE,
        text=legacy_text(maximum=1, paths=(TEST_PATH,)),
    )

    # Act
    found = style_scanner.problems(root=tmp_path)

    # Assert
    assert found == []


@pytest.mark.infrastructure
def test_problems_listed_file_that_complies_must_be_removed_from_the_list(
    style_scanner: ModuleType, tmp_path: Path
) -> None:
    """A listed file that already complies is a failure that names the entry."""
    # Arrange
    write(root=tmp_path, relative=TEST_PATH, text=build_test())
    write(
        root=tmp_path,
        relative=style_scanner.LEGACY_FILE,
        text=legacy_text(maximum=1, paths=(TEST_PATH,)),
    )

    # Act
    found = style_scanner.problems(root=tmp_path)

    # Assert
    assert found == [f"{TEST_PATH}: complies already, remove its legacy entry"]


@pytest.mark.infrastructure
def test_problems_listed_path_that_does_not_exist_fails(
    style_scanner: ModuleType, tmp_path: Path
) -> None:
    """An entry whose file is gone is a failure."""
    # Arrange
    write(
        root=tmp_path,
        relative=style_scanner.LEGACY_FILE,
        text=legacy_text(maximum=1, paths=(TEST_PATH,)),
    )

    # Act
    found = style_scanner.problems(root=tmp_path)

    # Assert
    assert found == [f"{TEST_PATH}: listed in the legacy list but does not exist"]


@pytest.mark.infrastructure
def test_problems_listed_path_outside_the_scanned_folders_fails(
    style_scanner: ModuleType, tmp_path: Path
) -> None:
    """An entry that no scan root covers can never be removed, so it is a failure."""
    # Arrange
    outside = "tests/elsewhere/test_y.py"
    write(root=tmp_path, relative=outside, text=build_test(docstring=False))
    write(
        root=tmp_path,
        relative=style_scanner.LEGACY_FILE,
        text=legacy_text(maximum=1, paths=(outside,)),
    )

    # Act
    found = style_scanner.problems(root=tmp_path)

    # Assert
    assert found == [f"{outside}: listed in the legacy list but outside the scan roots"]


@pytest.mark.infrastructure
def test_problems_path_listed_twice_fails(
    style_scanner: ModuleType, tmp_path: Path
) -> None:
    """One entry per file: a repeated path is a failure."""
    # Arrange
    write(root=tmp_path, relative=TEST_PATH, text=build_test(docstring=False))
    write(
        root=tmp_path,
        relative=style_scanner.LEGACY_FILE,
        text=legacy_text(maximum=2, paths=(TEST_PATH, TEST_PATH)),
    )

    # Act
    found = style_scanner.problems(root=tmp_path)

    # Assert
    assert found == [f"{TEST_PATH}: listed twice in the legacy list"]


@pytest.mark.infrastructure
@pytest.mark.parametrize("maximum", [0, 2])
def test_problems_maximum_that_differs_from_the_entry_count_fails(
    style_scanner: ModuleType, tmp_path: Path, maximum: int
) -> None:
    """The recorded maximum must equal the number of entries."""
    # Arrange
    write(root=tmp_path, relative=TEST_PATH, text=build_test(docstring=False))
    write(
        root=tmp_path,
        relative=style_scanner.LEGACY_FILE,
        text=legacy_text(maximum=maximum, paths=(TEST_PATH,)),
    )

    # Act
    found = style_scanner.problems(root=tmp_path)

    # Assert
    assert found == [
        f"legacy list: the recorded maximum is {maximum} but it has 1 entries"
    ]


@pytest.mark.infrastructure
def test_problems_helper_modules_and_other_trees_are_not_scanned(
    style_scanner: ModuleType, tmp_path: Path
) -> None:
    """Only ``test_*.py`` files under the scan roots are checked."""
    # Arrange
    write(
        root=tmp_path,
        relative="tests/tools/x/unit/helper.py",
        text=build_test(docstring=False),
    )
    write(
        root=tmp_path,
        relative="tests/elsewhere/test_y.py",
        text=build_test(docstring=False),
    )
    write(
        root=tmp_path,
        relative=style_scanner.LEGACY_FILE,
        text=legacy_text(maximum=0, paths=()),
    )

    # Act
    found = style_scanner.problems(root=tmp_path)

    # Assert
    assert found == []


@pytest.mark.infrastructure
def test_problems_real_repository_matches_its_legacy_list(
    style_scanner: ModuleType,
) -> None:
    """Every test of the repository complies, except the files the list names."""
    # Act
    found = style_scanner.problems(root=REPOSITORY)

    # Assert
    assert found == []
