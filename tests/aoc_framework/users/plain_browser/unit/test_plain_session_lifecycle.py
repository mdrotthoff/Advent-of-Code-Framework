"""Unit tests: starting, reading, and cleaning up the plain Firefox window."""

from __future__ import annotations

# Standard libraries
import stat
import subprocess
from pathlib import Path
from typing import TYPE_CHECKING

# Third-party packages
import pytest

# Local application
from aoc_framework.users.acquire import BrowserGoneError
from aoc_framework.users.errors import BrowserStartError
from aoc_framework.users.plain_browser import PlainFirefoxSession, plain_firefox_factory

if TYPE_CHECKING:
    from collections.abc import Callable

    from tests.support.file_maker import FileMaker
    from tests.support.plain_browser import CookieDb, FakeClock, FakePopen

SESSION = "5e55105e55105e55"  # made-up value
URL = "https://example.invalid/auth/login"


def write_log(text: str) -> Callable[[list[str]], None]:
    """Return a start hook that writes ``text`` to the profile's start log."""

    def hook(command: list[str]) -> None:
        profile = Path(command[command.index("--profile") + 1])
        (profile / "firefox-start.log").write_text(text)

    return hook


def remove_log(command: list[str]) -> None:
    """Start hook: make sure the start log does not exist."""
    profile = Path(command[command.index("--profile") + 1])
    (profile / "firefox-start.log").unlink(missing_ok=True)


class Sleeps:
    """A ``sleep`` that records the waits and can run a hook on each call."""

    def __init__(self) -> None:
        """Start with no waits."""
        self.waits: list[float] = []

    def __call__(self, seconds: float) -> None:
        """Record a wait."""
        self.waits.append(seconds)


def start(  # noqa: PLR0913  # a test helper that exposes every knob
    *,
    tmp_path: Path,
    popen: FakePopen,
    sleep: Sleeps | None = None,
    grace: float = 3.0,
    clock: FakeClockAt | FakeClock | None = None,
    quick: float = 1.0,
) -> PlainFirefoxSession:
    """Create a session on a fake ``firefox`` with its profile under ``tmp_path``."""
    return plain_firefox_factory(
        firefox=Path("firefox"),
        profile_parent=tmp_path,
        grace_seconds=grace,
        terminate_wait_seconds=quick,
        popen=popen,  # pyrefly: ignore[bad-argument-type]  # FakePopen stands in for subprocess.Popen
        sleep=sleep or Sleeps(),
        monotonic=clock or FakeClockAt(10.0),
    )


class FakeClockAt:
    """A clock that always reports the same time (a long time after the start)."""

    def __init__(self, now: float) -> None:
        """Remember the time to report."""
        self.now = now

    def __call__(self) -> float:
        """Return the fixed time."""
        return self.now


@pytest.mark.unit
def test_get_starts_firefox_with_a_new_owner_only_profile(
    tmp_path: Path, fake_popen: FakePopen
) -> None:
    """Show that get starts firefox with a new owner only profile."""
    # Arrange
    session = start(tmp_path=tmp_path, popen=fake_popen)

    # Act
    session.get(URL)

    # Assert
    (command,) = fake_popen.commands
    assert command[:3] == ["firefox", "--no-remote", "--profile"]
    assert command[-1] == URL
    profile = Path(command[3])
    assert profile.parent == tmp_path
    assert profile.is_dir()
    assert stat.S_IMODE(profile.stat().st_mode) == 0o700


@pytest.mark.unit
def test_each_session_gets_its_own_profile(
    tmp_path: Path, fake_popen: FakePopen
) -> None:
    """Show that each session gets its own profile."""
    # Arrange
    first = start(tmp_path=tmp_path, popen=fake_popen)
    second = start(tmp_path=tmp_path, popen=fake_popen)

    first.get(URL)

    # Act
    second.get(URL)

    # Assert
    assert fake_popen.commands[0][3] != fake_popen.commands[1][3]


@pytest.mark.unit
def test_the_cookie_is_read_from_the_profile_it_created(
    tmp_path: Path, fake_popen: FakePopen, cookie_db: type[CookieDb]
) -> None:
    """Show that the cookie is read from the profile it created."""
    # Arrange
    session = start(tmp_path=tmp_path, popen=fake_popen)
    session.get(URL)
    profile = Path(fake_popen.commands[0][3])

    # Act / Assert
    assert session.get_cookie("session") is None  # not signed in yet
    cookie_db.write(
        profile=profile, cookies=[("session", SESSION, ".adventofcode.com", 1)]
    )

    assert session.get_cookie("session") == {"name": "session", "value": SESSION}


