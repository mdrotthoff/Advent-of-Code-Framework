"""Unit tests: the project settings that include ``tools/`` (FR-015, FR-004).

``tools/`` holds repository scripts, not a package: it has no ``__init__.py``, is
linted, type-checked, tested and measured like ``src/``, is never built into the
distribution, and does not make the lint ignore list grow.
"""

import tomllib
from pathlib import Path

import pytest


def project(*, root: Path) -> dict:
    """Parse the project file under ``root``."""
    return tomllib.loads((root / "pyproject.toml").read_text(encoding="utf-8"))


@pytest.mark.infrastructure
def test_ruff_knows_tools_as_a_source_folder_of_plain_scripts(
    repository_root: Path,
) -> None:
    """Show that ruff knows tools as a source folder of plain scripts."""
    # Act
    ruff = project(root=repository_root)["tool"]["ruff"]

    # Assert
    assert "tools" in ruff["src"]
    assert ruff["namespace-packages"] == ["tools"]


@pytest.mark.infrastructure
def test_pytest_imports_tools_and_measures_it(repository_root: Path) -> None:
    """Show that pytest imports tools and measures it."""
    # Act
    pytest_options = project(root=repository_root)["tool"]["pytest"]["ini_options"]

    # Assert
    assert "." in pytest_options["pythonpath"]
    assert "src" in pytest_options["pythonpath"]
    addopts = " ".join(pytest_options["addopts"].split())
    assert "--cov=src/aoc_framework --cov=tools" in addopts
    assert "--cov=src " not in addopts


@pytest.mark.infrastructure
def test_coverage_measures_tools(repository_root: Path) -> None:
    """Show that coverage measures tools."""
    # Act
    source = project(root=repository_root)["tool"]["coverage"]["run"]["source"]

    # Assert
    assert source == ["src/aoc_framework", "tools"]


@pytest.mark.infrastructure
def test_pyrefly_checks_tools(repository_root: Path) -> None:
    """Show that pyrefly checks tools."""
    # Act
    pyrefly = project(root=repository_root)["tool"]["pyrefly"]

    # Assert
    assert "tools" in pyrefly["project-includes"]
    assert any(path in pyrefly["search-path"] for path in (".", "tools"))


@pytest.mark.infrastructure
def test_the_build_leaves_tools_out(repository_root: Path) -> None:
    """Show that the build leaves tools out."""
    # Act
    excluded = project(root=repository_root)["tool"]["uv"]["build-backend"][
        "source-exclude"
    ]

    # Assert
    assert "tools/**" in excluded


@pytest.mark.infrastructure
def test_the_lint_ignore_list_does_not_grow_for_tools(repository_root: Path) -> None:
    """Show that the lint ignore list does not grow for tools."""
    # Act
    ruff = project(root=repository_root)["tool"]["ruff"]["lint"]

    # Assert
    assert not [key for key in ruff["per-file-ignores"] if key.startswith("tools")]
    assert len(ruff["ignore"]) == 5


@pytest.mark.infrastructure
def test_tools_is_a_folder_of_scripts_and_imports_from_the_repository(
    repository_root: Path,
) -> None:
    """Show that tools is a folder of scripts and imports from the repository."""
    # Act
    import tools  # noqa: PLC0415  # the namespace package under check

    # Assert
    assert not (repository_root / "tools" / "__init__.py").exists()
    assert (repository_root / "tools" / "session_snapshot.py").is_file()
    entries = {Path(entry).resolve() for entry in tools.__path__}
    assert entries == {(repository_root / "tools").resolve()}


@pytest.mark.infrastructure
def test_no_ignore_excuses_annotations_or_docstrings_of_tests(
    repository_root: Path,
) -> None:
    """Show that no Ruff ignore excuses the annotations or docstrings of any test."""
    # Arrange
    ruff = project(root=repository_root)["tool"]["ruff"]["lint"]
    rules = ("ANN", "D101", "D102", "D103")
    ignores = [
        *ruff.get("ignore", []),
        *(
            rule
            for pattern, listed in ruff["per-file-ignores"].items()
            if pattern.startswith("tests")
            for rule in listed
        ),
    ]

    # Act
    excused = [rule for rule in ignores if rule.startswith(rules)]

    # Assert
    assert excused == []


@pytest.mark.infrastructure
def test_the_ruff_target_is_the_oldest_supported_version(
    repository_root: Path,
) -> None:
    """Show that the ruff target is the oldest supported version (``py313``).

    At ``py314`` and ``py315`` the formatter would strip the parentheses of an
    ``except (A, B):`` clause, which 3.13 needs.
    """
    # Act
    ruff = project(root=repository_root)["tool"]["ruff"]

    # Assert
    assert ruff["target-version"] == "py313"


@pytest.mark.infrastructure
def test_the_test_trees_are_excluded_from_ruff_only_for_now(
    repository_root: Path,
) -> None:
    """Show that only the three unrewritten test trees are excluded from ruff.

    This is interim (feature 014-006): ``tests/bdd``, ``tests/support`` and
    ``tests/infrastructure`` still use the newer syntax and give errors at ``py313``;
    ``tests/aoc_framework`` and ``tests/tools`` are linted again. The explicit run of
    the gate lints the new guard files with ``--no-force-exclude``.
    """
    # Act
    ruff = project(root=repository_root)["tool"]["ruff"]

    # Assert
    excluded = set(ruff["extend-exclude"])
    assert {"tests/bdd", "tests/support", "tests/infrastructure"} <= excluded
    assert "tests" not in excluded
    assert not {"tests/aoc_framework", "tests/tools"} & excluded
    assert ruff["force-exclude"] is True
