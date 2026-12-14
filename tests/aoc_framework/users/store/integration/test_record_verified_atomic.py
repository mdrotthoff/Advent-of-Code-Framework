"""Integration test: recording one account from many processes has one winner."""

# Standard libraries
import os
import subprocess
import sys
from pathlib import Path

# Third-party packages
import pytest

# Local application
from aoc_framework.users.store import AccountStore

REPO_ROOT = Path(__file__).resolve().parents[5]
PROCESS_COUNT = 4
SCRIPT = """
import sys
from pathlib import Path
from aoc_framework.users.errors import AccountAlreadyRegisteredError
from aoc_framework.users.store import AccountStore

store = AccountStore(directory=Path(sys.argv[1]))
record = {"provider": "github", "account_name": "octocat", "account_id": "123456"}
try:
    store.record_verified(name=sys.argv[2], record=record)
except AccountAlreadyRegisteredError:
    print("taken")
else:
    print("won")
"""


@pytest.mark.integration
def test_only_one_of_many_concurrent_processes_wins_an_account(tmp_path: Path) -> None:
    """Show that only one of many concurrent processes wins an account."""
    # Arrange
    directory = tmp_path / "aoc-data"
    environment = {
        "PATH": os.environ["PATH"],
        "HOME": str(tmp_path),
        "PYTHONPATH": str(REPO_ROOT / "src"),
    }
    processes = [
        subprocess.Popen(  # noqa: S603  # fixed script run with our own interpreter
            [sys.executable, "-c", SCRIPT, str(directory), f"user{number}"],
            env=environment,
            cwd=tmp_path,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
        )
        for number in range(PROCESS_COUNT)
    ]

    # Act
    results = [process.communicate(timeout=60) for process in processes]

    # Assert
    assert [process.returncode for process in processes] == [0] * PROCESS_COUNT, results
    outcomes = sorted(stdout.strip() for stdout, _stderr in results)
    assert outcomes == ["taken"] * (PROCESS_COUNT - 1) + ["won"]
    store = AccountStore(directory=directory)
    assert len(store.names()) == 1
    assert store.name_for_account(account_id="123456") == store.names()[0]
