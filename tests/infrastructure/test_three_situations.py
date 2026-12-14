"""Integration tests: one scenario, three situations, one result (FR-008, SC-002).

The same script runs in a checkout, from a copy of ``src/aoc_framework`` alone, and from
the unpacked wheel. The outputs must be equal apart from where the code was loaded from;
only the data folder may be touched, with owner-only modes. The checkout run uses the
source folder of ``repository_root`` so that a mutation run can aim it at a copy.
"""

# Standard libraries
import os
import re
import shutil
import stat
import subprocess
import sys
import sysconfig
import zipfile
from dataclasses import dataclass
from pathlib import Path

# Third-party packages
import pytest

# Local application
# None

REPOSITORY = Path(__file__).resolve().parents[2]
PRIVATE_DIR = 0o700
PRIVATE_FILE = 0o600
SCENARIO = """
import importlib.util
import sys

import aoc_framework
from aoc_framework.site.identity import user_agent
from aoc_framework.users import list_users
from aoc_framework.users.paths import data_dir, find_checkout_root


def origin(name):
    spec = importlib.util.find_spec(name)
    return None if spec is None else spec.origin


print("python", sys.version_info[:3])
print("version", aoc_framework.__version__)
print("agent", user_agent(contact_email=""))
print("data", data_dir())
print("users", list_users())
print("file", aoc_framework.__file__)
print("checkout", find_checkout_root())
print("aoc", origin("aoc"))
print("utils", origin("utils"))
"""
COMPARED = ("python", "version", "agent", "users")


@dataclass(frozen=True)
class Run:
    """The output of one situation and the folders it ran in."""

    output: dict[str, str]
    home: Path
    work: Path
    data: Path
    before: dict[str, dict[str, int]]
    after: dict[str, dict[str, int]]


def listing(*, folder: Path) -> dict[str, int]:
    """Return every path below ``folder`` with its permission bits."""
    return {
        path.relative_to(folder).as_posix(): stat.S_IMODE(path.lstat().st_mode)
        for path in sorted(folder.rglob("*"))
    }


def about_version(*, root: Path) -> str:
    """Read ``VERSION`` from ``_about.py`` under ``root`` without importing it."""
    text = (root / "src" / "aoc_framework" / "_about.py").read_text(encoding="utf-8")
    match = re.search(r'^VERSION = "([^"]+)"', text, re.MULTILINE)
    assert match is not None
    return match.group(1)


def third_party_paths() -> list[str]:
    """Return the parent's folders of third-party libraries (never the project)."""
    paths = sysconfig.get_paths()
    return list(dict.fromkeys([paths["purelib"], paths["platlib"]]))


def run_scenario(*, tmp_path: Path, name: str, isolated: bool, first_path: Path) -> Run:
    """Run ``SCENARIO`` in a child and return its output and folder listings."""
    base = tmp_path / name
    home, work, data = base / "home", base / "work", base / "data"
    for folder in (home, work):
        folder.mkdir(parents=True)
    data.mkdir()
    data.chmod(PRIVATE_DIR)
    search = [str(first_path), *(third_party_paths() if isolated else [])]
    environment = {
        "PATH": os.environ["PATH"],
        "HOME": str(home),
        "PYTHONDONTWRITEBYTECODE": "1",
        "PYTHONPATH": os.pathsep.join(search),
        "AOC_FRAMEWORK_DATA_DIR": str(data),
    }
    command = [sys.executable, *(["-S"] if isolated else []), "-c", SCENARIO]
    before = {
        "home": listing(folder=home),
        "work": listing(folder=work),
        "data": listing(folder=data),
    }

    completed = subprocess.run(  # noqa: S603  # fixed script, our own interpreter
        command, env=environment, cwd=work, capture_output=True, text=True, check=False
    )

    assert completed.returncode == 0, completed.stderr
    output = dict(line.split(" ", 1) for line in completed.stdout.splitlines())
    after = {
        "home": listing(folder=home),
        "work": listing(folder=work),
        "data": listing(folder=data),
    }
    return Run(
        output=output, home=home, work=work, data=data, before=before, after=after
    )


