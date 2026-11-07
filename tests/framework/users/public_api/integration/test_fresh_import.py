"""Integration tests: a fresh interpreter importing the package (FR-017, FR-018)."""

import os
import subprocess
import sys
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[5]
SCRIPT = """
import sys

assert "aocd" not in sys.modules
import framework.users as users
import aocd.models

missing = [name for name in users.__all__ if not hasattr(users, name)]
print(missing)
print(aocd.models.AOCD_DATA_DIR)
print("selenium" in sys.modules)
"""


@pytest.mark.integration
def test_importing_the_package_configures_aocd_and_loads_no_browser_library(
    tmp_path: Path,
) -> None:
    environment = {
        "PATH": os.environ["PATH"],
        "HOME": str(tmp_path),
        "PYTHONPATH": str(REPO_ROOT / "src"),
    }
    existed = (REPO_ROOT / "aoc-data").exists()

    completed = subprocess.run(  # noqa: S603  # fixed script run with our own interpreter
        [sys.executable, "-c", SCRIPT],
        env=environment,
        cwd=tmp_path,
        capture_output=True,
        text=True,
        check=False,
    )

    assert completed.returncode == 0, completed.stderr
    missing, data_dir, selenium_loaded = completed.stdout.splitlines()
    assert missing == "[]"
    assert data_dir == str(REPO_ROOT / "aoc-data")
    assert selenium_loaded == "False"
    assert (REPO_ROOT / "aoc-data").exists() == existed
