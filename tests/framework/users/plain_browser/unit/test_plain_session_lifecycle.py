"""Unit tests: starting, reading, and cleaning up the plain Firefox window."""

import stat
from pathlib import Path

import pytest

from framework.users.acquire import BrowserGoneError
from framework.users.errors import BrowserStartError
from framework.users.plain_browser import plain_firefox_factory

SESSION = "5e55105e55105e55"  # made-up value
URL = "https://example.invalid/auth/login"


class Sleeps:
    """A ``sleep`` that records the waits and can run a hook on each call."""

    def __init__(self) -> None:
        """Start with no waits."""
        self.waits: list[float] = []

    def __call__(self, seconds: float) -> None:
        """Record a wait."""
        self.waits.append(seconds)


def start(*, tmp_path: Path, popen, sleep=None, grace: float = 3.0):
    """Create a session on a fake ``firefox`` with its profile under ``tmp_path``."""
    return plain_firefox_factory(
        firefox=Path("firefox"),
        profile_parent=tmp_path,
        grace_seconds=grace,
        popen=popen,
        sleep=sleep or Sleeps(),
    )


@pytest.mark.unit
def test_the_window_is_the_plain_kind(tmp_path: Path, fake_popen):
    session = start(tmp_path=tmp_path, popen=fake_popen)

    assert session.automated is False


@pytest.mark.unit
def test_get_starts_firefox_with_a_new_owner_only_profile(tmp_path: Path, fake_popen):
    session = start(tmp_path=tmp_path, popen=fake_popen)

    session.get(URL)

    (command,) = fake_popen.commands
    assert command[:3] == ["firefox", "--no-remote", "--profile"]
    assert command[-1] == URL
    profile = Path(command[3])
    assert profile.parent == tmp_path
    assert profile.is_dir()
    assert stat.S_IMODE(profile.stat().st_mode) == 0o700


@pytest.mark.unit
def test_each_session_gets_its_own_profile(tmp_path: Path, fake_popen):
    first = start(tmp_path=tmp_path, popen=fake_popen)
    second = start(tmp_path=tmp_path, popen=fake_popen)

    first.get(URL)
    second.get(URL)

    assert fake_popen.commands[0][3] != fake_popen.commands[1][3]


@pytest.mark.unit
def test_the_cookie_is_read_from_the_profile_it_created(
    tmp_path: Path, fake_popen, cookie_db
):
    session = start(tmp_path=tmp_path, popen=fake_popen)
    session.get(URL)
    profile = Path(fake_popen.commands[0][3])
    assert session.get_cookie("session") is None  # not signed in yet
    cookie_db.write(
        profile=profile, cookies=[("session", SESSION, ".adventofcode.com", 1)]
    )

    assert session.get_cookie("session") == {"name": "session", "value": SESSION}


@pytest.mark.unit
def test_a_cookie_in_another_folder_is_never_read(
    tmp_path: Path, fake_popen, cookie_db
):
    session = start(tmp_path=tmp_path / "mine", popen=fake_popen)
    session.get(URL)
    cookie_db.write(
        profile=tmp_path / "elsewhere",
        cookies=[("session", SESSION, ".adventofcode.com", 1)],
    )

    assert session.get_cookie("session") is None


@pytest.mark.unit
def test_only_the_session_cookie_can_be_asked_for(
    tmp_path: Path, fake_popen, cookie_db
):
    session = start(tmp_path=tmp_path, popen=fake_popen)
    session.get(URL)
    profile = Path(fake_popen.commands[0][3])
    cookie_db.write(
        profile=profile, cookies=[("other", SESSION, ".adventofcode.com", 1)]
    )

    assert session.get_cookie("other") is None


@pytest.mark.unit
def test_an_exited_browser_without_a_cookie_is_gone(tmp_path: Path, fake_popen):
    session = start(tmp_path=tmp_path, popen=fake_popen)
    session.get(URL)
    fake_popen.process.exit()

    with pytest.raises(BrowserGoneError):
        session.get_cookie("session")


