"""Unit tests: the project file agrees with the package.

Covers FR-014, FR-025, FR-026 and SC-006.

Guard V1 keeps the version of the package, of the project file and of the lock file
equal. Rule B6 keeps the declared dependencies and the third-party imports of the
framework equal. Both read files under ``repository_root`` and never import the code,
so a mutation run can aim them at a copy.
"""

# Standard libraries
import ast
import re
import sys
import tomllib
from pathlib import Path
from types import ModuleType

# Third-party packages
import pytest

# Local application
# None

EXPECTED_DEPENDENCIES = [
    "advent-of-code-data>=2.2.1,<3",
    "aocd-example-parser>=2026.12.12",
    "urllib3>=2",
]
DISTRIBUTION_NAME = re.compile(r"[A-Za-z0-9._-]+")


def load_toml(*, path: Path) -> dict:
    """Parse a TOML file, failing the test with a clear message when it is unusable."""
    try:
        return tomllib.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, tomllib.TOMLDecodeError) as error:
        pytest.fail(f"{path.name} cannot be read: {type(error).__name__}: {error}")


def about_constants(*, root: Path) -> tuple[str, str]:
    """Read ``NAME`` and ``VERSION`` from ``_about.py`` without importing it."""
    source = (root / "src" / "aoc_framework" / "_about.py").read_text(encoding="utf-8")
    values: dict[str, str] = {}
    for node in ast.parse(source).body:
        if not isinstance(node, ast.Assign):
            continue
        target = node.targets[0]
        if isinstance(target, ast.Name) and target.id in {"NAME", "VERSION"}:
            values[target.id] = ast.literal_eval(node.value)
    return values["NAME"], values["VERSION"]


def lock_entry(*, root: Path, name: str) -> str:
    """Return ``name version`` of the project's entry in ``uv.lock`` (or a note)."""
    lock = load_toml(path=root / "uv.lock")
    for package in lock.get("package", []):
        if package.get("name") == name:
            return f"{package['name']} {package.get('version', '?')}"
    return f"no entry named {name}"


def version_report(*, root: Path) -> tuple[str, str, str]:
    """Return ``name version`` as seen by ``_about.py``, the project file, the lock."""
    about_name, about_version = about_constants(root=root)
    project = load_toml(path=root / "pyproject.toml")["project"]
    return (
        f"{about_name} {about_version}",
        f"{project['name']} {project['version']}",
        lock_entry(root=root, name=about_name),
    )


def v1_message(*, report: tuple[str, str, str]) -> str:
    """Build the V1 failure text naming the three compared values and the fix."""
    return (
        f"V1: _about.py={report[0]}, pyproject.toml={report[1]}, uv.lock={report[2]}; "
        "edit _about.py and pyproject.toml together, then run uv lock"
    )


def undeclared_imports(
    *, root: Path, scanning: ModuleType, allowlists: ModuleType
) -> list[str]:
    """Apply rule B6: every third-party import must be backed by a dependency."""
    project = load_toml(path=root / "pyproject.toml")["project"]
    declared = {
        match.group(0).lower()
        for item in project["dependencies"]
        if (match := DISTRIBUTION_NAME.match(item))
    }
    importable = {
        allowlists.DISTRIBUTIONS[name]
        for name in declared
        if allowlists.DISTRIBUTIONS.get(name)
    }
    problems = [
        f"{record.file}:{record.line}: {record.module} is imported but not declared "
        "in [project].dependencies (rule B6; declare it in pyproject.toml and add it "
        "to tests/aoc_framework/package/allowlists.py)"
        for record in scanning.imports(root=root)
        if record.module not in importable
        and record.module != "aoc_framework"
        and record.module not in sys.stdlib_module_names
    ]
    problems += [
        f"dependency {name} is declared but missing from DISTRIBUTIONS in "
        "tests/aoc_framework/package/allowlists.py (rule B6)"
        for name in sorted(declared - set(allowlists.DISTRIBUTIONS))
    ]
    return problems


