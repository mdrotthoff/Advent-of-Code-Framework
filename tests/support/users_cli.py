"""Fakes for the interactive sign-in: terminal, driver, sleep and prompt."""

from __future__ import annotations

# Standard libraries
import sys
from typing import TYPE_CHECKING, Any

# Third-party packages
import pytest

# Local application
# None

if TYPE_CHECKING:
    from collections.abc import Callable


__all__ = [
    "capture",
    "context",
    "fake_driver_factory",
    "fake_prompt",
    "fake_sleep",
    "set_tty",
    "terminal",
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
        from aoc_framework.users.acquire import BrowserGoneError  # noqa: PLC0415  # imported when the stand-in runs

        self.cookie_requests.append(name)
        if self.gone:
            message = "the window was closed"
            raise BrowserGoneError(message=message)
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


@pytest.fixture
def context() -> dict[str, Any]:
    """Return a dictionary for passing results from one BDD step to the next.

    The values differ per scenario (results, errors, paths, captured output), so the
    steps that read them rely on the value types they put there.
    """
    return {}


@pytest.fixture
def capture(context: dict[str, Any]) -> Callable[[Callable[[], object]], None]:
    """Return a function that runs an action and keeps its result or its error."""

    def run(action: Callable[[], object]) -> None:
        try:
            context["result"] = action()
        except Exception as error:  # noqa: BLE001  # the scenario inspects any refusal
            context["error"] = error

    return run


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
