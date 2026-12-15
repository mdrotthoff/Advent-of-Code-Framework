"""Unit tests: a hanging ``git ls-remote`` does not hang the release-files tool.

A made-up ``git`` script that sleeps, first on the ``PATH``, stands in for git, so the
wait is real but bounded by the limit the test sets through the module constant.
"""

# Standard libraries
import os
import stat
import time
from pathlib import Path

# Third-party packages
import pytest

# Local application
from tools import release_files as rf

SLEEP_SECONDS = 5  # how long the made-up git would run
LIMIT_SECONDS = 0.2  # the limit the test sets
BOUND = 3.0  # the tool must give up well before the made-up git ends


def hanging_git(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """Put a made-up ``git`` that sleeps first on the ``PATH``."""
    folder = tmp_path / "bin"
    folder.mkdir()
    program = folder / "git"
    program.write_text(f"#!/bin/sh\nexec sleep {SLEEP_SECONDS}\n", encoding="utf-8")
    program.chmod(program.stat().st_mode | stat.S_IEXEC)
    monkeypatch.setenv("PATH", f"{folder}{os.pathsep}{os.environ['PATH']}")


@pytest.mark.unit
def test_a_hanging_ls_remote_counts_as_a_tag_that_is_not_listed(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Show that a hanging ls-remote counts as a tag that is not listed."""
    # Arrange
    hanging_git(tmp_path, monkeypatch)
    monkeypatch.setattr(rf, "TIMEOUT", LIMIT_SECONDS)
    started = time.monotonic()

    # Act
    listed = rf.tag_on_remote(repo=tmp_path, remote="origin", tag="v0.0.0")

    # Assert
    assert listed is False
    assert time.monotonic() - started < BOUND
