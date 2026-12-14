"""Integration tests: a copy of ``src/aoc_framework`` alone imports in a fresh process.

The copy has no project file, no ``aoc`` and no ``utils`` next to it, and nothing
chooses a data folder: the import must succeed and create nothing (FR-007, FR-019,
SC-002).
"""

# Standard libraries
import os
import shutil
import subprocess
import sys
import sysconfig
from pathlib import Path

# Third-party packages
import pytest

# Local application
from aoc_framework import _about
from aoc_framework.site.identity import user_agent

SOURCE = Path(__file__).resolve().parents[4] / "src" / "aoc_framework"
SCRIPT = """
import os
from importlib.metadata import entry_points

import aoc_framework
import aoc_framework.cache
import aoc_framework.site
import aoc_framework.users
from aoc_framework.site.identity import user_agent

print(aoc_framework.__file__)
print(os.environ.get("AOCD_DIR"))
print(len(entry_points(group="adventofcode.examples")) > 0)
print(user_agent(contact_email=""))
"""


def child_environment(*, home: Path | None, copy: Path) -> dict[str, str]:
    """Return a minimal environment: the copy first, then the third-party libraries."""
    paths = sysconfig.get_paths()
    search = [str(copy), paths["purelib"], paths["platlib"]]
    environment = {
        "PATH": os.environ["PATH"],
        "PYTHONPATH": os.pathsep.join(dict.fromkeys(search)),
        "PYTHONDONTWRITEBYTECODE": "1",
    }
    if home is not None:
        environment["HOME"] = str(home)
    return environment


def run_in_copy(*, tmp_path: Path, with_home: bool) -> list[str]:
    """Import the package from a copy in ``-S`` mode; return the printed lines."""
    copy = tmp_path / "copy"
    shutil.copytree(
        SOURCE, copy / "aoc_framework", ignore=shutil.ignore_patterns("__pycache__")
    )
    home = tmp_path / "home"
    home.mkdir()
    work = tmp_path / "work"
    work.mkdir()
    before = sorted(
        path.name for path in tmp_path.rglob("*") if "copy" not in path.parts
    )

    completed = subprocess.run(  # noqa: S603  # fixed script run with our own interpreter
        [sys.executable, "-S", "-c", SCRIPT],
        env=child_environment(home=home if with_home else None, copy=copy),
        cwd=work,
        capture_output=True,
        text=True,
        check=False,
    )

    assert completed.returncode == 0, completed.stderr
    after = sorted(
        path.name for path in tmp_path.rglob("*") if "copy" not in path.parts
    )
    assert after == before  # nothing was created in the work folder or the home
    return completed.stdout.splitlines()


@pytest.mark.integration
def test_a_copy_alone_imports_and_creates_nothing(tmp_path: Path) -> None:
    """Show that a copy of the package alone imports and creates nothing."""
    # Act
    lines = run_in_copy(tmp_path=tmp_path, with_home=True)

    # Assert
    assert Path(lines[0]).is_relative_to(tmp_path / "copy")
    assert lines[1] == "None"
    assert lines[2] == "True"
    assert lines[3] == user_agent(contact_email="")
    assert lines[3] == f"{_about.NAME}/{_about.VERSION}"


@pytest.mark.integration
def test_a_copy_imports_even_when_home_is_unset(tmp_path: Path) -> None:
    """Show that a copy imports even when the home variable is unset."""
    # Act
    # aocd's own expanduser falls back to the account database, so this still works.
    lines = run_in_copy(tmp_path=tmp_path, with_home=False)

    # Assert
    assert lines[1] == "None"
    assert lines[3] == f"{_about.NAME}/{_about.VERSION}"
