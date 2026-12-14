"""Integration tests: real files, real locks, and real concurrent processes."""

# Standard libraries
import os
import stat
import subprocess
import sys
from functools import partial
from pathlib import Path

# Third-party packages
import pytest

# Local application
from aoc_framework.users.errors import DamagedTokenFileError, LockTimeoutError
from aoc_framework.users.store import (
    AccountRecord,
    AccountStore,
    LockSettings,
    TokenStore,
    exclusive_lock,
)

REPO_ROOT = Path(__file__).resolve().parents[5]
PROCESS_COUNT = 4
ADDS_PER_PROCESS = 15
ADD_SCRIPT = """
import sys
from pathlib import Path
from aoc_framework.users.store import TokenStore

directory, prefix, count = Path(sys.argv[1]), sys.argv[2], int(sys.argv[3])
store = TokenStore(directory=directory)
for index in range(count):
    store.add(name=f"{prefix}{index}", token=f"{prefix}-token-{index}")
"""
LOCKED_SCRIPT = """
import sys
from pathlib import Path
from aoc_framework.users.errors import LockTimeoutError
from aoc_framework.users.store import LockSettings, TokenStore

store = TokenStore(directory=Path(sys.argv[1]), lock=LockSettings(timeout=0.3))
try:
    store.add(name="blocked", token="blocked-token")
except LockTimeoutError:
    print("timeout")
"""
OCTOCAT: AccountRecord = {
    "provider": "github",
    "account_name": "octocat",
    "account_id": "1",
}


def run_python(
    *, script: str, arguments: list[str], home: Path
) -> subprocess.Popen[str]:
    """Start a child interpreter that can import ``aoc_framework`` from ``src``."""
    environment = {
        "PATH": os.environ["PATH"],
        "HOME": str(home),
        "PYTHONPATH": str(REPO_ROOT / "src"),
    }
    return subprocess.Popen(  # noqa: S603  # fixed script run with our own interpreter
        [sys.executable, "-c", script, *arguments],
        env=environment,
        cwd=home,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
    )


def mode_of(path: Path) -> int:
    """Return the permission bits of ``path``."""
    return stat.S_IMODE(path.stat().st_mode)


@pytest.mark.integration
def test_concurrent_processes_lose_no_updates(tmp_path: Path) -> None:
    """Show that concurrent processes lose no updates."""
    # Arrange
    directory = tmp_path / "aoc-data"
    processes = [
        run_python(
            script=ADD_SCRIPT,
            arguments=[str(directory), f"p{number}-", str(ADDS_PER_PROCESS)],
            home=tmp_path,
        )
        for number in range(PROCESS_COUNT)
    ]

    # Act
    results = [process.communicate(timeout=60) for process in processes]

    # Assert
    assert [process.returncode for process in processes] == [0] * PROCESS_COUNT, results
    store = TokenStore(directory=directory)
    assert len(store.names()) == PROCESS_COUNT * ADDS_PER_PROCESS
    assert store.token_for(name="p2-7") == "p2--token-7"


@pytest.mark.integration
def test_a_held_lock_blocks_writes_in_the_same_process(tmp_path: Path) -> None:
    """Show that a held lock blocks writes in the same process."""
    # Arrange
    directory = tmp_path / "aoc-data"
    store = TokenStore(directory=directory, lock=LockSettings(timeout=0.3))
    store.add(name="alex", token="first-token-value")
    before = store.path.read_bytes()

    # Act
    with exclusive_lock(path=directory / ".tokens.lock", settings=LockSettings()):
        with pytest.raises(LockTimeoutError):
            store.add(name="sam", token="second-token-value")
        with pytest.raises(LockTimeoutError):
            store.remove(name="alex")

    # Assert
    assert store.path.read_bytes() == before


@pytest.mark.integration
def test_a_held_lock_blocks_writes_from_another_process(tmp_path: Path) -> None:
    """Show that a held lock blocks writes from another process."""
    # Arrange
    directory = tmp_path / "aoc-data"
    TokenStore(directory=directory).add(name="alex", token="first-token-value")
    before = (directory / "accounts.json").read_bytes()

    # Act
    with exclusive_lock(path=directory / ".tokens.lock", settings=LockSettings()):
        process = run_python(
            script=LOCKED_SCRIPT, arguments=[str(directory)], home=tmp_path
        )
        stdout, stderr = process.communicate(timeout=60)

    # Assert
    assert process.returncode == 0, stderr
    assert stdout.strip() == "timeout"
    assert (directory / "accounts.json").read_bytes() == before


@pytest.mark.integration
def test_a_damaged_token_file_stops_every_operation_and_is_never_rewritten(
    tmp_path: Path,
) -> None:
    """Show that a damaged token file stops every operation and is never rewritten."""
    # Arrange
    store = TokenStore(directory=tmp_path / "aoc-data")
    store.path.parent.mkdir()
    store.path.write_text("{not json", encoding="utf-8")
    before = store.path.read_bytes()

    operations = [
        store.names,
        partial(store.token_for, name="alex"),
        partial(store.add, name="alex", token="a-token-value"),
        partial(store.replace, name="alex", token="a-token-value"),
        partial(store.remove, name="alex"),
    ]

    # Act
    for operation in operations:
        with pytest.raises(DamagedTokenFileError):
            operation()

    # Assert
    assert store.path.read_bytes() == before


@pytest.mark.integration
def test_a_damaged_account_file_stops_every_operation_and_is_never_rewritten(
    tmp_path: Path,
) -> None:
    """Show that a damaged account file stops every operation and is never rewritten."""
    # Arrange
    store = AccountStore(directory=tmp_path / "aoc-data")
    store.path.parent.mkdir()
    store.path.write_text("[]", encoding="utf-8")
    before = store.path.read_bytes()

    operations = [
        store.names,
        partial(store.get, name="alex"),
        partial(store.set, name="alex", record=OCTOCAT),
        partial(store.remove, name="alex"),
        partial(store.name_for_account, account_id="1"),
    ]

    # Act
    for operation in operations:
        with pytest.raises(DamagedTokenFileError):
            operation()

    # Assert
    assert store.path.read_bytes() == before


@pytest.mark.integration
def test_modes_stay_owner_only_across_repeated_updates(tmp_path: Path) -> None:
    """Show that modes stay owner only across repeated updates."""
    # Arrange
    directory = tmp_path / "aoc-data"
    tokens = TokenStore(directory=directory)
    accounts = AccountStore(directory=directory)

    for number in range(3):
        tokens.add(name=f"user{number}", token=f"token-value-{number}")
        accounts.set(
            name=f"user{number}", record={**OCTOCAT, "account_id": f"10{number}"}
        )
        for path in (tokens.path, accounts.path, directory / ".tokens.lock"):
            path.chmod(0o644)
        directory.chmod(0o755)

    tokens.add(name="last", token="token-value-last")

    # Act
    accounts.set(name="last", record={**OCTOCAT, "account_id": "999"})

    # Assert
    assert mode_of(directory) == 0o700
    assert mode_of(tokens.path) == 0o600
    assert tokens.path == accounts.path
    assert mode_of(directory / ".tokens.lock") == 0o600
