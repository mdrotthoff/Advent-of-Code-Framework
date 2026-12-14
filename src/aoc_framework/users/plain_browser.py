"""Sign in with an ordinary Firefox window instead of an automated one (issue #2).

Google refuses to sign in from a browser that is under automation control, so the
default login starts Firefox the way a person would: no automation protocol, no
driver, and a brand-new temporary profile. The owner signs in with any provider; the
tool then reads the Advent of Code ``session`` cookie, and only that cookie, from the
cookie file of the profile it created, and deletes the profile. The owner's own
browser profile is never opened. No browser library is imported here.
"""

from __future__ import annotations

# Standard libraries
import contextlib
import logging
import shutil
import sqlite3
import subprocess
import sys
import tempfile
import time
from collections.abc import Callable
from pathlib import Path
from typing import TYPE_CHECKING

# Third-party packages
# None
# Local application
from aoc_framework.users import browser
from aoc_framework.users.browser import (
    BrowserGoneError,
    Which,
    is_snap_executable,
    summarize_start_failure,
)
from aoc_framework.users.errors import BrowserStartError

if TYPE_CHECKING:
    from collections.abc import Mapping

type Popen = Callable[..., subprocess.Popen[bytes]]

SESSION_COOKIE = "session"
COOKIE_FILE = "cookies.sqlite"
COOKIE_HOSTS = ("adventofcode.com", ".adventofcode.com")
DEFAULT_GRACE_SECONDS = 60.0
TERMINATE_WAIT_SECONDS = 3.0  # how long Firefox gets to close before we ask the owner
START_FAILURE_SECONDS = 2.0  # an exit sooner than this means Firefox never started
START_LOG = "firefox-start.log"  # Firefox's error output, kept inside the profile
CLOSE_POLL_SECONDS = 1.0
SQLITE_TIMEOUT_SECONDS = 0.5
PROFILE_PREFIX = "aoc-firefox-"
SNAPSHOT_PREFIX = "aoc-cookies-"
# One fixed statement: nothing but the value of the session cookie is ever selected.
COOKIE_QUERY = (
    "SELECT value FROM moz_cookies WHERE name = ? "  # noqa: S608  # constant text
    f"AND host IN ({', '.join('?' * len(COOKIE_HOSTS))}) "
    "ORDER BY lastAccessed DESC LIMIT 1"
)

logger = logging.getLogger(__name__)


def read_session_cookie(profile: Path) -> str | None:
    """Read the Advent of Code session cookie from a profile's cookie file.

    Firefox keeps its cookie database locked while it runs (every direct read fails
    with "database is locked", UAT-21), so the files are copied into a private
    scratch folder and the copy is read. The copy includes the write-ahead log, which
    is where a new cookie sits until Firefox shuts down. The profile's own files are
    only read, never written, and the copy is always deleted. Anything that goes wrong
    (no file yet, a copy taken in the middle of a write, a damaged file) means "not
    signed in yet": the caller simply asks again.

    Args:
        profile: The Firefox profile folder created for this sign-in.

    Returns:
        The cookie value, or ``None`` when it is not available (yet).
    """
    source = profile / COOKIE_FILE
    if not source.is_file():
        return None
    # ``mkdtemp`` creates the folder readable by its owner only (mode 0700).
    scratch = Path(tempfile.mkdtemp(prefix=SNAPSHOT_PREFIX))
    try:
        for name in (COOKIE_FILE, f"{COOKIE_FILE}-wal"):
            if (profile / name).is_file():
                shutil.copyfile(profile / name, scratch / name)
        return _query_cookie(database=scratch / COOKIE_FILE)
    except (OSError, sqlite3.Error):
        return None
    finally:
        shutil.rmtree(scratch, ignore_errors=True)


def _query_cookie(database: Path) -> str | None:
    """Run the one fixed cookie query against a snapshot of the database."""
    connection = sqlite3.connect(database, timeout=SQLITE_TIMEOUT_SECONDS)
    try:
        row = connection.execute(
            COOKIE_QUERY, (SESSION_COOKIE, *COOKIE_HOSTS)
        ).fetchone()
    finally:
        connection.close()
    value = None if row is None else row[0]
    return value if isinstance(value, str) and value else None


def build_command(firefox: str, profile: Path, url: str) -> list[str]:
    """Build the Firefox command line: a plain window with a given profile.

    No Marionette, remote-debugging, headless, or preference option is passed, so
    the browser does not announce itself as automated.

    Args:
        firefox: The Firefox program.
        profile: The new, empty profile folder to use.
        url: The page to open.

    Returns:
        The command and its arguments.
    """
    return [firefox, "--no-remote", "--profile", str(profile), url]


