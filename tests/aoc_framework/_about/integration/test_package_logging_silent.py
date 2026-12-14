"""Integration tests: importing the package configures no logging (feature 014).

A library adds only a ``NullHandler`` to its own logger; the application decides what is
shown. With nothing configured, a warning from a module of the package prints nothing,
not even Python's last-resort message.
"""

# Standard libraries
import os
import subprocess
import sys
from pathlib import Path

# Third-party packages
import pytest

# Local application
# None

SOURCE = Path(__file__).resolve().parents[4] / "src"
SCRIPT = (
    "import logging\n"
    "import aoc_framework\n"
    "package = logging.getLogger('aoc_framework')\n"
    "print([type(handler).__name__ for handler in package.handlers])\n"
    "print(logging.root.handlers)\n"
    "logging.getLogger('aoc_framework.cache.puzzle').warning('a warning')\n"
    "logging.getLogger('aoc_framework.site.settings').error('an error')\n"
)


@pytest.mark.integration
def test_a_fresh_interpreter_logs_nothing_and_the_package_has_a_null_handler(
    tmp_path: Path,
) -> None:
    """Show that nothing is printed and the package logger holds one NullHandler."""
    # Arrange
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
    assert completed.stdout.splitlines() == ["['NullHandler']", "[]"]
    assert completed.stderr == ""
