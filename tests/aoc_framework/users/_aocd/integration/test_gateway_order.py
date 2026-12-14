"""Integration tests: importing the gateway configures aocd before aocd loads."""

# Standard libraries
import os
import shutil
import subprocess
import sys
from pathlib import Path

# Third-party packages
import pytest

# Local application
# None

REPO_ROOT = Path(__file__).resolve().parents[5]
SCRIPT = """
import logging
import sys

assert "aocd" not in sys.modules, "aocd was imported before the gateway"
import {module}  # noqa: F401
import aocd.models

from aoc_framework.users.redaction import TOKEN_FILTER

print(aocd.models.AOCD_DATA_DIR)
print(aocd.models.AOCD_CONFIG_DIR)
print(TOKEN_FILTER in logging.getLogger("aocd.utils").filters)
"""


@pytest.mark.integration
@pytest.mark.parametrize(
    "module",
    [
        "aoc_framework.users._aocd",
        "aoc_framework.cache.pages",
        "aoc_framework.site.policy",
    ],
)
def test_a_fresh_interpreter_gets_aocd_configured_before_it_is_imported(
    tmp_path: Path, module: str
) -> None:
    """Show that a fresh interpreter gets aocd configured before it is imported."""
    # Arrange
    environment = {
        "PATH": os.environ["PATH"],
        "HOME": str(tmp_path),
        "PYTHONPATH": str(REPO_ROOT / "src"),
    }
    data_existed = (REPO_ROOT / "aoc-data").exists()

    # Act
    completed = subprocess.run(  # noqa: S603  # fixed script run with our own interpreter
        [sys.executable, "-c", SCRIPT.replace("{module}", module)],
        env=environment,
        cwd=tmp_path,
        capture_output=True,
        text=True,
        check=False,
    )

    # Assert
    assert completed.returncode == 0, completed.stderr
    data_line, config_line, filter_line = completed.stdout.split()
    assert data_line == str(REPO_ROOT / "aoc-data")
    assert config_line == str(REPO_ROOT / "aoc-data")
    assert filter_line == "True"
    assert (REPO_ROOT / "aoc-data").exists() == data_existed


POLICY_SCRIPT = """
import os
import sys

before = sorted(os.listdir("."))
import aoc_framework.users._aocd as gateway
from aoc_framework.site.policy import IdentifiedHeaders

client = gateway.http
print(isinstance(client.pool_manager.headers, IdentifiedHeaders))
print(callable(vars(client).get("_limiter")))
print(sorted(os.listdir(".")) == before)
"""


@pytest.mark.integration
def test_importing_the_gateway_installs_the_request_policy_and_creates_nothing(
    tmp_path: Path,
) -> None:
    """Show that importing the gateway installs the policy and creates nothing."""
    # A scratch copy of the project, so the data folder is a temporary one: the test
    # never looks at the owner's real aoc-data, whatever it holds.

    # Arrange
    project = tmp_path / "project"
    project.mkdir()
    shutil.copy(REPO_ROOT / "pyproject.toml", project / "pyproject.toml")
    shutil.copytree(
        REPO_ROOT / "src",
        project / "src",
        ignore=shutil.ignore_patterns("__pycache__"),
    )
    environment = {
        "PATH": os.environ["PATH"],
        "HOME": str(tmp_path),
        "PYTHONPATH": str(project / "src"),
    }

    # Act
    completed = subprocess.run(  # noqa: S603  # fixed script run with our own interpreter
        [sys.executable, "-c", POLICY_SCRIPT],
        env=environment,
        cwd=project,
        capture_output=True,
        text=True,
        check=False,
    )

    # Assert
    assert completed.returncode == 0, completed.stderr
    assert completed.stdout.split() == ["True", "True", "True"]
    assert not (project / "aoc-data").exists()  # no folder, so no config.json either
