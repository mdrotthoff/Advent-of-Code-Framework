"""Fixtures for the tests of ``tools/release_files.py``.

Everything is made up: a project folder with a project file, a change log and a git
repository whose ``origin`` is a local bare repository holding the tag; a wheel and a
source distribution whose bytes are built at run time. No test reads the real
registry or GitHub; the servers are loopback ``pytest-httpserver`` instances.
"""

# Standard libraries
import hashlib
import io
import subprocess
import zipfile
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

# Third-party packages
import pytest

# Local application
# None

__all__ = ["make_wheel_fixture", "release_files_project", "untagged_project"]

NAME = "advent-of-code-framework"
VERSION = "0.5.0"
SLUG = "someone/solver"
WHEEL = f"advent_of_code_framework-{VERSION}-py3-none-any.whl"
SDIST = f"advent_of_code_framework-{VERSION}.tar.gz"
CHANGELOG = f"""# Changelog

Intro text.

## [{VERSION}] - 2026-12-05

### Changed

- The project site moved.

## [0.4.0] - 2026-11-29

### Added

- Something older.
"""


def make_wheel(*, version: str) -> bytes:
    """Return the bytes of a made-up wheel whose metadata names ``version``."""
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w") as archive:
        archive.writestr("aoc_framework/__init__.py", "")
        archive.writestr(
            f"advent_of_code_framework-{version}.dist-info/METADATA",
            f"Metadata-Version: 2.4\nName: {NAME}\nVersion: {version}\n",
        )
    return buffer.getvalue()


def sha256(*, data: bytes) -> str:
    """Return the hexadecimal sha256 of ``data``."""
    return hashlib.sha256(data).hexdigest()


def git(*args: str, cwd: Path) -> None:
    """Run ``git`` quietly in ``cwd`` with an isolated configuration."""
    subprocess.run(  # noqa: S603  # fixed test commands
        [  # noqa: S607  # git is found on PATH
            "git",
            "-c",
            "user.name=Test",
            "-c",
            "user.email=test@example.test",
            "-c",
            "init.defaultBranch=main",
            *args,
        ],
        cwd=cwd,
        capture_output=True,
        check=True,
    )


@dataclass(frozen=True)
class Project:
    """A made-up project folder and the bytes of its two release files."""

    root: Path
    wheel: bytes
    sdist: bytes


def make_project(*, root: Path, tag: str | None) -> Path:
    """Create a project folder with a git repository; push ``tag`` to its origin."""
    origin = root / "origin.git"
    work = root / "work"
    origin.mkdir(parents=True)
    work.mkdir()
    git("init", "--bare", "-q", cwd=origin)
    (work / "pyproject.toml").write_text(
        f'[project]\nname = "{NAME}"\nversion = "{VERSION}"\n\n'
        f'[project.urls]\nRepository = "https://github.com/{SLUG}"\n',
        encoding="utf-8",
    )
    (work / "CHANGELOG.md").write_text(CHANGELOG, encoding="utf-8")
    git("init", "-q", cwd=work)
    git("add", ".", cwd=work)
    git("commit", "-q", "-m", "start", cwd=work)
    git("remote", "add", "origin", str(origin), cwd=work)
    git("push", "-q", "origin", "main", cwd=work)
    if tag is not None:
        git("tag", tag, cwd=work)
        git("push", "-q", "origin", f"refs/tags/{tag}", cwd=work)
    return work


@pytest.fixture(name="make_wheel")
def make_wheel_fixture() -> Callable[..., bytes]:
    """Return the function that builds a made-up wheel for a version."""
    return make_wheel


@pytest.fixture(name="project")
def release_files_project(tmp_path: Path) -> Project:
    """Return a project whose origin holds the tag of the version."""
    return Project(
        root=make_project(root=tmp_path, tag=f"v{VERSION}"),
        wheel=make_wheel(version=VERSION),
        sdist=b"made-up source distribution " + VERSION.encode(),
    )


@pytest.fixture
def untagged_project(tmp_path: Path) -> Project:
    """Return a project whose origin does not hold the tag of the version."""
    return Project(
        root=make_project(root=tmp_path, tag=None),
        wheel=make_wheel(version=VERSION),
        sdist=b"made-up source distribution " + VERSION.encode(),
    )