@pytest.mark.unit
def test_an_exited_browser_that_wrote_the_cookie_still_delivers_it(
    tmp_path: Path, fake_popen, cookie_db
):
    session = start(tmp_path=tmp_path, popen=fake_popen)
    session.get(URL)
    profile = Path(fake_popen.commands[0][3])
    cookie_db.write(
        profile=profile, cookies=[("session", SESSION, ".adventofcode.com", 1)]
    )
    fake_popen.process.exit()

    assert session.get_cookie("session") == {"name": "session", "value": SESSION}


@pytest.mark.unit
def test_a_missing_firefox_is_a_start_error(tmp_path: Path, fake_popen):
    fake_popen.error = FileNotFoundError("no such file: firefox")
    session = start(tmp_path=tmp_path, popen=fake_popen)

    with pytest.raises(BrowserStartError) as caught:
        session.get(URL)

    assert "plain_firefox_factory" in str(caught.value)
    assert list(tmp_path.iterdir()) == []  # the half-made profile is removed


@pytest.mark.unit
def test_no_firefox_on_the_path_is_a_start_error(tmp_path: Path):
    with pytest.raises(BrowserStartError) as caught:
        plain_firefox_factory(which=lambda _name: None, profile_parent=tmp_path)

    assert "not found" in str(caught.value)


@pytest.mark.unit
def test_the_firefox_on_the_path_is_used_by_default(tmp_path: Path, fake_popen):
    session = plain_firefox_factory(
        which=lambda _name: "/usr/bin/firefox",
        profile_parent=tmp_path,
        popen=fake_popen,
        sleep=Sleeps(),
    )

    session.get(URL)

    assert fake_popen.commands[0][0] == "/usr/bin/firefox"


@pytest.mark.unit
def test_quit_removes_the_profile_once_firefox_has_exited(
    tmp_path: Path, fake_popen, capsys: pytest.CaptureFixture[str]
):
    fake_popen.process.exits_on_terminate = True
    session = start(tmp_path=tmp_path, popen=fake_popen)
    session.get(URL)
    profile = Path(fake_popen.commands[0][3])

    session.quit()

    assert not profile.exists()
    assert fake_popen.process.terminated == 1
    assert str(profile) not in capsys.readouterr().err


@pytest.mark.unit
def test_a_refused_terminate_is_ignored_and_the_owner_is_asked_to_close_the_window(
    tmp_path: Path, fake_popen, capsys: pytest.CaptureFixture[str]
):
    process = fake_popen.process
    process.terminate_error = PermissionError("AppArmor refused the signal")
    process.exits_after_polls = 2
    sleeps = Sleeps()
    session = start(tmp_path=tmp_path, popen=fake_popen, sleep=sleeps)
    session.get(URL)
    profile = Path(fake_popen.commands[0][3])

    session.quit()

    assert "close the firefox window" in capsys.readouterr().err.lower()
    assert sleeps.waits  # it waited for the owner
    assert not profile.exists()  # and deleted the profile once Firefox had exited


@pytest.mark.unit
def test_the_wait_is_bounded_and_the_profile_is_kept_owner_only(
    tmp_path: Path, fake_popen, capsys: pytest.CaptureFixture[str]
):
    sleeps = Sleeps()
    session = start(tmp_path=tmp_path, popen=fake_popen, sleep=sleeps, grace=3.0)
    session.get(URL)
    profile = Path(fake_popen.commands[0][3])

    session.quit()  # Firefox never exits

    assert sum(sleeps.waits) == pytest.approx(3.0)
    assert profile.is_dir()
    assert stat.S_IMODE(profile.stat().st_mode) == 0o700
    assert str(profile) in capsys.readouterr().err


