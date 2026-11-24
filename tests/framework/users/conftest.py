"""Fixtures for the multi-user support tests.

The generic aocd-state, fake-owner, and loopback-server fixtures live in
``tests/framework/conftest.py`` and are shared with the cache tests.
"""

import hashlib
import json
import sys
from dataclasses import dataclass, field
from typing import TYPE_CHECKING

import pytest
from pytest_bdd import given, parsers, then, when

from framework.users import errors
from framework.users.registry import add_user, get_user

if TYPE_CHECKING:
    from collections.abc import Callable, Mapping
    from pathlib import Path


FULL_TOKEN = "53616c7465645f5f0123456789abcdef"  # made-up value, not a real token


@pytest.fixture
def full_token() -> str:
    """Return a made-up full-length token used to prove it never leaks."""
    return FULL_TOKEN


@pytest.fixture
def error_cases() -> list[tuple[type[errors.UserError], dict[str, object], list[str]]]:
    """Return ``(error class, keyword arguments, required substrings)`` per error."""
    return [
        (
            errors.InvalidUserNameError,
            {"name": "Alex", "reason": "upper case"},
            ["Alex", "upper case", "^[a-z][a-z0-9_-]{0,31}$"],
        ),
        (errors.UserExistsError, {"name": "alex"}, ["alex", "sign_in"]),
        (
            errors.UnknownUserError,
            {"name": "ghost", "known": ["alex", "sam"]},
            ["ghost", "alex", "sam"],
        ),
        (errors.DuplicateTokenError, {"name": "sam", "other": "alex"}, ["sam", "alex"]),
        (
            errors.MissingTokenError,
            {"name": "alex"},
            ["alex", "refresh_token(name='alex')"],
        ),
        (
            errors.ExpiredTokenError,
            {"name": "alex", "token": FULL_TOKEN},
            ["alex", "...cdef", "refresh_token(name='alex')"],
        ),
        (
            errors.AccountNotRecordedError,
            {"name": "alex"},
            ["alex", "check_token(name='alex')"],
        ),
        (
            errors.AccountMismatchError,
            {"name": "alex", "recorded": "github/octocat", "found": "google/sam"},
            ["alex", "github/octocat", "google/sam", "allow_owner_change"],
        ),
        (
            errors.DamagedTokenFileError,
            {"path": "aoc-data/tokens.json"},
            ["aoc-data/tokens.json", "unchanged"],
        ),
        (
            errors.LockTimeoutError,
            {"path": "aoc-data/.tokens.lock", "seconds": 5.0},
            ["aoc-data/.tokens.lock", "5", "Nothing was changed"],
        ),
        (errors.NotInteractiveError, {}, ["interactive terminal"]),
        (errors.NoDisplayError, {}, ["display", "DISPLAY"]),
        (
            errors.LoginTimeoutError,
            {"name": "alex", "seconds": 300.0},
            [
                "alex",
                "300",
                "nothing was stored",
                "refresh_token(name='alex')",
            ],
        ),
        (
            errors.BrowserStartError,
            {"detail": "Firefox exited"},
            ["Firefox exited", "nothing was stored", "plain_firefox_factory"],
        ),
        (
            errors.BrowserClosedError,
            {"name": "alex"},
            [
                "alex",
                "nothing was stored",
                "refresh_token(name='alex')",
            ],
        ),
        (
            errors.VerificationUnavailableError,
            {"name": "alex"},
            ["alex", "nothing was stored"],
        ),
        (
            errors.AccountAlreadyRegisteredError,
            {"name": "sam", "existing": "alex"},
            ["sam", "alex", "nothing was stored"],
        ),
        (
            errors.NameNotDerivableError,
            {"provider": "unknown"},
            ["unknown", "nothing was stored", "github, google, twitter or reddit"],
        ),
        (
            errors.NeedsSignInError,
            {"name": "alex"},
            ["alex", "no verified account", "sign_in()"],
        ),
        (
            errors.NameInUseError,
            {"name": "github-octocat", "holder": "old"},
            [
                "github-octocat",
                "old",
                "no verified account",
                "nothing was stored",
                "remove_user(name='old')",
            ],
        ),
        (
            errors.NoTokenEnteredError,
            {},
            ["No token was entered", "nothing was stored"],
        ),
    ]


class FakeStdin:
    """A stand-in for ``sys.stdin`` that says whether it is a terminal."""

    def __init__(self, *, tty: bool) -> None:
        """Remember whether this input is an interactive terminal."""
        self.tty = tty

    def isatty(self) -> bool:
        """Report whether the input is an interactive terminal."""
        return self.tty


@pytest.fixture
def set_tty(monkeypatch: pytest.MonkeyPatch) -> Callable[[bool], None]:
    """Return a function that makes ``sys.stdin`` a terminal (or not)."""

    def apply(tty: bool) -> None:  # a tiny test helper
        monkeypatch.setattr(sys, "stdin", FakeStdin(tty=tty))

    return apply


