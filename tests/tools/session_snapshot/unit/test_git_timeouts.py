"""Unit tests: a hanging ``git`` does not hang the session snapshot.

A made-up ``git`` script, first on the ``PATH``, stands in for git. It sleeps, so the
wait is real but bounded by the limits the tests set through the module constants.
"""

# Standard libraries
import os
import stat
import threading
import time
from pathlib import Path
from typing import Any, ClassVar

# Third-party packages
import pytest

# Local application
from tools import session_snapshot as snap

SLEEP_SECONDS = 5  # how long the made-up git would run
LIMIT_SECONDS = 0.2  # the limit the tests set
BOUND = 3.0  # the tool must give up well before the made-up git ends


def fake_git(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, script: str) -> None:
    """Install a ``git`` shell script that runs ``script`` and put it first on PATH."""
    folder = tmp_path / "bin"
    folder.mkdir()
    program = folder / "git"
    program.write_text("#!/bin/sh\n" + script, encoding="utf-8")
    program.chmod(program.stat().st_mode | stat.S_IEXEC)
    monkeypatch.setenv("PATH", f"{folder}{os.pathsep}{os.environ['PATH']}")


@pytest.mark.unit
@pytest.mark.parametrize("check", [True, False], ids=["checked", "unchecked"])
def test_a_hanging_git_command_is_reported_as_timed_out(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, *, check: bool
) -> None:
    """Show that a hanging git command is reported as timed out, checked or not."""
    # Arrange
    fake_git(tmp_path, monkeypatch, f"exec sleep {SLEEP_SECONDS}\n")
    monkeypatch.setattr(snap, "GIT_TIMEOUT", LIMIT_SECONDS)
    started = time.monotonic()

    # Act / Assert
    with pytest.raises(snap.SnapshotError, match="git status timed out"):
        snap.run_git(repo=tmp_path, args=["status"], check=check)
    assert time.monotonic() - started < BOUND


@pytest.mark.unit
def test_a_hanging_git_stream_is_killed_and_reported_as_timed_out(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Show that a hanging git stream is killed and reported as timed out."""
    # Arrange
    fake_git(tmp_path, monkeypatch, f"echo first\nexec sleep {SLEEP_SECONDS}\n")
    monkeypatch.setattr(snap, "STREAM_TIMEOUT", LIMIT_SECONDS)
    started = time.monotonic()

    # Act / Assert
    with (
        pytest.raises(snap.SnapshotError, match="git log timed out"),
        snap.stream_git(repo=tmp_path, args=["log"]) as lines,
    ):
        assert list(lines) == [b"first\n"]
    assert time.monotonic() - started < BOUND


class RecordingTimer(threading.Timer):
    """A timer that remembers every instance, so a test can look at its thread."""

    made: ClassVar[list["RecordingTimer"]] = []

    def __init__(self, *args: Any, **kwargs: Any) -> None:  # noqa: ANN401  # Timer's own signature
        """Start as a plain timer and record this instance."""
        super().__init__(*args, **kwargs)
        self.made.append(self)


@pytest.mark.unit
def test_a_finished_git_stream_leaves_no_timer_thread_alive(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Show that the timer thread of a finished git stream has ended."""
    # Arrange
    fake_git(tmp_path, monkeypatch, "echo done\n")
    monkeypatch.setattr(snap.threading, "Timer", RecordingTimer)
    RecordingTimer.made.clear()

    # Act
    with snap.stream_git(repo=tmp_path, args=["log"]) as lines:
        output = list(lines)

    # Assert
    assert output == [b"done\n"]
    (timer,) = RecordingTimer.made
    assert not timer.is_alive()
