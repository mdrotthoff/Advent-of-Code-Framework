"""Integration tests: damaged files and held locks stop every operation (FR-006)."""

import subprocess
import sys
from pathlib import Path
from typing import TYPE_CHECKING

import pytest

from framework.users import registry
from framework.users.errors import DamagedTokenFileError, LockTimeoutError
from framework.users.registry import (
    add_user,
    check_token,
    get_user,
    list_users,
    remove_user,
    replace_token,
)
from framework.users.store import LockSettings

if TYPE_CHECKING:
    from collections.abc import Callable

    from framework.users.models import OwnerLookup

REPO_ROOT = Path(__file__).resolve().parents[5]
TOKEN = "dddd4444dddd4444"
# Every operation reads tokens.json; only these also read users.json.
ALL_OPERATIONS = frozenset(
    {
        "add_user",
        "replace_token",
        "remove_user",
        "list_users",
        "get_user",
        "check_token",
    }
)
NEED_ACCOUNTS = frozenset({"remove_user", "list_users", "check_token"})
HOLDER = """
import sys
from pathlib import Path
from framework.users.store import LockSettings, exclusive_lock

with exclusive_lock(path=Path(sys.argv[1]), settings=LockSettings()):
    print("held", flush=True)
    sys.stdin.readline()
"""


class FakeClock:
    """A clock whose ``sleep`` advances time, so a lock wait takes no real time."""

    def __init__(self) -> None:
        """Start at time zero."""
        self.now = 0.0

    def __call__(self) -> float:
        return self.now

    def sleep(self, seconds: float) -> None:
        self.now += seconds


def operations(*, owner_of: OwnerLookup) -> dict[str, Callable[[], object]]:
    """Return every registry operation that reads the stores, ready to call."""
    return {
        "add_user": lambda: add_user(name="sam", token="eeee5555eeee5555"),
        "replace_token": lambda: replace_token(name="alex", token="ffff6666ffff6666"),
        "remove_user": lambda: remove_user(name="alex"),
        "list_users": list_users,
        "get_user": lambda: get_user(name="alex", owner_of=owner_of),
        "check_token": lambda: check_token(name="alex", owner_of=owner_of),
    }


@pytest.mark.integration
@pytest.mark.parametrize("filename", ["tokens.json", "users.json"])
@pytest.mark.parametrize("content", [b"", b"{not json", b"[1]", b'{"alex": 5}'])
def test_a_damaged_file_stops_every_operation_and_is_not_modified(
    configured_data_dir: Path,
    fake_owner_of,
    filename: str,
    content: bytes,
) -> None:
    add_user(name="alex", token=TOKEN)
    fake_owner_of.owners[TOKEN] = "github.octocat.111"
    (configured_data_dir / "users.json").write_bytes(b"{}")
    damaged = configured_data_dir / filename
    damaged.write_bytes(content)
    before = {
        path.name: path.read_bytes()
        for path in configured_data_dir.iterdir()
        if path.is_file()
    }

    stopped = ALL_OPERATIONS if filename == "tokens.json" else NEED_ACCOUNTS
    for name, operation in operations(owner_of=fake_owner_of).items():
        if name in stopped:
            with pytest.raises(DamagedTokenFileError):
                operation()

    after = {
        path.name: path.read_bytes()
        for path in configured_data_dir.iterdir()
        if path.is_file()
    }
    assert after == before


@pytest.mark.integration
def test_a_lock_held_by_another_process_makes_writes_fail_and_change_nothing(
    configured_data_dir: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    add_user(name="alex", token=TOKEN)
    before = (configured_data_dir / "tokens.json").read_bytes()
    clock = FakeClock()
    monkeypatch.setattr(
        registry,
        "LOCK_SETTINGS",
        LockSettings(timeout=1.0, poll_interval=0.25, clock=clock, sleep=clock.sleep),
    )
    environment = {"PYTHONPATH": str(REPO_ROOT / "src"), "PATH": ""}

    with subprocess.Popen(  # noqa: S603  # fixed script run with our own interpreter
        [sys.executable, "-c", HOLDER, str(configured_data_dir / ".tokens.lock")],
        env=environment,
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        text=True,
    ) as holder:
        assert holder.stdout is not None
        assert holder.stdout.readline().strip() == "held"
        try:
            for operation in (
                lambda: add_user(name="sam", token="eeee5555eeee5555"),
                lambda: replace_token(name="alex", token="ffff6666ffff6666"),
                lambda: remove_user(name="alex"),
            ):
                with pytest.raises(LockTimeoutError):
                    operation()
        finally:
            assert holder.stdin is not None
            holder.stdin.write("\n")
            holder.stdin.close()

    assert (configured_data_dir / "tokens.json").read_bytes() == before
    assert clock.now >= 3.0
