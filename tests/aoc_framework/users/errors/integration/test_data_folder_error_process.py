"""Integration tests: the data-folder errors cross a process boundary intact."""

# Standard libraries
import base64
import os
import pickle
import subprocess
import sys
from pathlib import Path

# Third-party packages
import pytest

# Local application
from aoc_framework.users.errors import (
    DataFolderNotFoundError,
    DataFolderRejectedError,
)

REPO_ROOT = Path(__file__).resolve().parents[5]
SCRIPT = """
import base64
import pickle
import sys

from aoc_framework.users.errors import DataFolderNotFoundError, DataFolderRejectedError

errors = [
    DataFolderNotFoundError(),
    DataFolderRejectedError(
        source="AOC_FRAMEWORK_DATA_DIR", folder="/data", reason="not a directory"
    ),
]
sys.stdout.write(base64.b64encode(pickle.dumps(errors)).decode())
"""


@pytest.mark.integration
def test_errors_pickled_in_a_child_process_arrive_with_the_same_text(
    tmp_path: Path,
) -> None:
    """Show that errors pickled in a child process arrive with the same text."""
    # Arrange
    environment = {
        "PATH": os.environ["PATH"],
        "HOME": str(tmp_path),
        "PYTHONPATH": str(REPO_ROOT / "src"),
    }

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
    received = pickle.loads(base64.b64decode(completed.stdout))  # noqa: S301  # our child
    expected = [
        DataFolderNotFoundError(),
        DataFolderRejectedError(
            source="AOC_FRAMEWORK_DATA_DIR", folder="/data", reason="not a directory"
        ),
    ]
    assert [type(error) for error in received] == [type(error) for error in expected]
    assert [str(error) for error in received] == [str(error) for error in expected]