def choose_profile_parent(
    firefox: Path,
    home: Path | None = None,
    snap_root: Path | None = None,
    snapd: Path | None = None,
    snap_binary: Path | None = None,
) -> Path | None:
    """Choose the folder that will hold the temporary profile.

    A snap Firefox can only read folders under its own ``common`` folder, so the
    profile goes there; any other Firefox uses the system temporary folder. The
    ``firefox`` on the ``PATH`` of a snap installation is a launcher script outside
    the snap folder, so a script counts as the snap when the snap's own program
    exists (UAT-21: a profile in ``/tmp`` made the confined Firefox exit at once).

    Args:
        firefox: The Firefox program that will be started.
        home: The home folder; defaults to the current user's.
        snap_root: The snap folder; defaults to ``/snap``.
        snapd: The snap launcher; defaults to ``/usr/lib/snapd/snapd``.
        snap_binary: The real snap Firefox; defaults to the standard snap location.

    Returns:
        The parent folder, or ``None`` for the system temporary folder.
    """
    snap = browser.SNAP_FIREFOX_BINARY if snap_binary is None else snap_binary
    is_snap = is_snap_executable(path=firefox, snap_root=snap_root, snapd=snapd) or (
        browser.is_launcher_script(path=firefox) and snap.is_file()
    )
    if not is_snap:
        return None
    base = Path.home() if home is None else home
    return base / "snap" / "firefox" / "common"


class PlainFirefoxSession:
    """An ordinary Firefox window that satisfies :class:`DriverSession`.

    The cookie is read from the cookie file of the temporary profile this session
    created. :meth:`quit` closes the window itself, asks the owner to close it only if
    it stays open, and removes the profile.
    """

    # Initialization
    def __init__(  # noqa: PLR0913  # every collaborator is injectable for tests
        self,
        firefox: str,
        parent: Path | None,
        grace_seconds: float,
        terminate_wait_seconds: float,
        popen: Popen,
        sleep: Callable[[float], None],
        monotonic: Callable[[], float],
        start_failure_seconds: float,
    ) -> None:
        """Remember how to start Firefox; nothing is started yet.

        Args:
            firefox: The Firefox program.
            parent: The folder for the temporary profile, or ``None`` for the system
                temporary folder.
            grace_seconds: How long to wait for the owner to close the window.
            terminate_wait_seconds: How long Firefox gets to close after the request
                to close it, before the owner is asked to close the window.
            popen: Starts the process.
            sleep: Waits while the window closes.
            monotonic: The clock used to tell a failed start from a closed window.
            start_failure_seconds: An exit sooner than this after the start counts as
                a failure to start Firefox.
        """
        self._monotonic = monotonic
        self._start_failure_seconds = start_failure_seconds
        self._started = 0.0
        self._firefox = firefox
        self._parent = parent
        self._grace_seconds = grace_seconds
        self._terminate_wait_seconds = terminate_wait_seconds
        self._popen = popen
        self._sleep = sleep
        self._profile: Path | None = None
        self._process: subprocess.Popen[bytes] | None = None

    # Public methods
    def get(self, url: str) -> None:
        """Create the temporary profile and open ``url`` in a plain Firefox window.

        Raises:
            BrowserStartError: If Firefox could not be started.
        """
        if self._parent is not None:
            self._parent.mkdir(parents=True, exist_ok=True)
        # ``mkdtemp`` creates the folder readable by its owner only (mode 0700).
        profile = Path(tempfile.mkdtemp(prefix=PROFILE_PREFIX, dir=self._parent))
        self._profile = profile
        try:
            # Firefox's error output goes to a file in the (owner-only) profile, so a
            # failure to start can be explained; it is deleted with the profile.
            with (profile / START_LOG).open("wb") as logger:
                self._started = self._monotonic()
                self._process = self._popen(
                    build_command(firefox=self._firefox, profile=profile, url=url),
                    stdin=subprocess.DEVNULL,
                    stdout=subprocess.DEVNULL,
                    stderr=logger,
                )
        except OSError as error:
            shutil.rmtree(profile, ignore_errors=True)
            self._profile = None
            raise BrowserStartError(detail=str(error)) from error

    def get_cookie(self, name: str) -> Mapping[str, object] | None:
        """Return the ``session`` cookie once the owner has signed in.

        Raises:
            BrowserGoneError: If Firefox has exited and there is no cookie.
            BrowserStartError: If Firefox exited right after it was started.
        """
        if name != SESSION_COOKIE or self._profile is None or self._process is None:
            return None
        # Check for exit first, so the read below is the last one after it.
        exited = self._process.poll() is not None
        value = read_session_cookie(profile=self._profile)
        if value is not None:
            return {"name": name, "value": value}
        if exited:
            if self._monotonic() - self._started < self._start_failure_seconds:
                raise BrowserStartError(
                    detail=self._start_failure_detail(
                        process=self._process, profile=self._profile
                    ),
                )
            message = "the Firefox window was closed"
            raise BrowserGoneError(message=message)
        return None

    def quit(self) -> None:
        """Close the window, then delete the temporary profile.

        Firefox is asked to quit; only if it is still running after a few seconds is
        the owner asked to close the window. This never raises: when Firefox is
        still running after the grace period, or the profile cannot be deleted, the
        owner-only folder is kept and its path is printed, because it still holds the
        signed-in session.
        """
        profile, process = self._profile, self._process
        if profile is None or process is None:
            return
        if process.poll() is None:
            # A snap Firefox started from a confined terminal may refuse the signal.
            with contextlib.suppress(OSError):
                process.terminate()
            # Normally Firefox closes within a second; only if it does not is the
            # owner asked to close the window.
            self._wait_for_exit(process=process, seconds=self._terminate_wait_seconds)
            if process.poll() is None:
                sys.stderr.write(
                    "Close the Firefox window to finish; waiting up to "
                    f"{self._grace_seconds:g} seconds.\n"
                )
                self._wait_for_exit(process=process, seconds=self._grace_seconds)
        if process.poll() is None:
            self._report_kept(profile=profile, reason="Firefox is still running")
            return
        try:
            shutil.rmtree(profile)
        except OSError:
            logger.debug("could not delete the temporary profile")
            self._report_kept(profile=profile, reason="it could not be deleted")

    # Private methods
    @staticmethod
    def _last_log_line(profile: Path) -> str:
        """Return the last non-empty line Firefox wrote to its start log."""
        try:
            text = (profile / START_LOG).read_text(errors="replace")
        except OSError:
            return ""
        lines = [line for line in text.splitlines() if line.strip()]
        return lines[-1] if lines else ""

    @staticmethod
    def _report_kept(profile: Path, reason: str) -> None:
        """Say where the kept profile is and that the owner should delete it."""
        sys.stderr.write(
            f"The temporary Firefox profile was kept ({reason}). It holds the "
            "signed-in session and is readable by you only; delete it when Firefox "
            f"is closed: {profile}\n"
        )

    def _start_failure_detail(
        self, process: subprocess.Popen[bytes], profile: Path
    ) -> str:
        """Describe an immediate exit: its status and Firefox's last message."""
        detail = f"Firefox exited right after starting (status {process.poll()})"
        last = self._last_log_line(profile=profile)
        return f"{detail}: {summarize_start_failure(text=last)}" if last else detail

    def _wait_for_exit(self, process: subprocess.Popen[bytes], seconds: float) -> None:
        """Wait up to ``seconds`` for Firefox to exit (counted, not timed)."""
        waited = 0.0
        while process.poll() is None and waited < seconds:
            self._sleep(CLOSE_POLL_SECONDS)
            waited += CLOSE_POLL_SECONDS