@pytest.mark.unit
def test_a_cookie_in_another_folder_is_never_read(
    tmp_path: Path, fake_popen: FakePopen, cookie_db: type[CookieDb]
) -> None:
    """Show that a cookie in another folder is never read."""
    # Arrange
    session = start(tmp_path=tmp_path / "mine", popen=fake_popen)
    session.get(URL)
    cookie_db.write(
        profile=tmp_path / "elsewhere",
        cookies=[("session", SESSION, ".adventofcode.com", 1)],
    )

    # Act / Assert
    assert session.get_cookie("session") is None


@pytest.mark.unit
def test_only_the_session_cookie_can_be_asked_for(
    tmp_path: Path, fake_popen: FakePopen, cookie_db: type[CookieDb]
) -> None:
    """Show that only the session cookie can be asked for."""
    # Arrange
    session = start(tmp_path=tmp_path, popen=fake_popen)
    session.get(URL)
    profile = Path(fake_popen.commands[0][3])
    cookie_db.write(
        profile=profile, cookies=[("other", SESSION, ".adventofcode.com", 1)]
    )

    # Act / Assert
    assert session.get_cookie("other") is None


@pytest.mark.unit
def test_an_exited_browser_without_a_cookie_is_gone(
    tmp_path: Path, fake_popen: FakePopen, monotonic_clock: FakeClock
) -> None:
    """Show that an exited browser without a cookie is gone."""
    # Arrange
    session = start(tmp_path=tmp_path, popen=fake_popen, clock=monotonic_clock)
    session.get(URL)
    monotonic_clock.now = 10.0  # the window was open for a while, then closed
    fake_popen.process.exit()

    # Act / Assert
    with pytest.raises(BrowserGoneError):
        session.get_cookie("session")


@pytest.mark.unit
def test_an_exited_browser_that_wrote_the_cookie_still_delivers_it(
    tmp_path: Path, fake_popen: FakePopen, cookie_db: type[CookieDb]
) -> None:
    """Show that an exited browser that wrote the cookie still delivers it."""
    # Arrange
    session = start(tmp_path=tmp_path, popen=fake_popen)
    session.get(URL)
    profile = Path(fake_popen.commands[0][3])
    cookie_db.write(
        profile=profile, cookies=[("session", SESSION, ".adventofcode.com", 1)]
    )

    # Act
    fake_popen.process.exit()

    # Assert
    assert session.get_cookie("session") == {"name": "session", "value": SESSION}


@pytest.mark.unit
def test_a_missing_firefox_is_a_start_error(
    tmp_path: Path, fake_popen: FakePopen
) -> None:
    """Show that a missing firefox is a start error."""
    # Arrange
    fake_popen.error = FileNotFoundError("no such file: firefox")
    session = start(tmp_path=tmp_path, popen=fake_popen)

    # Act / Assert
    with pytest.raises(BrowserStartError) as caught:
        session.get(URL)

    assert "plain_firefox_factory" in str(caught.value)
    assert list(tmp_path.iterdir()) == []  # the half-made profile is removed


@pytest.mark.unit
def test_no_firefox_on_the_path_is_a_start_error(tmp_path: Path) -> None:
    """Show that no firefox on the path is a start error."""
    # Act / Assert
    with pytest.raises(BrowserStartError) as caught:
        plain_firefox_factory(which=lambda _name: None, profile_parent=tmp_path)

    assert "not found" in str(caught.value)


@pytest.mark.unit
def test_the_firefox_on_the_path_is_used_by_default(
    tmp_path: Path, fake_popen: FakePopen
) -> None:
    """Show that the firefox on the path is used by default."""
    # Arrange
    session = plain_firefox_factory(
        which=lambda _name: "/usr/bin/firefox",
        profile_parent=tmp_path,
        popen=fake_popen,  # pyrefly: ignore[bad-argument-type]  # FakePopen stands in for subprocess.Popen
        sleep=Sleeps(),
    )

    # Act
    session.get(URL)

    # Assert
    assert fake_popen.commands[0][0] == "/usr/bin/firefox"


@pytest.mark.unit
def test_quit_removes_the_profile_once_firefox_has_exited(
    tmp_path: Path, fake_popen: FakePopen, capsys: pytest.CaptureFixture[str]
) -> None:
    """Show that quit removes the profile once firefox has exited."""
    # Arrange
    fake_popen.process.exits_on_terminate = True
    session = start(tmp_path=tmp_path, popen=fake_popen)
    session.get(URL)
    profile = Path(fake_popen.commands[0][3])

    # Act
    session.quit()

    # Assert
    assert not profile.exists()
    assert fake_popen.process.terminated == 1
    assert str(profile) not in capsys.readouterr().err


