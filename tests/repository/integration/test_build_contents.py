"""Integration tests: what the built wheel and source distribution contain.

Both are built offline from the repository into a temporary folder (FR-009, FR-010,
FR-016, FR-025, SC-003). pytest-socket does not cover a child process, so the build is
told to stay offline (``--offline`` and ``UV_OFFLINE``); a build that needed the network
would fail here. Nothing is written to the repository's ``dist/``.
"""

import email
import os
import re
import shutil
import subprocess
import sys
import tarfile
import zipfile
from pathlib import Path

import pytest
from packaging.requirements import Requirement

from aoc_framework import _about

PINNED_UV = ((0, 13, 7), (0, 14, 0))
EXPECTED_DEPENDENCIES = {
    "advent-of-code-data>=2.2.0,<3",
    "aocd-example-parser>=2025.12.12",
    "urllib3>=2",
}
SDIST_FILES = {"PKG-INFO", "pyproject.toml", "pyproject.toml.orig", "LICENSE"}
FORBIDDEN_IN_SDIST = (
    "src/aoc/",
    "src/utils/",
    "tests/",
    "specs/",
    "docs/",
    "coverage/",
    "local/",
    "aoc-data/",
    ".specify/",
    ".claude/",
    "uv.lock",
    "README.md",
)


def uv_version(*, uv: str) -> tuple[int, ...]:
    """Return the version of the installed ``uv`` as a tuple of numbers."""
    text = subprocess.run(  # noqa: S603  # fixed command
        [uv, "--version"], capture_output=True, text=True, check=True
    ).stdout
    match = re.search(r"(\d+)\.(\d+)\.(\d+)", text)
    assert match is not None, text
    return tuple(int(part) for part in match.groups())


@pytest.fixture(scope="module")
def built(
    tmp_path_factory: pytest.TempPathFactory, repository_root: Path
) -> dict[str, Path]:
    """Build the wheel and the sdist offline and return their paths."""
    uv = shutil.which("uv")
    if uv is None:
        pytest.skip("uv is not on PATH, so the package cannot be built here")
    found = uv_version(uv=uv)
    if not PINNED_UV[0] <= found < PINNED_UV[1]:
        pytest.fail(
            f"uv {'.'.join(map(str, found))} is outside the pinned uv_build range "
            ">=0.13.7,<0.14; update [build-system] and the dev group together"
        )
    work = tmp_path_factory.mktemp("build")
    out = work / "dist"
    environment = {
        "PATH": os.environ["PATH"],
        "HOME": str(work),
        "UV_OFFLINE": "1",
        "UV_CACHE_DIR": os.environ.get(
            "UV_CACHE_DIR", str(Path.home() / ".cache" / "uv")
        ),
    }
    if "UV_PYTHON_INSTALL_DIR" in os.environ:
        environment["UV_PYTHON_INSTALL_DIR"] = os.environ["UV_PYTHON_INSTALL_DIR"]
    for kind in ("--wheel", "--sdist"):
        completed = subprocess.run(  # noqa: S603  # fixed command
            [
                uv,
                "build",
                str(repository_root),
                kind,
                "--no-build-isolation",
                "--offline",
                "--python",
                sys.executable,
                "--out-dir",
                str(out),
            ],
            env=environment,
            cwd=work,
            capture_output=True,
            text=True,
            check=False,
        )
        assert completed.returncode == 0, completed.stderr
    return {
        "wheel": next(out.glob("*.whl")),
        "sdist": next(out.glob("*.tar.gz")),
    }


def wheel_files(*, wheel: Path) -> list[str]:
    """Return the file entries (not directory entries) of the wheel."""
    with zipfile.ZipFile(wheel) as archive:
        return [name for name in archive.namelist() if not name.endswith("/")]


@pytest.mark.integration
def test_the_wheel_holds_only_the_framework_and_its_metadata(
    built: dict[str, Path],
) -> None:
    files = wheel_files(wheel=built["wheel"])
    dist_info = f"advent_of_code_framework-{_about.VERSION}.dist-info"

    assert {name.split("/")[0] for name in files} == {"aoc_framework", dist_info}
    assert "aoc_framework/py.typed" in files
    assert f"{dist_info}/licenses/LICENSE" in files
    assert not [
        name for name in files if "__pycache__" in name or name.endswith(".pyc")
    ]
    assert "aoc_framework/_about.py" in files


@pytest.mark.integration
def test_the_wheel_metadata_names_the_package_licence_and_dependencies(
    built: dict[str, Path],
) -> None:
    with zipfile.ZipFile(built["wheel"]) as archive:
        name = next(n for n in archive.namelist() if n.endswith("/METADATA"))
        metadata = email.message_from_bytes(archive.read(name))

    assert metadata["Name"] == "advent-of-code-framework"
    assert metadata["Version"] == _about.VERSION
    assert metadata["License-Expression"] == "MIT"
    assert "LICENSE" in (metadata.get_all("License-File") or [])
    assert metadata["Requires-Python"] == ">=3.15"
    required = {Requirement(text) for text in metadata.get_all("Requires-Dist") or []}
    assert required == {Requirement(text) for text in EXPECTED_DEPENDENCIES}


@pytest.mark.integration
def test_the_source_distribution_holds_only_the_framework_and_its_project_files(
    built: dict[str, Path],
) -> None:
    with tarfile.open(built["sdist"]) as archive:
        members = [member.name for member in archive.getmembers() if member.isfile()]
    top = {name.split("/")[0] for name in members}
    relative = [name.split("/", 1)[1] for name in members]

    assert top == {f"advent_of_code_framework-{_about.VERSION}"}
    assert {name for name in relative if "/" not in name} == SDIST_FILES
    assert all(
        name in SDIST_FILES or name.startswith("src/aoc_framework/")
        for name in relative
    )
    assert "src/aoc_framework/py.typed" in relative
    assert not [name for name in relative if name.startswith(FORBIDDEN_IN_SDIST)]
    assert not [name for name in relative if "__pycache__" in name]
