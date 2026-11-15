"""Integration tests: importing the gateway configures aocd before aocd loads."""

import os
import subprocess
import sys
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[5]
SCRIPT = """
import logging
import sys

assert "aocd" not in sys.modules, "aocd was imported before the gateway"
import {module}  # noqa: F401
import aocd.models

from framework.users.redaction import TOKEN_FILTER

print(aocd.models.AOCD_DATA_DIR)
print(aocd.models.AOCD_CONFIG_DIR)
print(TOKEN_FILTER in logging.getLogger("aocd.utils").filters)
"""


@pytest.mark.integration
@pytest.mark.parametrize(
    "module",
    ["framework.users._aocd", "framework.cache.pages", "framework.site.policy"],
)
def test_a_fresh_interpreter_gets_aocd_configured_before_it_is_imported(
    tmp_path: Path, module: str
) -> None:
    environment = {
        "PATH": os.environ["PATH"],
        "HOME": str(tmp_path),
        "PYTHONPATH": str(REPO_ROOT / "src"),
    }
    data_existed = (REPO_ROOT / "aoc-data").exists()

    completed = subprocess.run(  # noqa: S603  # fixed script run with our own interpreter
        [sys.executable, "-c", SCRIPT.replace("{module}", module)],
        env=environment,
        cwd=tmp_path,
        capture_output=True,
        text=True,
        check=False,
    )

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
import framework.users._aocd as gateway
from framework.site.policy import IdentifiedHeaders

client = gateway.http
print(isinstance(client.pool_manager.headers, IdentifiedHeaders))
print(callable(vars(client).get("_limiter")))
print(sorted(os.listdir(".")) == before)
"""


@pytest.mark.integration
def test_importing_the_gateway_installs_the_request_policy_and_creates_nothing(
    tmp_path: Path,
) -> None:
    environment = {
        "PATH": os.environ["PATH"],
        "HOME": str(tmp_path),
        "PYTHONPATH": str(REPO_ROOT / "src"),
    }
    data_existed = (REPO_ROOT / "aoc-data").exists()

    completed = subprocess.run(  # noqa: S603  # fixed script run with our own interpreter
        [sys.executable, "-c", POLICY_SCRIPT],
        env=environment,
        cwd=tmp_path,
        capture_output=True,
        text=True,
        check=False,
    )

    assert completed.returncode == 0, completed.stderr
    assert completed.stdout.split() == ["True", "True", "True"]
    assert (REPO_ROOT / "aoc-data").exists() == data_existed
    assert not (REPO_ROOT / "aoc-data" / "config.json").exists()