@pytest.mark.unit
def test_a_refused_terminate_is_ignored_and_the_owner_is_asked_to_close_the_window(
    tmp_path: Path, fake_popen: FakePopen, capsys: pytest.CaptureFixture[str]
) -> None:
    """Show that a refused terminate is ignored and the owner closes the window."""
    # Arrange
    process = fake_popen.process
    process.terminate_error = PermissionError("AppArmor refused the signal")
    process.exits_after_polls = 6  # outlasts the quick wait
    sleeps = Sleeps()
    session = start(tmp_path=tmp_path, popen=fake_popen, sleep=sleeps)
    session.get(URL)
    profile = Path(fake_popen.commands[0][3])

    # Act
    session.quit()

    # Assert
    assert "close the firefox window" in capsys.readouterr().err.lower()
    assert sleeps.waits  # it waited for the owner
    assert not profile.exists()  # and deleted the profile once Firefox had exited


@pytest.mark.unit
def test_the_wait_is_bounded_and_the_profile_is_kept_owner_only(
    tmp_path: Path, fake_popen: FakePopen, capsys: pytest.CaptureFixture[str]
) -> None:
    """Show that the wait is bounded and the profile is kept owner only."""
    # Arrange
    sleeps = Sleeps()
    session = start(tmp_path=tmp_path, popen=fake_popen, sleep=sleeps, grace=3.0)
    session.get(URL)
    profile = Path(fake_popen.commands[0][3])

    # Act
    session.quit()  # Firefox never exits

    # Assert
    assert sum(sleeps.waits) == pytest.approx(1.0 + 3.0)  # quick wait + grace
    assert profile.is_dir()
    assert stat.S_IMODE(profile.stat().st_mode) == 0o700
    assert str(profile) in capsys.readouterr().err


@pytest.mark.unit
def test_quit_without_get_does_nothing(tmp_path: Path, fake_popen: FakePopen) -> None:
    """Show that quit without get does nothing."""
    # Arrange
    session = start(tmp_path=tmp_path, popen=fake_popen)

    # Act
    session.quit()

    # Assert
    assert fake_popen.process.terminated == 0
    assert list(tmp_path.iterdir()) == []


