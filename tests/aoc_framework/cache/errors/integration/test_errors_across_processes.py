"""Integration test: cache errors cross a real process boundary intact."""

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
from aoc_framework.cache.errors import (
    CacheDirectoryError,
    InitialPageUnavailableError,
    InvalidAccountIdError,
    InvalidPuzzleDateError,
    PageNotRecognisedError,
)

REPO_ROOT = Path(__file__).resolve().parents[5]
SCRIPT = """
import base64, pickle, sys
from aoc_framework.cache.errors import (
    CacheDirectoryError, InitialPageUnavailableError, InvalidAccountIdError,
    InvalidPuzzleDateError, PageNotRecognisedError,
)
errors = [
    InvalidPuzzleDateError(field="year", value=2014),
    InvalidAccountIdError(account_id="../x"),
    CacheDirectoryError(folder="/data/111/2025", reason="Permission denied"),
    PageNotRecognisedError(year=2025, day=1),
    InitialPageUnavailableError(year=2025, day=1),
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
        InvalidPuzzleDateError(field="year", value=2014),
        InvalidAccountIdError(account_id="../x"),
        CacheDirectoryError(folder="/data/111/2025", reason="Permission denied"),
        PageNotRecognisedError(year=2025, day=1),
        InitialPageUnavailableError(year=2025, day=1),
    ]
    assert [type(error) for error in received] == [type(error) for error in expected]
    assert [str(error) for error in received] == [str(error) for error in expected]
