"""Integration tests: a fresh interpreter reports the package name and version."""

# Standard libraries
import os
import subprocess
import sys
from pathlib import Path

# Third-party packages
import pytest

# Local application
from aoc_framework import _about

SOURCE = Path(__file__).resolve().parents[4] / "src"
SCRIPT = (
    "import aoc_framework\n"
    "from aoc_framework import _about\n"
    "print(aoc_framework.__version__)\n"
    "print(_about.NAME)\n"
)


@pytest.mark.integration
def test_a_fresh_interpreter_reports_the_version_and_the_name(tmp_path: Path) -> None:
    """Show that a fresh interpreter reports the version and the name."""
    # Arrange
    # No installation exists before C5, so the source folder is put on the path by hand;
    # -S keeps the interpreter free of everything else.
    environment = {
        "PATH": os.environ["PATH"],
        "HOME": str(tmp_path),
        "PYTHONPATH": str(SOURCE),
        "PYTHONDONTWRITEBYTECODE": "1",
    }

    # Act
    completed = subprocess.run(  # noqa: S603  # fixed script run with our own interpreter
        [sys.executable, "-S", "-c", SCRIPT],
        env=environment,
        cwd=tmp_path,
        capture_output=True,
        text=True,
        check=True,
    )

    # Assert
    assert completed.stdout.split() == [_about.VERSION, _about.NAME]
