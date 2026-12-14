"""Integration tests: damaged files and held locks stop every operation (FR-006)."""

from __future__ import annotations

# Standard libraries
import subprocess
import sys
from pathlib import Path
from typing import TYPE_CHECKING

# Third-party packages
import pytest

# Local application
from aoc_framework.users import registry
from aoc_framework.users.errors import DamagedTokenFileError, LockTimeoutError
from aoc_framework.users.registry import (
    add_user,
    check_token,
    get_user,
    list_users,
    remove_user,
    replace_token,
)
from aoc_framework.users.store import LockSettings

if TYPE_CHECKING:
    from collections.abc import Callable

    from aoc_framework.users.models import OwnerLookup
    from tests.support.fake_owner import OwnerFake

REPO_ROOT = Path(__file__).resolve().parents[5]
TOKEN = "dddd4444dddd4444"
HOLDER = """
import sys
from pathlib import Path
from aoc_framework.users.store import LockSettings, exclusive_lock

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
        """Return the current time."""
        return self.now

    def sleep(self, seconds: float) -> None:
        """Advance the clock instead of sleeping."""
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
@pytest.mark.parametrize("content", [b"", b"{not json", b"[1]", b'{"alex": 5}'])
def test_a_damaged_file_stops_every_operation_and_is_not_modified(
    configured_data_dir: Path,
    fake_owner_of: OwnerFake,
    content: bytes,
) -> None:
    """Show that a damaged file stops every operation and is not modified."""
    # Arrange
    add_user(name="alex", token=TOKEN)
    fake_owner_of.owners[TOKEN] = "github.octocat.111"
    damaged = configured_data_dir / "accounts.json"
    damaged.write_bytes(content)
    before = {
        path.name: path.read_bytes()
        for path in configured_data_dir.iterdir()
        if path.is_file()
    }

    # Act
    for operation in operations(owner_of=fake_owner_of).values():
        with pytest.raises(DamagedTokenFileError):
            operation()

    # Assert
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
    """Show that a lock held by another process makes writes fail and change nothing."""
    # Arrange
    add_user(name="alex", token=TOKEN)
    before = (configured_data_dir / "accounts.json").read_bytes()
    clock = FakeClock()
    monkeypatch.setattr(
        registry,
        "LOCK_SETTINGS",
        LockSettings(timeout=1.0, poll_interval=0.25, clock=clock, sleep=clock.sleep),
    )
    environment = {"PYTHONPATH": str(REPO_ROOT / "src"), "PATH": ""}

    # Act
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

    # Assert
    assert (configured_data_dir / "accounts.json").read_bytes() == before
    assert clock.now >= 3.0