@pytest.fixture(scope="module")
def runs(
    tmp_path_factory: pytest.TempPathFactory,
    repository_root: Path,
    built: dict[str, Path],
) -> dict[str, Run]:
    """Run the scenario once in each situation."""
    tmp_path = tmp_path_factory.mktemp("situations")
    copy = tmp_path / "source-copy"
    shutil.copytree(
        repository_root / "src" / "aoc_framework",
        copy / "aoc_framework",
        ignore=shutil.ignore_patterns("__pycache__"),
    )
    site = tmp_path / "unpacked-wheel"
    with zipfile.ZipFile(built["wheel"]) as archive:
        archive.extractall(site)
    return {
        "checkout": run_scenario(
            tmp_path=tmp_path,
            name="checkout",
            isolated=False,
            first_path=repository_root / "src",
        ),
        "source copy": run_scenario(
            tmp_path=tmp_path, name="source-copy", isolated=True, first_path=copy
        ),
        "wheel": run_scenario(
            tmp_path=tmp_path, name="wheel", isolated=True, first_path=site
        ),
    }


@pytest.mark.infrastructure
def test_the_three_situations_give_the_same_result(runs: dict[str, Run]) -> None:
    """Show that the three situations give the same result."""
    # Act / Assert
    # Only the lines that do not show a location are compared: the Python version, the
    # package version, the identification text and the (empty) list of users.
    for key in COMPARED:
        assert len({run.output[key] for run in runs.values()}) == 1, key


@pytest.mark.infrastructure
def test_the_identification_is_the_distribution_name_and_the_version(
    runs: dict[str, Run], repository_root: Path
) -> None:
    """Show that the identification is the distribution name and the version."""
    # Arrange
    version = about_version(root=repository_root)

    # Act / Assert
    for name, run in runs.items():
        assert run.output["version"] == version, name
        assert run.output["agent"] == f"advent-of-code-framework/{version}", name
        assert run.output["users"] == "[]", name


@pytest.mark.infrastructure
def test_each_situation_uses_exactly_the_data_folder_it_was_given(
    runs: dict[str, Run],
) -> None:
    """Show that each situation uses exactly the data folder it was given."""
    # Act / Assert
    for name, run in runs.items():
        assert run.output["data"] == str(run.data), name


@pytest.mark.infrastructure
def test_a_checkout_is_found_only_in_the_checkout(
    runs: dict[str, Run], repository_root: Path
) -> None:
    """Show that a checkout is found only in the checkout."""
    # Act / Assert
    assert runs["checkout"].output["checkout"] == str(repository_root)
    assert runs["source copy"].output["checkout"] == "None"
    assert runs["wheel"].output["checkout"] == "None"


@pytest.mark.infrastructure
def test_the_copy_and_the_wheel_load_from_where_they_were_put(
    runs: dict[str, Run],
) -> None:
    """Show that the copy and the wheel load from where they were put."""
    # Act / Assert
    assert "/source-copy/" in runs["source copy"].output["file"]
    assert "/unpacked-wheel/" in runs["wheel"].output["file"]


@pytest.mark.infrastructure
def test_the_copy_and_the_wheel_cannot_see_the_solutions_or_the_helpers(
    runs: dict[str, Run], repository_root: Path
) -> None:
    """Show that the copy and the wheel cannot see the solutions or the helpers."""
    # Act / Assert
    for name in ("source copy", "wheel"):
        for key in ("aoc", "utils"):
            found = runs[name].output[key]
            assert found == "None" or not found.startswith(str(repository_root)), name


@pytest.mark.infrastructure
def test_only_the_data_folder_may_change_and_it_stays_owner_only(
    runs: dict[str, Run],
) -> None:
    """Show that only the data folder may change and it stays owner only."""
    # Act / Assert
    for name, run in runs.items():
        assert run.after["home"] == run.before["home"], name
        assert run.after["work"] == run.before["work"], name
        assert stat.S_IMODE(run.data.stat().st_mode) == PRIVATE_DIR, name
        assert all(
            mode in {PRIVATE_DIR, PRIVATE_FILE} for mode in run.after["data"].values()
        ), name