@pytest.fixture
def terminal(monkeypatch: pytest.MonkeyPatch) -> None:
    """Make the process look interactive, with a display, as an owner session would."""
    monkeypatch.setattr(sys, "stdin", FakeStdin(tty=True))
    monkeypatch.setenv("DISPLAY", ":99")
    monkeypatch.delenv("WAYLAND_DISPLAY", raising=False)


class FakeDriver:
    """A browser stand-in that records what is done and never opens a window.

    The ``session`` cookie appears after ``polls_before_cookie`` empty polls (never
    when ``token`` is ``None``). ``gone`` makes ``get_cookie`` fail like a closed
    window. Reading every cookie at once is a test failure.
    """

    def __init__(
        self,
        *,
        token: str | None,
        polls_before_cookie: int = 0,
        gone: bool = False,
        quit_error: Exception | None = None,
    ) -> None:
        """Describe the sign-in this browser will show."""
        self.token = token
        self.polls_before_cookie = polls_before_cookie
        self.gone = gone
        self.quit_error = quit_error
        self.visited: list[str] = []
        self.cookie_requests: list[str] = []
        self.quit_calls = 0

    def get(self, url: str) -> None:
        """Record the page being opened."""
        self.visited.append(url)

    def get_cookie(self, name: str) -> dict[str, str] | None:
        """Return the session cookie once the owner has "signed in"."""
        from framework.users.acquire import BrowserGoneError  # noqa: PLC0415

        self.cookie_requests.append(name)
        if self.gone:
            message = "the window was closed"
            raise BrowserGoneError(message)
        signed_in = len(self.cookie_requests) > self.polls_before_cookie
        if self.token is None or not signed_in:
            return None
        return {"name": name, "value": self.token}

    def get_cookies(self) -> list[dict[str, str]]:
        """Fail: reading every cookie would expose cookies other than ``session``."""
        message = "get_cookies() must never be called"
        raise AssertionError(message)

    def quit(self) -> None:
        """Record that the browser was closed."""
        self.quit_calls += 1
        if self.quit_error is not None:
            raise self.quit_error


class FakeDriverFactory:
    """A driver factory that hands out one :class:`FakeDriver` and counts the calls."""

    def __init__(self) -> None:
        """Start with a browser that never signs in."""
        self.driver = FakeDriver(token=None)
        self.calls = 0

    def sign_in(
        self,
        *,
        token: str | None,
        polls_before_cookie: int = 0,
        gone: bool = False,
        quit_error: Exception | None = None,
    ) -> FakeDriver:
        """Prepare the browser the owner will "use" and return it."""
        self.driver = FakeDriver(
            token=token,
            polls_before_cookie=polls_before_cookie,
            gone=gone,
            quit_error=quit_error,
        )
        return self.driver

    def __call__(self) -> FakeDriver:
        """Return the prepared fake browser."""
        self.calls += 1
        return self.driver


@pytest.fixture
def fake_driver_factory() -> FakeDriverFactory:
    """Return a driver factory whose browser the test configures via ``.driver``."""
    return FakeDriverFactory()


class FakeSleep:
    """A ``sleep`` that records the waits and returns at once."""

    def __init__(self) -> None:
        """Start with no waits recorded."""
        self.waits: list[float] = []

    def __call__(self, seconds: float) -> None:
        """Record a wait."""
        self.waits.append(seconds)


@pytest.fixture
def fake_sleep() -> FakeSleep:
    """Return a recording ``sleep`` that never waits."""
    return FakeSleep()


# --- Shared BDD steps and helpers (used by the ``bdd/`` folders under this package) ---


@pytest.fixture
def context() -> dict[str, object]:
    """Return a dictionary for passing results from one BDD step to the next."""
    return {}


@pytest.fixture
def capture(context: dict[str, object]) -> Callable[[Callable[[], object]], None]:
    """Return a function that runs an action and keeps its result or its error."""

    def run(action: Callable[[], object]) -> None:
        try:
            context["result"] = action()
        except Exception as error:  # noqa: BLE001  # the scenario inspects any refusal
            context["error"] = error

    return run


@given("an empty workspace")
def an_empty_workspace(configured_data_dir):
    """Use a clean, configured ``aoc-data`` folder.

    Step parameters carry no type hints: pytest-bdd evaluates annotations, and the
    test-only names live under ``TYPE_CHECKING``.
    """
    return configured_data_dir


@given(parsers.parse('a registered user "{name}" with token "{token}"'))
def a_registered_user_with_token(configured_data_dir, name: str, token: str) -> None:
    """Register a user with a made-up token (no network)."""
    assert configured_data_dir.is_dir()
    add_user(name=name, token=token)


@given(parsers.parse('a registered user "{name}" without a token'))
def a_registered_user_without_token(configured_data_dir, name: str) -> None:
    """Register a user that has no token yet."""
    assert configured_data_dir.is_dir()
    add_user(name=name)