@pytest.mark.infrastructure
def test_the_project_file_carries_the_package_name_and_version(
    repository_root: Path,
) -> None:
    """Show that the project file carries the package name and version."""
    # Arrange
    about_name, about_version = about_constants(root=repository_root)

    # Act
    project = load_toml(path=repository_root / "pyproject.toml")["project"]

    # Assert
    assert (project["name"], project["version"]) == (about_name, about_version)
    assert about_name == "advent-of-code-framework"


@pytest.mark.infrastructure
def test_the_project_file_declares_exactly_the_documented_dependencies(
    repository_root: Path,
) -> None:
    """Show that the project file declares exactly the documented dependencies."""
    # Act
    project = load_toml(path=repository_root / "pyproject.toml")["project"]

    # Assert
    assert sorted(project["dependencies"]) == sorted(EXPECTED_DEPENDENCIES)


@pytest.mark.infrastructure
def test_guard_v1_the_package_the_project_file_and_the_lock_file_agree(
    repository_root: Path,
) -> None:
    """Show that guard v1 the package the project file and the lock file agree."""
    # Act
    report = version_report(root=repository_root)

    # Assert
    assert len(set(report)) == 1, v1_message(report=report)


@pytest.mark.infrastructure
def test_guard_v1_reports_all_three_values_when_they_differ(tmp_path: Path) -> None:
    """Show that guard v1 reports all three values when they differ."""
    # Arrange
    (tmp_path / "src" / "aoc_framework").mkdir(parents=True)
    (tmp_path / "src" / "aoc_framework" / "_about.py").write_text(
        'NAME = "demo"\nVERSION = "1.0.0"\n', encoding="utf-8"
    )
    (tmp_path / "pyproject.toml").write_text(
        '[project]\nname = "demo"\nversion = "1.0.1"\n', encoding="utf-8"
    )
    (tmp_path / "uv.lock").write_text(
        '[[package]]\nname = "demo"\nversion = "0.9.0"\n', encoding="utf-8"
    )

    # Act
    report = version_report(root=tmp_path)

    # Assert
    assert len(set(report)) == 3
    assert v1_message(report=report) == (
        "V1: _about.py=demo 1.0.0, pyproject.toml=demo 1.0.1, uv.lock=demo 0.9.0; "
        "edit _about.py and pyproject.toml together, then run uv lock"
    )


@pytest.mark.infrastructure
def test_an_unparsable_project_file_fails_with_a_clear_message(tmp_path: Path) -> None:
    """Show that an unparsable project file fails with a clear message."""
    # Arrange
    (tmp_path / "pyproject.toml").write_text("not toml [[[", encoding="utf-8")

    # Act / Assert
    with pytest.raises(pytest.fail.Exception, match=r"pyproject\.toml cannot be read"):
        load_toml(path=tmp_path / "pyproject.toml")


@pytest.mark.infrastructure
def test_rule_b6_every_third_party_import_is_declared(
    repository_root: Path, scanning: ModuleType, allowlists: ModuleType
) -> None:
    """Show that rule b6 every third party import is declared."""
    # Act
    problems = undeclared_imports(
        root=repository_root, scanning=scanning, allowlists=allowlists
    )

    # Assert
    assert problems == []
    assert set(allowlists.THIRD_PARTY) == {
        name for name in allowlists.DISTRIBUTIONS.values() if name
    }


@pytest.mark.infrastructure
def test_rule_b6_names_the_file_and_line_of_an_undeclared_import(
    tmp_path: Path, scanning: ModuleType, allowlists: ModuleType
) -> None:
    """Show that rule b6 names the file and line of an undeclared import."""
    # Arrange
    package = tmp_path / "src" / "aoc_framework"
    package.mkdir(parents=True)
    (package / "mod.py").write_text("import json\nimport requests\n", encoding="utf-8")
    (tmp_path / "pyproject.toml").write_text(
        '[project]\nname = "demo"\nversion = "1"\ndependencies = ["urllib3>=2"]\n',
        encoding="utf-8",
    )

    problems = undeclared_imports(
        root=tmp_path, scanning=scanning, allowlists=allowlists
    )
    expected = (
        "mod.py:2: requests is imported but not declared in [project].dependencies "
        "(rule B6; declare it in pyproject.toml and add it to "
        "tests/aoc_framework/package/allowlists.py)"
    )

    # Act / Assert
    assert problems == [expected]