@pytest.mark.unit
def test_quit_without_get_does_nothing(tmp_path: Path, fake_popen):
    session = start(tmp_path=tmp_path, popen=fake_popen)

    session.quit()

    assert fake_popen.process.terminated == 0
    assert list(tmp_path.iterdir()) == []


@pytest.mark.unit
def test_a_profile_that_cannot_be_deleted_is_reported_not_raised(
    tmp_path: Path, fake_popen, monkeypatch: pytest.MonkeyPatch, capsys
):
    fake_popen.process.exits_on_terminate = True
    session = start(tmp_path=tmp_path, popen=fake_popen)
    session.get(URL)
    profile = Path(fake_popen.commands[0][3])

    def refuse(*_args: object, **_kwargs: object) -> None:
        message = "busy"
        raise OSError(message)

    monkeypatch.setattr("framework.users.plain_browser.shutil.rmtree", refuse)

    session.quit()

    assert str(profile) in capsys.readouterr().err


@pytest.mark.unit
def test_quit_after_firefox_already_exited_just_deletes_the_profile(
    tmp_path: Path, fake_popen
):
    session = start(tmp_path=tmp_path, popen=fake_popen)
    session.get(URL)
    profile = Path(fake_popen.commands[0][3])
    fake_popen.process.exit()

    session.quit()

    assert fake_popen.process.terminated == 0
    assert not profile.exists()


@pytest.mark.unit
def test_an_explicit_firefox_name_is_looked_up_for_the_profile_folder(
    tmp_path: Path, fake_popen, monkeypatch: pytest.MonkeyPatch
):
    monkeypatch.setattr("tempfile.tempdir", str(tmp_path))
    # No snap Firefox here, whatever this machine has installed.
    monkeypatch.setattr(
        "framework.users.browser.SNAP_FIREFOX_BINARY", tmp_path / "no-snap"
    )
    looked_up: list[str] = []

    def which(name: str) -> str | None:
        looked_up.append(name)
        return "/usr/bin/firefox"

    session = plain_firefox_factory(
        firefox=Path("firefox"), which=which, popen=fake_popen, sleep=Sleeps()
    )
    session.get(URL)

    assert looked_up == ["firefox"]
    assert Path(fake_popen.commands[0][3]).parent == tmp_path


@pytest.mark.unit
def test_a_firefox_that_is_not_on_the_path_still_gets_a_temporary_profile(
    tmp_path: Path, fake_popen, monkeypatch: pytest.MonkeyPatch
):
    monkeypatch.setattr("tempfile.tempdir", str(tmp_path))

    session = plain_firefox_factory(
        firefox=Path("firefox"),
        which=lambda _name: None,
        popen=fake_popen,
        sleep=Sleeps(),
    )
    session.get(URL)

    assert Path(fake_popen.commands[0][3]).parent == tmp_path


@pytest.mark.unit
def test_the_profile_parent_is_created_when_missing(tmp_path: Path, fake_popen):
    session = start(tmp_path=tmp_path / "deep" / "common", popen=fake_popen)

    session.get(URL)

    assert (tmp_path / "deep" / "common").is_dir()


@pytest.mark.unit
def test_a_launcher_script_on_the_path_puts_the_profile_in_the_snap_folder(
    tmp_path: Path, fake_popen, files, monkeypatch: pytest.MonkeyPatch
):
    launcher = files.script(tmp_path / "usr" / "bin" / "firefox")
    snap_binary = files.binary(tmp_path / "snap" / "firefox" / "current" / "firefox")
    monkeypatch.setattr("framework.users.browser.SNAP_FIREFOX_BINARY", snap_binary)
    monkeypatch.setattr(Path, "home", lambda: tmp_path / "home")

    session = plain_firefox_factory(
        which=lambda _name: str(launcher), popen=fake_popen, sleep=Sleeps()
    )
    session.get(URL)

    profile = Path(fake_popen.commands[0][3])
    assert profile.parent == tmp_path / "home" / "snap" / "firefox" / "common"
