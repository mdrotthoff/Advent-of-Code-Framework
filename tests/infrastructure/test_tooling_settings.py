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
    ruff = project(root=repository_root)["tool"]["ruff"]

    assert "tools" in ruff["src"]
    assert ruff["namespace-packages"] == ["tools"]


@pytest.mark.infrastructure
def test_pytest_imports_tools_and_measures_it(repository_root: Path) -> None:
    pytest_options = project(root=repository_root)["tool"]["pytest"]["ini_options"]

    assert "." in pytest_options["pythonpath"]
    assert "src" in pytest_options["pythonpath"]
    addopts = " ".join(pytest_options["addopts"].split())
    assert "--cov=src/aoc_framework --cov=tools" in addopts
    assert "--cov=src " not in addopts


@pytest.mark.infrastructure
def test_coverage_measures_tools(repository_root: Path) -> None:
    source = project(root=repository_root)["tool"]["coverage"]["run"]["source"]

    assert source == ["src/aoc_framework", "tools"]


@pytest.mark.infrastructure
def test_pyrefly_checks_tools(repository_root: Path) -> None:
    pyrefly = project(root=repository_root)["tool"]["pyrefly"]

    assert "tools" in pyrefly["project-includes"]
    assert any(path in pyrefly["search-path"] for path in (".", "tools"))


@pytest.mark.infrastructure
def test_the_build_leaves_tools_out(repository_root: Path) -> None:
    excluded = project(root=repository_root)["tool"]["uv"]["build-backend"][
        "source-exclude"
    ]

    assert "tools/**" in excluded


@pytest.mark.infrastructure
def test_the_lint_ignore_list_does_not_grow_for_tools(repository_root: Path) -> None:
    ruff = project(root=repository_root)["tool"]["ruff"]["lint"]

    assert not [key for key in ruff["per-file-ignores"] if key.startswith("tools")]
    assert len(ruff["ignore"]) == 5


@pytest.mark.infrastructure
def test_tools_is_a_folder_of_scripts_and_imports_from_the_repository(
    repository_root: Path,
) -> None:
    import tools  # noqa: PLC0415  # the namespace package under check

    assert not (repository_root / "tools" / "__init__.py").exists()
    assert (repository_root / "tools" / "session_snapshot.py").is_file()
    entries = {Path(entry).resolve() for entry in tools.__path__}
    assert entries == {(repository_root / "tools").resolve()}
