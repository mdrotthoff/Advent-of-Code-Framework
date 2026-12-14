"""Integration tests: a fresh interpreter importing the package (FR-017, FR-018)."""

# Standard libraries
import os
import subprocess
import sys
from pathlib import Path

# Third-party packages
import pytest

# Local application
# None

REPO_ROOT = Path(__file__).resolve().parents[5]
SCRIPT = """
import sys

assert "aocd" not in sys.modules
import aoc_framework.users as users
import aocd.models

missing = [name for name in users.__all__ if not hasattr(users, name)]
print(missing)
print(aocd.models.AOCD_DATA_DIR)
"""


@pytest.mark.integration
def test_importing_the_package_configures_aocd(
    tmp_path: Path,
) -> None:
    """Show that importing the package configures aocd."""
    # Arrange
    environment = {
        "PATH": os.environ["PATH"],
        "HOME": str(tmp_path),
        "PYTHONPATH": str(REPO_ROOT / "src"),
    }
    existed = (REPO_ROOT / "aoc-data").exists()

    # Act
    completed = subprocess.run(  # noqa: S603  # fixed script run with our own interpreter
        [sys.executable, "-c", SCRIPT],
        env=environment,
        cwd=tmp_path,
        capture_output=True,
        text=True,
        check=False,
    )

    # Assert
    assert completed.returncode == 0, completed.stderr
    missing, data_dir = completed.stdout.splitlines()
    assert missing == "[]"
    assert data_dir == str(REPO_ROOT / "aoc-data")
    assert (REPO_ROOT / "aoc-data").exists() == existed
