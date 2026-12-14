"""Unit tests: the guards live in one flat ``tests/infrastructure`` (feature 013, B005).

``tests/repository`` and ``tests/infra`` are gone; ``tests/infrastructure`` holds the
test files and their helper modules, with no test sub-folder and no legacy list (the
guards are strict since the close-out of feature 013).
"""

# Standard libraries
from pathlib import Path

# Third-party packages
import pytest

# Local application
# None

TESTS_ROOT = Path(__file__).resolve().parents[1]
FLAT = "infrastructure"
GONE = ("repository", "infra")
LEGACY_PATTERN = "legacy_*.toml"


def layout_violations(*, tests_root: Path) -> list[str]:
    """List the ways the folders under ``tests_root`` differ from the flat layout."""
    violations = [
        f"tests/{name} must not exist" for name in GONE if (tests_root / name).exists()
    ]
    flat = tests_root / FLAT
    if not flat.is_dir():
        return [*violations, f"tests/{FLAT} is missing"]
    violations.extend(
        f"tests/{FLAT}/{folder.name} must not be a sub-folder"
        for folder in sorted(flat.iterdir())
        if folder.is_dir() and folder.name != "__pycache__"
    )
    violations.extend(
        f"tests/{FLAT}/{path.name} must not exist (the guards are strict)"
        for path in sorted(flat.glob(LEGACY_PATTERN))
    )
    return violations


@pytest.mark.infrastructure
def test_layout_violations_real_tree_is_flat_and_complete() -> None:
    """The real tests folder has the one flat guard folder and nothing it replaced."""
    # Act
    violations = layout_violations(tests_root=TESTS_ROOT)

    # Assert
    assert violations == []


@pytest.mark.infrastructure
def test_layout_violations_made_up_tree_with_old_folders_lists_them(
    tmp_path: Path,
) -> None:
    """Each old folder that exists is listed, and a missing flat folder too."""
    # Arrange
    for name in GONE:
        (tmp_path / name).mkdir()

    # Act
    violations = layout_violations(tests_root=tmp_path)

    # Assert
    assert violations == [
        "tests/repository must not exist",
        "tests/infra must not exist",
        "tests/infrastructure is missing",
    ]


@pytest.mark.infrastructure
def test_layout_violations_made_up_tree_with_a_sub_folder_lists_it(
    tmp_path: Path,
) -> None:
    """A sub-folder of the flat folder is listed, and a legacy list too."""
    # Arrange
    (tmp_path / FLAT / "unit").mkdir(parents=True)
    (tmp_path / FLAT / "__pycache__").mkdir()
    (tmp_path / FLAT / "legacy_style.toml").write_text(
        "maximum = 0\n", encoding="utf-8"
    )

    # Act
    violations = layout_violations(tests_root=tmp_path)

    # Assert
    assert violations == [
        "tests/infrastructure/unit must not be a sub-folder",
        "tests/infrastructure/legacy_style.toml must not exist (the guards are strict)",
    ]


@pytest.mark.infrastructure
def test_layout_violations_made_up_flat_tree_has_none(tmp_path: Path) -> None:
    """A flat folder with no legacy list is clean."""
    # Arrange
    (tmp_path / FLAT).mkdir()

    # Act
    violations = layout_violations(tests_root=tmp_path)

    # Assert
    assert violations == []