@pytest.mark.unit
def test_a_profile_that_cannot_be_deleted_is_reported_not_raised(
    tmp_path: Path,
    fake_popen: FakePopen,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    """Show that a profile that cannot be deleted is reported not raised."""
    # Arrange
    fake_popen.process.exits_on_terminate = True
    session = start(tmp_path=tmp_path, popen=fake_popen)
    session.get(URL)
    profile = Path(fake_popen.commands[0][3])

    def refuse(*_args: object, **_kwargs: object) -> None:
        message = "busy"
        raise OSError(message)

    monkeypatch.setattr("aoc_framework.users.plain_browser.shutil.rmtree", refuse)

    # Act
    session.quit()

    # Assert
    assert str(profile) in capsys.readouterr().err


@pytest.mark.unit
def test_quit_after_firefox_already_exited_just_deletes_the_profile(
    tmp_path: Path, fake_popen: FakePopen
) -> None:
    """Show that quit after firefox already exited just deletes the profile."""
    # Arrange
    session = start(tmp_path=tmp_path, popen=fake_popen)
    session.get(URL)
    profile = Path(fake_popen.commands[0][3])
    fake_popen.process.exit()

    # Act
    session.quit()

    # Assert
    assert fake_popen.process.terminated == 0
    assert not profile.exists()


@pytest.mark.unit
def test_an_explicit_firefox_name_is_looked_up_for_the_profile_folder(
    tmp_path: Path, fake_popen: FakePopen, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Show that an explicit firefox name is looked up for the profile folder."""
    # Arrange
    monkeypatch.setattr("tempfile.tempdir", str(tmp_path))
    # No snap Firefox here, whatever this machine has installed.
    monkeypatch.setattr(
        "aoc_framework.users.browser.SNAP_FIREFOX_BINARY", tmp_path / "no-snap"
    )
    looked_up: list[str] = []

    def which(name: str) -> str | None:
        looked_up.append(name)
        return "/usr/bin/firefox"

    session = plain_firefox_factory(
        firefox=Path("firefox"),
        which=which,
        popen=fake_popen,  # pyrefly: ignore[bad-argument-type]  # FakePopen stands in for subprocess.Popen
        sleep=Sleeps(),
    )

    # Act
    session.get(URL)

    # Assert
    assert looked_up == ["firefox"]
    assert Path(fake_popen.commands[0][3]).parent == tmp_path


@pytest.mark.unit
def test_a_firefox_that_is_not_on_the_path_still_gets_a_temporary_profile(
    tmp_path: Path, fake_popen: FakePopen, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Show that a firefox that is not on the path still gets a temporary profile."""
    # Arrange
    monkeypatch.setattr("tempfile.tempdir", str(tmp_path))

    session = plain_firefox_factory(
        firefox=Path("firefox"),
        which=lambda _name: None,
        popen=fake_popen,  # pyrefly: ignore[bad-argument-type]  # FakePopen stands in for subprocess.Popen
        sleep=Sleeps(),
    )

    # Act
    session.get(URL)

    # Assert
    assert Path(fake_popen.commands[0][3]).parent == tmp_path


@pytest.mark.unit
def test_the_profile_parent_is_created_when_missing(
    tmp_path: Path, fake_popen: FakePopen
) -> None:
    """Show that the profile parent is created when missing."""
    # Arrange
    session = start(tmp_path=tmp_path / "deep" / "common", popen=fake_popen)

    # Act
    session.get(URL)

    # Assert
    assert (tmp_path / "deep" / "common").is_dir()


@pytest.mark.unit
def test_a_launcher_script_on_the_path_puts_the_profile_in_the_snap_folder(
    tmp_path: Path,
    fake_popen: FakePopen,
    files: FileMaker,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Show that a launcher script on the path puts the profile in the snap folder."""
    # Arrange
    launcher = files.script(tmp_path / "usr" / "bin" / "firefox")
    snap_binary = files.binary(tmp_path / "snap" / "firefox" / "current" / "firefox")
    monkeypatch.setattr("aoc_framework.users.browser.SNAP_FIREFOX_BINARY", snap_binary)
    monkeypatch.setattr(Path, "home", lambda: tmp_path / "home")

    session = plain_firefox_factory(
        which=lambda _name: str(launcher),
        popen=fake_popen,  # pyrefly: ignore[bad-argument-type]  # FakePopen stands in for subprocess.Popen
        sleep=Sleeps(),
    )

    # Act
    session.get(URL)

    # Assert
    profile = Path(fake_popen.commands[0][3])
    assert profile.parent == tmp_path / "home" / "snap" / "firefox" / "common"


@pytest.mark.unit
def test_firefox_exiting_at_once_is_a_start_failure_with_its_last_message(
    tmp_path: Path, fake_popen: FakePopen, monotonic_clock: FakeClock
) -> None:
    """Show that firefox exiting at once is a start failure with its last message."""
    # Arrange
    session = start(tmp_path=tmp_path, popen=fake_popen, clock=monotonic_clock)
    fake_popen.on_start = write_log(
        "first line\n\nCannot open the profile folder: permission denied\n\n"
    )
    fake_popen.process.exit_status = 3
    session.get(URL)
    monotonic_clock.now = 0.5
    fake_popen.process.exit()

    # Act / Assert
    with pytest.raises(BrowserStartError) as caught:
        session.get_cookie("session")

    message = str(caught.value)
    assert "exited right after starting" in message
    assert "status 3" in message
    assert "Cannot open the profile folder: permission denied" in message
    assert "first line" not in message


@pytest.mark.unit
def test_a_start_failure_without_any_log_text_gives_the_status_only(
    tmp_path: Path, fake_popen: FakePopen, monotonic_clock: FakeClock
) -> None:
    """Show that a start failure without any log text gives the status only."""
    # Arrange
    session = start(tmp_path=tmp_path, popen=fake_popen, clock=monotonic_clock)
    session.get(URL)
    fake_popen.process.exit()

    # Act / Assert
    with pytest.raises(BrowserStartError) as caught:
        session.get_cookie("session")

    assert "status 0" in str(caught.value)
    assert "exited right after starting (status 0):" not in str(caught.value)


@pytest.mark.unit
def test_a_missing_log_file_is_not_an_error(
    tmp_path: Path, fake_popen: FakePopen, monotonic_clock: FakeClock
) -> None:
    """Show that a missing log file is not an error."""
    # Arrange
    session = start(tmp_path=tmp_path, popen=fake_popen, clock=monotonic_clock)
    fake_popen.on_start = remove_log
    session.get(URL)
    fake_popen.process.exit()

    # Act / Assert
    with pytest.raises(BrowserStartError):
        session.get_cookie("session")


@pytest.mark.unit
def test_the_start_log_is_given_to_firefox_and_deleted_with_the_profile(
    tmp_path: Path, fake_popen: FakePopen, monotonic_clock: FakeClock
) -> None:
    """Show that the start log is given to firefox and deleted with the profile."""
    # Arrange
    fake_popen.process.exits_on_terminate = True
    session = start(tmp_path=tmp_path, popen=fake_popen, clock=monotonic_clock)

    # Act
    session.get(URL)

    # Assert
    profile = Path(fake_popen.commands[0][3])
    assert (profile / "firefox-start.log").is_file()
    assert fake_popen.options[0]["stderr"] != subprocess.DEVNULL
    session.quit()
    assert not profile.exists()


@pytest.mark.unit
def test_an_exit_just_inside_the_start_window_counts_as_a_start_failure(
    tmp_path: Path, fake_popen: FakePopen, monotonic_clock: FakeClock
) -> None:
    """Show that an exit just inside the start window counts as a start failure."""
    # Arrange
    session = plain_firefox_factory(
        firefox=Path("firefox"),
        profile_parent=tmp_path,
        popen=fake_popen,  # pyrefly: ignore[bad-argument-type]  # FakePopen stands in for subprocess.Popen
        sleep=Sleeps(),
        monotonic=monotonic_clock,
        start_failure_seconds=2.0,
    )
    session.get(URL)
    monotonic_clock.now = 1.9
    fake_popen.process.exit()

    # Act / Assert
    with pytest.raises(BrowserStartError):
        session.get_cookie("session")


@pytest.mark.unit
def test_an_exit_at_the_start_window_limit_is_a_closed_window(
    tmp_path: Path, fake_popen: FakePopen, monotonic_clock: FakeClock
) -> None:
    """Show that an exit at the start window limit is a closed window."""
    # Arrange
    session = plain_firefox_factory(
        firefox=Path("firefox"),
        profile_parent=tmp_path,
        popen=fake_popen,  # pyrefly: ignore[bad-argument-type]  # FakePopen stands in for subprocess.Popen
        sleep=Sleeps(),
        monotonic=monotonic_clock,
        start_failure_seconds=2.0,
    )
    session.get(URL)
    monotonic_clock.now = 2.0
    fake_popen.process.exit()

    # Act / Assert
    with pytest.raises(BrowserGoneError):
        session.get_cookie("session")


@pytest.mark.unit
def test_a_terminate_that_works_closes_the_window_without_asking_the_owner(
    tmp_path: Path, fake_popen: FakePopen, capsys: pytest.CaptureFixture[str]
) -> None:
    """Show that a terminate that works closes the window without asking the owner."""
    # Arrange
    fake_popen.process.exits_on_terminate = True
    sleeps = Sleeps()
    session = start(tmp_path=tmp_path, popen=fake_popen, sleep=sleeps)
    session.get(URL)

    # Act
    session.quit()

    # Assert
    assert capsys.readouterr().err == ""
    assert sleeps.waits == []


@pytest.mark.unit
def test_firefox_that_exits_during_the_quick_wait_is_not_a_reason_to_ask(
    tmp_path: Path, fake_popen: FakePopen, capsys: pytest.CaptureFixture[str]
) -> None:
    """Show that firefox that exits during the quick wait is not a reason to ask."""
    # terminate was refused, yet Firefox closes within the quick wait on its own

    # Arrange
    fake_popen.process.terminate_error = PermissionError("refused")
    fake_popen.process.exits_after_polls = 2
    session = start(tmp_path=tmp_path, popen=fake_popen, quick=3.0)
    session.get(URL)

    # Act
    session.quit()

    # Assert
    assert capsys.readouterr().err == ""


@pytest.mark.unit
def test_the_owner_is_asked_only_after_the_quick_wait_fails(
    tmp_path: Path, fake_popen: FakePopen, capsys: pytest.CaptureFixture[str]
) -> None:
    """Show that the owner is asked only after the quick wait fails."""
    # Arrange
    fake_popen.process.terminate_error = PermissionError("refused")
    fake_popen.process.exits_after_polls = 5  # exits during the long wait
    sleeps = Sleeps()
    session = start(tmp_path=tmp_path, popen=fake_popen, sleep=sleeps, quick=1.0)
    session.get(URL)

    # Act
    session.quit()

    # Assert
    assert "close the firefox window" in capsys.readouterr().err.lower()
    assert len(sleeps.waits) > 1  # it went on waiting after asking
