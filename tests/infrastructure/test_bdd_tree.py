"""Unit tests: the BDD files live in ``tests/bdd/<NNN-slug>/`` (feature 013, B007).

A feature file and its ``test_<topic>_bdd.py`` sit side by side in the folder of the
specification that added them; no ``bdd`` folder remains below ``tests/aoc_framework``;
the conftests of ``tests/bdd`` register shared code and define nothing.
"""

# Standard libraries
import ast
import re
from pathlib import Path

# Third-party packages
import pytest

# Local application
# None

TESTS_ROOT = Path(__file__).resolve().parents[1]
BDD = "bdd"
OLD_PLACE = "aoc_framework"
SPEC_FOLDER = re.compile(r"\d{3}-[a-z0-9-]+")
DEFINING = (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)


def bdd_violations(*, tests_root: Path) -> list[str]:
    """List the ways the BDD files under ``tests_root`` differ from the layout."""
    violations = [
        f"tests/{folder.relative_to(tests_root).as_posix()}: no bdd folder below "
        f"{OLD_PLACE}"
        for folder in sorted((tests_root / OLD_PLACE).rglob(BDD))
        if folder.is_dir()
    ]
    for feature in sorted(tests_root.rglob("*.feature")):
        relative = feature.relative_to(tests_root)
        where = f"tests/{relative.as_posix()}"
        if relative.parts[0] != BDD or len(relative.parts) != 3:
            violations.append(
                f"{where}: a feature file belongs in tests/bdd/<NNN-slug>/"
            )
            continue
        if not SPEC_FOLDER.fullmatch(relative.parts[1]):
            violations.append(f"{where}: the folder is not named <NNN-slug>")
        if not (feature.parent / f"test_{feature.stem}_bdd.py").is_file():
            violations.append(
                f"{where}: test_{feature.stem}_bdd.py is missing beside it"
            )
    for conftest in sorted((tests_root / BDD).rglob("conftest.py")):
        tree = ast.parse(conftest.read_text(encoding="utf-8"))
        violations.extend(
            f"tests/{conftest.relative_to(tests_root).as_posix()}:{node.lineno}: "
            "a BDD conftest only registers shared code"
            for node in tree.body
            if isinstance(node, DEFINING)
        )
    return violations


@pytest.mark.infrastructure
def test_bdd_violations_real_tree_has_every_bdd_file_in_its_specification() -> None:
    """The real tests folder keeps the BDD files in ``tests/bdd`` and nowhere else."""
    # Act
    violations = bdd_violations(tests_root=TESTS_ROOT)

    # Assert
    assert violations == []


@pytest.mark.infrastructure
def test_bdd_violations_real_tree_holds_the_35_feature_files() -> None:
    """The move lost no feature file: 35 of them sit in tests/bdd."""
    # Act
    features = list((TESTS_ROOT / BDD).rglob("*.feature"))

    # Assert
    assert len(features) == 35


@pytest.mark.infrastructure
def test_bdd_violations_made_up_tree_with_an_old_folder_lists_it(
    tmp_path: Path,
) -> None:
    """A ``bdd`` folder below ``tests/aoc_framework`` is listed, at any depth."""
    # Arrange
    (tmp_path / OLD_PLACE / "cache" / "puzzle" / BDD).mkdir(parents=True)

    # Act
    violations = bdd_violations(tests_root=tmp_path)

    # Assert
    assert violations == [
        "tests/aoc_framework/cache/puzzle/bdd: no bdd folder below aoc_framework"
    ]


@pytest.mark.infrastructure
def test_bdd_violations_made_up_tree_with_misplaced_features_lists_them(
    tmp_path: Path,
) -> None:
    """A feature file outside a spec folder, or in a badly named one, is listed."""
    # Arrange
    for name in ("users/x.feature", "bdd/misc/y.feature", "bdd/001-a/z.feature"):
        path = tmp_path / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("Feature: f\n", encoding="utf-8")

    # Act
    violations = bdd_violations(tests_root=tmp_path)

    # Assert
    assert violations == [
        "tests/bdd/001-a/z.feature: test_z_bdd.py is missing beside it",
        "tests/bdd/misc/y.feature: the folder is not named <NNN-slug>",
        "tests/bdd/misc/y.feature: test_y_bdd.py is missing beside it",
        "tests/users/x.feature: a feature file belongs in tests/bdd/<NNN-slug>/",
    ]


@pytest.mark.infrastructure
def test_bdd_violations_made_up_conftest_that_defines_something_is_listed(
    tmp_path: Path,
) -> None:
    """A fixture or a step defined in a BDD conftest is listed; imports are not."""
    # Arrange
    folder = tmp_path / BDD / "001-a"
    folder.mkdir(parents=True)
    (folder / "conftest.py").write_text(
        "from x import *\n\n\ndef step() -> None:\n    pass\n", encoding="utf-8"
    )

    # Act
    violations = bdd_violations(tests_root=tmp_path)

    # Assert
    assert violations == [
        "tests/bdd/001-a/conftest.py:4: a BDD conftest only registers shared code"
    ]


@pytest.mark.infrastructure
def test_bdd_violations_made_up_clean_tree_has_none(tmp_path: Path) -> None:
    """A feature beside its test file in a spec folder, with a clean conftest, is ok."""
    # Arrange
    folder = tmp_path / BDD / "001-a"
    folder.mkdir(parents=True)
    (folder / "z.feature").write_text("Feature: f\n", encoding="utf-8")
    (folder / "test_z_bdd.py").write_text("", encoding="utf-8")
    (folder / "conftest.py").write_text('"""Doc."""\n', encoding="utf-8")

    # Act
    violations = bdd_violations(tests_root=tmp_path)

    # Assert
    assert violations == []