def plain_firefox_factory(  # noqa: PLR0913  # every collaborator is injectable for tests
    firefox: Path | None = None,
    profile_parent: Path | None = None,
    grace_seconds: float = DEFAULT_GRACE_SECONDS,
    terminate_wait_seconds: float = TERMINATE_WAIT_SECONDS,
    popen: Popen = subprocess.Popen,
    sleep: Callable[[float], None] = time.sleep,
    which: Which = shutil.which,
    monotonic: Callable[[], float] = time.monotonic,
    start_failure_seconds: float = START_FAILURE_SECONDS,
) -> PlainFirefoxSession:
    """Prepare a plain Firefox sign-in (the default ``driver_factory``).

    Args:
        firefox: The Firefox program; the ``firefox`` on the ``PATH`` when omitted.
        profile_parent: The folder for the temporary profile; chosen automatically
            (inside ``~/snap/firefox/common`` for a snap Firefox) when omitted.
        grace_seconds: How long to wait for the owner to close the window.
        terminate_wait_seconds: How long Firefox gets to close after the request to
            close it, before the owner is asked to close the window.
        popen: Starts the process (replaced by a fake in tests).
        sleep: Waits while the window closes (replaced by a fake in tests).
        which: Finds a program on the ``PATH`` (replaced in tests).
        monotonic: The clock used to tell a failed start from a closed window.
        start_failure_seconds: An exit sooner than this after the start counts as
            a failure to start Firefox (``BrowserStartError``).

    Returns:
        A session that opens Firefox when it is asked to ``get`` the login page.

    Raises:
        BrowserStartError: If no Firefox can be found.
    """
    found = str(firefox) if firefox is not None else which("firefox")
    if found is None:
        message = "Firefox was not found on the PATH"
        raise BrowserStartError(detail=message)
    parent = (
        profile_parent
        if profile_parent is not None
        else _default_parent(firefox=found, which=which)
    )
    return PlainFirefoxSession(
        firefox=found,
        parent=parent,
        grace_seconds=grace_seconds,
        terminate_wait_seconds=terminate_wait_seconds,
        popen=popen,
        sleep=sleep,
        monotonic=monotonic,
        start_failure_seconds=start_failure_seconds,
    )


def _default_parent(firefox: str, which: Which) -> Path | None:
    """Return the profile folder for ``firefox`` (resolved through the ``PATH``)."""
    located = which(firefox) if "/" not in firefox else firefox
    if located is None:
        return None
    return choose_profile_parent(firefox=Path(located))
