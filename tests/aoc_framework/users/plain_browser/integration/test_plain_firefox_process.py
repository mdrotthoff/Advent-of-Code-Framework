"""Integration tests: a real child process stands in for Firefox (no network)."""

from __future__ import annotations

# Standard libraries
import sys
import time
from typing import TYPE_CHECKING

# Third-party packages
import pytest

# Local application
from aoc_framework.users.acquire import BrowserGoneError
from aoc_framework.users.plain_browser import PlainFirefoxSession, plain_firefox_factory

if TYPE_CHECKING:
    from collections.abc import Mapping
    from pathlib import Path

SESSION = "5e55105e55105e55"  # made-up value


FAKE_PROGRAM = """#!@PYTHON@
import sqlite3, sys, time
args = sys.argv[1:]
profile = args[args.index('--profile') + 1]
if @SIGNS_IN@:
    with sqlite3.connect(profile + '/cookies.sqlite') as c:
        c.execute('CREATE TABLE moz_cookies '
                  '(name TEXT, value TEXT, host TEXT, lastAccessed INTEGER)')
        c.execute('INSERT INTO moz_cookies VALUES (?, ?, ?, ?)',
                  ('session', '@COOKIE@', '.adventofcode.com', 1))
    c.close()
time.sleep(1.0)
"""


# Like the real Firefox: the cookie database is in write-ahead-log mode and locked
# exclusively for as long as the program runs, so the cookie is only readable from a
# copy (UAT-21); the program ends only when it is told to stop.
LOCKING_PROGRAM = """#!@PYTHON@
import sqlite3, sys, time
args = sys.argv[1:]
profile = args[args.index('--profile') + 1]
c = sqlite3.connect(profile + '/cookies.sqlite', isolation_level=None)
c.execute('PRAGMA journal_mode=WAL')
c.execute('PRAGMA wal_autocheckpoint=0')
c.execute('PRAGMA locking_mode=EXCLUSIVE')
c.execute('CREATE TABLE moz_cookies '
          '(name TEXT, value TEXT, host TEXT, lastAccessed INTEGER)')
c.execute('INSERT INTO moz_cookies VALUES (?, ?, ?, ?)',
          ('session', '@COOKIE@', '.adventofcode.com', 1))
time.sleep(60)
"""


def make_locking_firefox(*, directory: Path) -> Path:
    """Write the fake program that keeps its cookie database locked."""
    script = directory / "firefox"
    script.write_text(
        LOCKING_PROGRAM.replace("@PYTHON@", sys.executable).replace("@COOKIE@", SESSION)
    )
    script.chmod(0o755)
    return script


def make_fake_firefox(*, directory: Path, signs_in: bool) -> Path:
    """Write the fake program into ``directory`` and return its path."""
    script = directory / "firefox"
    script.write_text(
        FAKE_PROGRAM.replace("@PYTHON@", sys.executable)
        .replace("@SIGNS_IN@", repr(signs_in))
        .replace("@COOKIE@", SESSION)
    )
    script.chmod(0o755)
    return script


def wait_for_cookie(
    *, session: PlainFirefoxSession, seconds: float = 20.0
) -> Mapping[str, object]:
    """Poll like the login flow does, with real (short) waits."""
    deadline = time.monotonic() + seconds
    while time.monotonic() < deadline:
        cookie = session.get_cookie("session")
        if cookie is not None:
            return cookie
        time.sleep(0.05)
    message = "no cookie appeared"
    raise AssertionError(message)


@pytest.mark.integration
def test_a_real_process_signs_in_and_the_profile_is_removed(tmp_path: Path) -> None:
    """Show that a real process signs in and the profile is removed."""
    # Arrange
    firefox = make_fake_firefox(directory=tmp_path, signs_in=True)
    session = plain_firefox_factory(
        firefox=firefox,
        profile_parent=tmp_path / "profiles",
        grace_seconds=20.0,
        start_failure_seconds=0.2,
    )

    session.get("https://example.invalid/login")
    cookie = wait_for_cookie(session=session)

    # Act
    session.quit()

    # Assert
    assert cookie == {"name": "session", "value": SESSION}
    assert list((tmp_path / "profiles").iterdir()) == []


@pytest.mark.integration
def test_a_real_process_that_exits_without_signing_in_is_gone(tmp_path: Path) -> None:
    """Show that a real process that exits without signing in is gone."""
    # Arrange
    firefox = make_fake_firefox(directory=tmp_path, signs_in=False)
    session = plain_firefox_factory(
        firefox=firefox,
        profile_parent=tmp_path / "profiles",
        grace_seconds=20.0,
        start_failure_seconds=0.2,
    )
    session.get("https://example.invalid/login")

    # Act / Assert
    with pytest.raises(BrowserGoneError):
        wait_for_cookie(session=session)
    session.quit()

    assert list((tmp_path / "profiles").iterdir()) == []


@pytest.mark.integration
def test_a_locked_database_is_read_and_the_window_is_closed_by_the_tool(
    tmp_path: Path,
) -> None:
    """Show that a locked database is read and the window is closed by the tool."""
    # Arrange
    firefox = make_locking_firefox(directory=tmp_path)
    session = plain_firefox_factory(
        firefox=firefox, profile_parent=tmp_path / "profiles", grace_seconds=20.0
    )

    session.get("https://example.invalid/login")
    cookie = wait_for_cookie(session=session)
    started = time.monotonic()
    session.quit()  # a plain terminate request ends the fake program

    # Act
    elapsed = time.monotonic() - started

    # Assert
    assert cookie == {"name": "session", "value": SESSION}
    assert elapsed < 10  # far below the 60 s the program would run
    assert list((tmp_path / "profiles").iterdir()) == []
