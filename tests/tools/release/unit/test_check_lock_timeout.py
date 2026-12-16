"""Unit tests: a hanging ``uv`` does not hang the release tool.

A made-up ``uv`` script that sleeps stands in for the real program, so the wait is
real but bounded: the tool gives up after a short limit set through the module constant.
"""

# Standard libraries
import stat
import time
from pathlib import Path

# Third-party packages
import pytest

# Local application
from tools import release

SLEEP_SECONDS = 5  # how long the made-up uv would run
LIMIT_SECONDS = 0.2  # the limit the test sets
BOUND = 3.0  # the tool must give up well before the made-up uv ends


def hanging_uv(tmp_path: Path) -> str:
    """Write a made-up ``uv`` that sleeps and return its path."""
    program = tmp_path / "uv"
    program.write_text(f"#!/bin/sh\nexec sleep {SLEEP_SECONDS}\n", encoding="utf-8")
    program.chmod(program.stat().st_mode | stat.S_IEXEC)
    return str(program)


@pytest.mark.unit
def test_a_hanging_lock_check_is_reported_as_timed_out(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Show that a hanging lock check is reported as timed out, within the limit."""
    # Arrange
    program = hanging_uv(tmp_path)
    monkeypatch.setattr(release.shutil, "which", lambda *_args, **_kwargs: program)
    monkeypatch.setattr(release, "LOCK_TIMEOUT", LIMIT_SECONDS)
    started = time.monotonic()

    # Act / Assert
    with pytest.raises(release.ReleaseError, match="uv lock --check timed out"):
        release.check_lock(repo=tmp_path)
    assert time.monotonic() - started < BOUND
