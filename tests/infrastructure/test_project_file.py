"""Unit tests: the build keys of the project file (FR-009, FR-016, FR-026).

The name, version and dependencies are covered by ``test_project_consistency.py``; this
file covers what makes the project buildable: the licence, the build backend, the module
that is built, the typing marker and the ignored build folder.
"""

import re
import tomllib
lazy from pathlib import Path

import pytest

BACKEND_RANGE = "uv_build>=0.13.13,<0.14"
CI_UV = re.compile(r"\buv==(\d+(?:\.\d+)*)")
BOUNDS = re.compile(r">=(\d+(?:\.\d+)*),<(\d+(?:\.\d+)*)")
LICENCE_LINE = "Copyright (c) 2026 David Rotthoff"
MIT_PERMISSION = "Permission is hereby granted, free of charge, to any person obtaining"


def read_project(*, root: Path) -> dict:
    """Parse the project file under ``root``."""
    return tomllib.loads((root / "pyproject.toml").read_text(encoding="utf-8"))


@pytest.mark.infrastructure
def test_the_project_carries_the_mit_licence_and_its_file(
    repository_root: Path,
) -> None:
    project = read_project(root=repository_root)["project"]

    assert project["license"] == "MIT"
    assert project["license-files"] == ["LICENSE"]


@pytest.mark.infrastructure
def test_the_licence_file_names_the_holder_and_grants_the_mit_permission(
    repository_root: Path,
) -> None:
    lines = (repository_root / "LICENSE").read_text(encoding="utf-8").splitlines()

    assert LICENCE_LINE in lines
    assert "MIT License" in lines[0]
    assert any(MIT_PERMISSION in line for line in lines)


@pytest.mark.infrastructure
def test_the_package_says_that_it_needs_a_posix_system(repository_root: Path) -> None:
    project = read_project(root=repository_root)["project"]

    assert "Operating System :: POSIX" in project["classifiers"]


@pytest.mark.infrastructure
def test_the_repository_readme_is_the_package_description(
    repository_root: Path,
) -> None:
    assert read_project(root=repository_root)["project"]["readme"] == "README.md"


@pytest.mark.infrastructure
def test_the_project_is_built_with_the_uv_backend(repository_root: Path) -> None:
    build = read_project(root=repository_root)["build-system"]

    assert build == {"requires": [BACKEND_RANGE], "build-backend": "uv_build"}


@pytest.mark.infrastructure
def test_only_the_framework_module_is_built(repository_root: Path) -> None:
    uv = read_project(root=repository_root)["tool"]["uv"]

    assert "package" not in uv
    assert uv["build-backend"]["module-name"] == "aoc_framework"
    assert uv["build-backend"]["module-root"] == "src"
    assert uv["build-backend"]["source-exclude"]


@pytest.mark.infrastructure
def test_the_backend_is_also_a_dev_dependency_as_a_fallback(
    repository_root: Path,
) -> None:
    dev = read_project(root=repository_root)["dependency-groups"]["dev"]

    assert BACKEND_RANGE.replace("uv_build", "uv-build") in dev


def version(*, text: str) -> tuple[int, ...]:
    """Return a dotted version as a tuple of numbers."""
    return tuple(int(part) for part in text.split("."))


def ci_uv_problems(*, ci: str, requires: str) -> list[str]:
    """Return why the uv that CI installs is outside the build backend's range."""
    pins = CI_UV.findall(ci)
    bounds = BOUNDS.search(requires)
    if len(pins) != 1 or bounds is None:
        return [f"need one uv==X in CI and a >=,< range: {pins}, {requires}"]
    low, high = (version(text=b) for b in bounds.groups())
    if not low <= version(text=pins[0]) < high:
        return [f"CI installs uv {pins[0]}, outside {requires}"]
    return []


@pytest.mark.infrastructure
def test_ci_installs_a_uv_inside_the_backend_range(repository_root: Path) -> None:
    ci = (repository_root / ".gitlab-ci.yml").read_text(encoding="utf-8")
    requires = read_project(root=repository_root)["build-system"]["requires"][0]

    assert ci_uv_problems(ci=ci, requires=requires) == []


@pytest.mark.infrastructure
@pytest.mark.parametrize(
    ("ci", "expected"),
    [
        ("  - pip install uv==0.13.13\n", []),
        (
            "  - pip install uv==0.13.7\n",
            ["CI installs uv 0.13.7, outside x>=0.13.13,<0.14"],
        ),
        (
            "  - pip install uv==0.14.0\n",
            ["CI installs uv 0.14.0, outside x>=0.13.13,<0.14"],
        ),
        (
            "  - pip install uv\n",
            ["need one uv==X in CI and a >=,< range: [], x>=0.13.13,<0.14"],
        ),
    ],
)
def test_ci_uv_problems_finds_a_uv_outside_the_range(
    ci: str, expected: list[str]
) -> None:
    assert ci_uv_problems(ci=ci, requires="x>=0.13.13,<0.14") == expected


@pytest.mark.infrastructure
def test_the_typing_marker_exists_and_is_empty(repository_root: Path) -> None:
    marker = repository_root / "src" / "aoc_framework" / "py.typed"

    assert marker.is_file()
    assert marker.read_bytes() == b""


@pytest.mark.infrastructure
def test_the_build_folder_is_ignored_by_git(repository_root: Path) -> None:
    lines = (repository_root / ".gitignore").read_text(encoding="utf-8").splitlines()

    assert "/dist/" in lines


FRAMEWORK_IGNORED_RULES = ["PLR0917", "FBT001", "FBT002"]
FRAMEWORK_GLOB = '"src/aoc_framework/**"'
GLOBAL_IGNORES = ["D203", "D213", "COM812", "ISC001", "CPY001"]


@pytest.mark.infrastructure
def test_the_positional_argument_rules_are_ignored_for_the_framework_only(
    repository_root: Path,
) -> None:
    lint = read_project(root=repository_root)["tool"]["ruff"]["lint"]
    ignores = lint["per-file-ignores"]

    assert sorted(ignores["src/aoc_framework/**"]) == sorted(FRAMEWORK_IGNORED_RULES)
    others = {
        glob: rules
        for glob, rules in ignores.items()
        if glob != "src/aoc_framework/**" and not glob.startswith("tests/")
    }
    assert all(
        rule not in rules
        for rules in others.values()
        for rule in FRAMEWORK_IGNORED_RULES
    )
    assert all(rule not in ignores["tests/**"] for rule in FRAMEWORK_IGNORED_RULES[:1])


@pytest.mark.infrastructure
def test_the_global_ignore_list_does_not_grow(repository_root: Path) -> None:
    lint = read_project(root=repository_root)["tool"]["ruff"]["lint"]

    assert lint["ignore"] == GLOBAL_IGNORES


@pytest.mark.infrastructure
def test_the_framework_ignore_entry_states_its_reason(repository_root: Path) -> None:
    lines = (
        (repository_root / "pyproject.toml").read_text(encoding="utf-8").splitlines()
    )
    entry = next(i for i, line in enumerate(lines) if line.startswith(FRAMEWORK_GLOB))
    reason = " ".join(
        line for line in lines[max(0, entry - 3) : entry + 1] if "#" in line
    )

    assert "call-site guard" in reason
    assert "max-positional-args" in reason