@then(parsers.parse('it fails with a message containing "{text}"'))
def it_fails_with_a_message_containing(context, text: str) -> None:
    """Check the captured refusal mentions ``text``."""
    error = context.get("error")
    assert isinstance(error, Exception), "the action did not fail"
    assert text in str(error)


@then(parsers.parse('the message does not contain "{text}"'))
def the_message_does_not_contain(context, text: str) -> None:
    """Check the captured refusal does not mention ``text``."""
    assert text not in str(context.get("error"))


@given("Advent of Code reports that token as expired")
def advent_of_code_reports_that_token_as_expired(fake_owner_of) -> None:
    """Nothing to do: a token the fake owner lookup does not know is dead."""
    assert fake_owner_of.owners == {}


@when(parsers.parse('an operation for "{name}" is attempted'))
def an_operation_is_attempted(capture, fake_owner_of, name: str) -> None:
    """Build the user's first puzzle, which needs a live token."""
    capture(
        lambda: get_user(name=name, owner_of=fake_owner_of).puzzle(year=2025, day=1)
    )


# --- Small files that stand in for Firefox (used by the browser tests) ---


class FileMaker:
    """Creates the small files that stand in for Firefox."""

    @staticmethod
    def script(path: Path) -> Path:
        """Create an executable shell script (a launcher), like ``/usr/bin/firefox``."""
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(b"#!/bin/sh\nexec true\n")
        path.chmod(0o755)
        return path

    @staticmethod
    def binary(path: Path) -> Path:
        """Create an executable file that starts like a real program (ELF header)."""
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(b"\x7fELF" + b"\x00" * 12)
        path.chmod(0o755)
        return path

    @staticmethod
    def link(path: Path, *, target: Path) -> Path:
        """Create a symbolic link ``path`` pointing at ``target``."""
        path.parent.mkdir(parents=True, exist_ok=True)
        path.symlink_to(target)
        return path


@pytest.fixture
def files() -> FileMaker:
    """Return a helper that creates launcher scripts, binaries, and links."""
    return FileMaker()


# --- Fixtures for the combined account file (feature 004) ---


@dataclass
class LegacyFiles:
    """The two files of feature 001 in a test's data folder."""

    directory: Path
    written: list[str] = field(default_factory=list)

    @property
    def tokens_path(self) -> Path:
        """Where the old token file lives."""
        return self.directory / "tokens.json"

    @property
    def users_path(self) -> Path:
        """Where the old account file lives."""
        return self.directory / "users.json"

    def write(
        self,
        *,
        tokens: Mapping[str, str] | None = None,
        accounts: Mapping[str, Mapping[str, object]] | None = None,
    ) -> LegacyFiles:
        """Write made-up legacy files; a ``None`` argument writes no such file."""
        for path, data in ((self.tokens_path, tokens), (self.users_path, accounts)):
            if data is None:
                continue
            path.write_text(json.dumps(data, indent=2, sort_keys=True) + "\n")
            path.chmod(0o600)
            self.written.append(path.name)
        return self

    def hashes(self) -> dict[str, str]:
        """Return the SHA-256 of each legacy file that exists (never printed)."""
        return {
            path.name: hashlib.sha256(path.read_bytes()).hexdigest()
            for path in (self.tokens_path, self.users_path)
            if path.exists()
        }


@pytest.fixture
def legacy_files(configured_data_dir: Path) -> LegacyFiles:
    """Return a writer for the old token and account files in the data folder."""
    return LegacyFiles(directory=configured_data_dir)


@pytest.fixture
def read_accounts(configured_data_dir: Path) -> Callable[[], dict[str, object]]:
    """Return a function that reads the entries of ``accounts.json`` for assertions."""

    def read() -> dict[str, object]:
        path = configured_data_dir / "accounts.json"
        if not path.exists():
            return {}
        raw = json.loads(path.read_text(encoding="utf-8"))
        assert raw["format"] == 1
        return dict(raw["accounts"])

    return read


class FakePrompt:
    """A scripted stand-in for ``getpass.getpass``; it records prompts, never values."""

    def __init__(self, *, values: list[str]) -> None:
        """Script the values returned by successive calls."""
        self._values = list(values)
        self.prompts: list[str] = []

    def __call__(self, prompt: str = "", stream: object | None = None) -> str:
        """Return the next scripted value; fail the test if none is left."""
        del stream  # accepted only so the signature matches getpass
        self.prompts.append(prompt)
        assert self._values, "the prompt was called more often than scripted"
        return self._values.pop(0)


@pytest.fixture
def fake_prompt() -> Callable[..., FakePrompt]:
    """Return a builder of scripted hidden prompts: ``fake_prompt("value", ...)``."""

    def build(*values: str) -> FakePrompt:
        return FakePrompt(values=list(values))

    return build
