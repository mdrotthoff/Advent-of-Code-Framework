"""Unit tests: the project settings that include ``tools/`` (FR-015, FR-004).

``tools/`` holds repository scripts, not a package: it has no ``__init__.py``, is
linted, type-checked, tested and measured like ``src/``, is never built into the
distribution, and does not make the lint ignore list grow.
"""

# Standard libraries
import tomllib
from pathlib import Path

# Third-party packages
import pytest

# Local application
# None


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
def test_private_access_and_bare_expressions_are_ignored_for_tests_only(
    repository_root: Path,
) -> None:
    """Show that SLF001 and B018 are ignored for the tests and nowhere else."""
    # Arrange
    ruff = project(root=repository_root)["tool"]["ruff"]["lint"]
    rules = {"SLF001", "B018"}

    # Act
    for_tests = set(ruff["per-file-ignores"]["tests/**"])
    elsewhere = [
        pattern
        for pattern, listed in ruff["per-file-ignores"].items()
        if not pattern.startswith("tests") and rules & set(listed)
    ]
    everywhere = rules & set(ruff["ignore"])

    # Assert
    assert rules <= for_tests
    assert elsewhere == []
    assert everywhere == set()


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
def test_ruff_lints_every_test_tree(repository_root: Path) -> None:
    """Show that ruff lints the whole ``tests`` tree and only skips the skills.

    The test trees were excluded while they used the newer syntax (features 014-004 to
    014-006); they parse at ``py313`` now, so no ``tests`` entry and no
    ``force-exclude`` is left.
    """
    # Act
    ruff = project(root=repository_root)["tool"]["ruff"]

    # Assert
    excluded = ruff["extend-exclude"]
    assert not [entry for entry in excluded if entry.startswith("tests")]
    assert "force-exclude" not in ruff


@pytest.mark.infrastructure
def test_the_project_supports_python_313_and_newer(repository_root: Path) -> None:
    """Show that the project and the lock file both say ``>=3.13``."""
    # Act
    declared = project(root=repository_root)["project"]["requires-python"]
    lock = tomllib.loads((repository_root / "uv.lock").read_text(encoding="utf-8"))

    # Assert
    assert declared == ">=3.13"
    assert lock["requires-python"] == declared


@pytest.mark.infrastructure
def test_pyrefly_defaults_to_the_development_version(repository_root: Path) -> None:
    """Show that pyrefly checks the development version unless a job overrides it.

    The CI jobs and the documented per-version command pass ``--python-version``;
    the pre-commit hook and a plain ``pyrefly check`` use this setting.
    """
    # Act
    pyrefly = project(root=repository_root)["tool"]["pyrefly"]
    development = (repository_root / ".python-version").read_text(encoding="utf-8")

    # Assert
    assert pyrefly["python-version"] == development.strip() == "3.15"


@pytest.mark.infrastructure
def test_ruff_sorts_the_tests_package_as_local_application(
    repository_root: Path,
) -> None:
    """Show that ruff's import sorting counts ``tests`` as part of this repository.

    Without it ``from tests.support import ...`` is sorted among the third-party
    packages, which contradicts the import sections of guard G-1: the local
    application section holds ``aoc_framework``, ``tools`` and ``tests``.
    """
    # Act
    isort = project(root=repository_root)["tool"]["ruff"]["lint"]["isort"]

    # Assert
    assert set(isort["known-first-party"]) == {"aoc_framework", "tools", "tests"}
