"""Fixtures for the plain-browser tests: made-up cookie files and a fake process."""

import sqlite3
import tempfile
from typing import TYPE_CHECKING

import pytest

if TYPE_CHECKING:
    from collections.abc import Callable
    from pathlib import Path


@pytest.fixture(autouse=True)
def isolated_places(
    tmp_path_factory: pytest.TempPathFactory, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Point the home folder and the system temp folder at throwaway folders.

    A test that fails after starting a session never reaches its cleanup. Without
    this, the profile it created would stay in the real ``/tmp`` or
    ``~/snap/firefox/common``.
    """
    base = tmp_path_factory.mktemp("isolated")
    (base / "home").mkdir()
    (base / "system-temp").mkdir()
    monkeypatch.setenv("HOME", str(base / "home"))
    monkeypatch.setattr(tempfile, "tempdir", str(base / "system-temp"))


MADE_UP_SESSION = "5e55105e55105e55"  # made-up value, not a real token
OTHER_VALUE = "0th3r0th3r0th3r0"  # made-up value for a cookie that must stay unread


class CookieDb:
    """Writes a Firefox-shaped ``cookies.sqlite`` holding only made-up cookies."""

    @staticmethod
    def write(
        *, profile: Path, cookies: list[tuple[str, str, str, int]] | None = None
    ) -> Path:
        """Create ``cookies.sqlite`` in ``profile``.

        Args:
            profile: The profile folder (created if missing).
            cookies: ``(name, value, host, lastAccessed)`` rows.

        Returns:
            The path of the database file.
        """
        profile.mkdir(parents=True, exist_ok=True)
        path = profile / "cookies.sqlite"
        with sqlite3.connect(path) as connection:
            connection.execute(
                "CREATE TABLE moz_cookies "
                "(name TEXT, value TEXT, host TEXT, lastAccessed INTEGER)"
            )
            connection.executemany(
                "INSERT INTO moz_cookies VALUES (?, ?, ?, ?)", cookies or []
            )
        connection.close()
        return path


@pytest.fixture
def cookie_db() -> type[CookieDb]:
    """Return the helper that writes made-up cookie files."""
    return CookieDb


class FakeProcess:
    """Stands in for ``subprocess.Popen``: it runs until told to exit."""

    def __init__(
        self,
        *,
        exits_after_polls: int | None = None,
        terminate_error: OSError | None = None,
        exits_on_terminate: bool = False,
        exit_status: int = 0,
    ) -> None:
        """Describe how the process behaves.

        Args:
            exits_after_polls: It reports "exited" from this many ``poll`` calls on
                (``None`` means it keeps running).
            terminate_error: Raised by ``terminate`` (such as a refused signal).
            exits_on_terminate: ``terminate`` makes it exit.
            exit_status: The status it reports once it has exited.
        """
        self.exit_status = exit_status
        self.exits_after_polls = exits_after_polls
        self.terminate_error = terminate_error
        self.exits_on_terminate = exits_on_terminate
        self.polls = 0
        self.terminated = 0
        self.exited = False
        self.on_exit: Callable[[], None] | None = None

    def poll(self) -> int | None:
        """Return ``None`` while running, else an exit status."""
        self.polls += 1
        limit = self.exits_after_polls
        if limit is not None and self.polls > limit:
            self.exit()
        return self.exit_status if self.exited else None

    def exit(self) -> None:
        """Make the process exit (and run the optional exit hook once)."""
        if not self.exited:
            self.exited = True
            if self.on_exit is not None:
                self.on_exit()

    def terminate(self) -> None:
        """Record the request; fail or exit as configured."""
        self.terminated += 1
        if self.terminate_error is not None:
            raise self.terminate_error
        if self.exits_on_terminate:
            self.exit()


class FakePopen:
    """A ``Popen`` replacement that records the command and returns a fake process."""

    def __init__(
        self,
        *,
        process: FakeProcess | None = None,
        error: OSError | None = None,
    ) -> None:
        """Choose the process to hand out, or an error to raise when starting."""
        self.process = process or FakeProcess()
        self.error = error
        self.commands: list[list[str]] = []
        self.on_start: Callable[[list[str]], None] | None = None
        self.options: list[dict[str, object]] = []

    def __call__(self, command: list[str], **options: object) -> FakeProcess:
        """Record the start and return the fake process."""
        self.commands.append(list(command))
        self.options.append(options)
        if self.error is not None:
            raise self.error
        if self.on_start is not None:
            self.on_start(command)
        return self.process


@pytest.fixture
def fake_popen() -> FakePopen:
    """Return a ``Popen`` stand-in whose process the test configures."""
    return FakePopen()


class FakeClock:
    """A ``monotonic`` clock the test moves by hand (or by a step on every read)."""

    def __init__(self, *, step: float = 0.0) -> None:
        """Start at zero; every read then advances the time by ``step`` seconds."""
        self.now = 0.0
        self.step = step

    def __call__(self) -> float:
        """Return the current time, then advance it by the step."""
        current = self.now
        self.now += self.step
        return current


@pytest.fixture
def fake_clock() -> FakeClock:
    """Return a clock that stands still until the test advances it."""
    return FakeClock()
