"""Integration tests: a real child process stands in for Firefox (no network)."""

import sys
import time
from typing import TYPE_CHECKING

import pytest

from framework.users.acquire import BrowserGoneError
from framework.users.plain_browser import plain_firefox_factory

if TYPE_CHECKING:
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


def wait_for_cookie(*, session, seconds: float = 20.0):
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
def test_a_real_process_signs_in_and_the_profile_is_removed(tmp_path: Path):
    firefox = make_fake_firefox(directory=tmp_path, signs_in=True)
    session = plain_firefox_factory(
        firefox=firefox,
        profile_parent=tmp_path / "profiles",
        grace_seconds=20.0,
        start_failure_seconds=0.2,
    )

    session.get("https://example.invalid/login")
    cookie = wait_for_cookie(session=session)
    session.quit()

    assert cookie == {"name": "session", "value": SESSION}
    assert list((tmp_path / "profiles").iterdir()) == []


@pytest.mark.integration
def test_a_real_process_that_exits_without_signing_in_is_gone(tmp_path: Path):
    firefox = make_fake_firefox(directory=tmp_path, signs_in=False)
    session = plain_firefox_factory(
        firefox=firefox,
        profile_parent=tmp_path / "profiles",
        grace_seconds=20.0,
        start_failure_seconds=0.2,
    )
    session.get("https://example.invalid/login")

    with pytest.raises(BrowserGoneError):
        wait_for_cookie(session=session)
    session.quit()

    assert list((tmp_path / "profiles").iterdir()) == []
