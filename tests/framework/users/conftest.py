"""Shared fixtures for the multi-user support tests.

The ``aocd_state`` fixture keeps every test independent of aocd's process-wide
state, so the tests are safe under pytest-xdist and in random order.
"""

import logging
import os
import re
import sys
import types
from typing import TYPE_CHECKING

import pytest
import urllib3
from aocd.exceptions import DeadTokenError
from pytest_bdd import given, parsers, then, when
from werkzeug.wrappers import Response

from framework.users import errors
from framework.users.paths import configure_aocd
from framework.users.redaction import TOKEN_FILTER
from framework.users.registry import add_user, get_user

if TYPE_CHECKING:
    from collections.abc import Callable, Iterator
    from pathlib import Path

    from pytest_httpserver import HTTPServer
    from werkzeug.wrappers import Request

AOCD_ENV_VARS = ("AOCD_DIR", "AOCD_CONFIG_DIR")
AOCD_MODULE_CONSTANTS = {
    "aocd.models": ("AOCD_DATA_DIR", "AOCD_CONFIG_DIR"),
    "aocd.cookies": ("AOCD_CONFIG_DIR",),
    "aocd.runner": ("AOCD_CONFIG_DIR",),
}
HTTP_OK = 200
FULL_TOKEN = "53616c7465645f5f0123456789abcdef"  # made-up value, not a real token


def aocd_loggers() -> list[logging.Logger]:
    """Return the ``aocd`` logger and every ``aocd.*`` logger that exists right now."""
    names = {"aocd"}
    names.update(
        name for name in logging.root.manager.loggerDict if name.startswith("aocd.")
    )
    return [logging.getLogger(name) for name in sorted(names)]


@pytest.fixture
def aoc_data_dir(tmp_path: Path) -> Path:
    """Return an empty temporary directory standing in for ``aoc-data/``."""
    path = tmp_path / "aoc-data"
    path.mkdir()
    return path


@pytest.fixture(autouse=True)
def aocd_state() -> Iterator[None]:
    """Save and restore all aocd process-wide state around each test."""
    saved_env = {name: os.environ.get(name) for name in AOCD_ENV_VARS}
    saved_constants = {
        (module_name, constant): getattr(sys.modules[module_name], constant)
        for module_name, constants in AOCD_MODULE_CONSTANTS.items()
        if module_name in sys.modules
        for constant in constants
    }
    models = sys.modules.get("aocd.models")
    saved_memo = getattr(models.User, "_token2id", None) if models else None
    saved_filters = {logger.name: list(logger.filters) for logger in aocd_loggers()}
    yield
    for name, value in saved_env.items():
        if value is None:
            os.environ.pop(name, None)
        else:
            os.environ[name] = value
    for (module_name, constant), value in saved_constants.items():
        setattr(sys.modules[module_name], constant, value)
    if models:
        models.User._token2id = saved_memo  # noqa: SLF001  # restoring upstream class state
    for logger in aocd_loggers():
        logger.filters[:] = saved_filters.get(logger.name, [])
    TOKEN_FILTER.clear()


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
        (errors.UserExistsError, {"name": "alex"}, ["alex", "replace_token"]),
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
                "Google refuses automated browsers",
                "may not be secure",
                "GitHub, Reddit, or Twitter/X",
            ],
        ),
        (
            errors.BrowserStartError,
            {"detail": "geckodriver missing"},
            ["geckodriver missing", "nothing was stored", "binary="],
        ),
        (
            errors.BrowserClosedError,
            {"name": "alex"},
            [
                "alex",
                "nothing was stored",
                "refresh_token(name='alex')",
                "Google refuses automated browsers",
                "may not be secure",
                "GitHub, Reddit, or Twitter/X",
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
    ]


class OwnerFake:
    """A stand-in for aocd's owner lookup that never touches the network.

    ``owners`` maps tokens to ``"<provider>.<name>.<id>"`` strings. Unknown tokens raise
    aocd's ``DeadTokenError`` and ``failure`` (when set) is raised for every call.
    """

    def __init__(self) -> None:
        """Start with no known tokens, no failure, and no recorded calls."""
        self.owners: dict[str, str] = {}
        self.failure: Exception | None = None
        self.calls: list[str] = []

    def __call__(self, token: str) -> str:
        """Return the owner string for ``token``, recording the call."""
        self.calls.append(token)
        if self.failure is not None:
            raise self.failure
        if token not in self.owners:
            message = f"the auth token ...{token[-4:]} is dead"
            raise DeadTokenError(message)
        return self.owners[token]


@pytest.fixture
def fake_owner_of() -> OwnerFake:
    """Return an owner lookup that answers from a dictionary the test fills in."""
    return OwnerFake()


@pytest.fixture
def configured_data_dir(aoc_data_dir: Path) -> Path:
    """Point aocd at the temporary ``aoc-data`` folder and return it."""
    return configure_aocd(data_dir=aoc_data_dir)


class LoopbackAdvent:
    """A loopback server standing in for adventofcode.com puzzle-input pages.

    The reply to an input request is chosen by the ``session`` cookie it carries, so a
    test can prove which token each request used. Every request's cookie is recorded.
    """

    def __init__(self, *, server: HTTPServer) -> None:
        """Serve every ``/<year>/day/<day>/input`` page from ``server``."""
        self.inputs: dict[str, str] = {}
        self.owners: dict[str, str] = {}
        self.cookies: list[str | None] = []
        self.requests: list[Request] = []
        self.settings_url = server.url_for("/settings")
        server.expect_request(re.compile(r"/\d+/day/\d+/input")).respond_with_handler(
            self._respond
        )
        server.expect_request("/settings").respond_with_handler(self._settings)

    def _settings(self, request: Request) -> Response:
        """Answer the account page like Advent of Code: the owner, or a dead token."""
        cookie = request.cookies.get("session")
        if cookie in self.owners:
            return Response(self.owners[cookie], status=200)
        return Response("", status=302)

    def owner_of(self, token: str) -> str:
        """Look a token's owner up on the loopback server, like aocd's ``get_owner``."""
        response = urllib3.request(
            "GET",
            self.settings_url,
            headers={"Cookie": f"session={token}"},
            redirect=False,
        )
        if response.status != HTTP_OK:
            message = f"the auth token ...{token[-4:]} is dead"
            raise DeadTokenError(message)
        return response.data.decode()

    def _respond(self, request: Request) -> Response:
        """Answer with the input registered for the request's session cookie."""
        cookie = request.cookies.get("session")
        self.cookies.append(cookie)
        self.requests.append(request)
        if cookie in self.inputs:
            return Response(self.inputs[cookie], status=200)
        return Response("Please log in", status=400)


@pytest.fixture
def loopback_advent(
    httpserver: HTTPServer, monkeypatch: pytest.MonkeyPatch
) -> LoopbackAdvent:
    """Point aocd's puzzle URLs at a loopback server and return its control object."""
    monkeypatch.setattr("aocd.models.URL", httpserver.url_for("/") + "{year}/day/{day}")
    return LoopbackAdvent(server=httpserver)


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
        automated: bool = True,
    ) -> None:
        """Describe the sign-in this browser will show."""
        self.automated = automated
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
        automated: bool = True,
    ) -> FakeDriver:
        """Prepare the browser the owner will "use" and return it."""
        self.driver = FakeDriver(
            token=token,
            polls_before_cookie=polls_before_cookie,
            gone=gone,
            quit_error=quit_error,
            automated=automated,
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


# --- Fake Selenium and a controlled PATH (used by the browser and driver tests) ---


class FileMaker:
    """Creates the small files that stand in for Firefox and geckodriver."""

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
def selenium_manager_blob() -> str:
    """Return the long text Selenium raises when its manager rejects a browser path."""
    return (
        "Message: Unsuccessful command executed: "
        "/home/me/.venv/lib/python3.15/site-packages/selenium/webdriver/common/"
        "linux-x86_64/selenium-manager --browser firefox --driver geckodriver "
        "--skip-driver-in-path --avoid-browser-download --avoid-stats "
        "--browser-path /nonexistent/firefox --language-binding python "
        "--output json; code: 65\n"
        "{'code': 65, 'message': 'Browser path does not exist: /nonexistent/firefox', "
        "'driver_path': '', 'browser_path': ''}\n\n"
    )


@pytest.fixture
def files() -> FileMaker:
    """Return a helper that creates launcher scripts, binaries, and links."""
    return FileMaker()


@pytest.fixture
def isolated_path(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    """Make an empty ``bin`` folder the only ``PATH`` entry, and return it.

    Tests then see no ``firefox`` or ``geckodriver`` unless they create one, whatever
    is installed on the machine running them.
    """
    folder = tmp_path / "bin"
    folder.mkdir()
    monkeypatch.setenv("PATH", str(folder))
    return folder


def make_module(name: str, **attributes: object) -> types.ModuleType:
    """Build a module object holding ``attributes``."""
    module = types.ModuleType(name)
    vars(module).update(attributes)
    return module


class FakeSelenium:
    """A stand-in for the parts of ``selenium`` that the browser factory imports.

    It records how the browser was started and what Selenium Manager was asked, and
    never opens a window, starts a driver, or touches the network.
    """

    def __init__(self) -> None:  # noqa: C901  # builds several tiny stand-in classes
        """Start with nothing started, no failure, and no manager calls."""
        self.started: list[object] = []
        self.manager_calls: list[list[str]] = []
        self.manager_driver = "/made-up/regular/geckodriver"
        self.manager_error: Exception | None = None
        self.start_error: Exception | None = None
        world = self

        class WebDriverException(Exception):  # noqa: N818  # mirrors Selenium's name
            """Stands in for Selenium's ``WebDriverException``."""

        class Options:
            """Firefox options with nothing set: no flags, no profile, no binary."""

            def __init__(self) -> None:
                self.arguments: list[str] = []
                self.profile = None
                self.binary_location: str | None = None

        class Service:
            """The driver service; ``executable_path`` is ``None`` for the default."""

            def __init__(self, executable_path: str | None = None) -> None:
                self.executable_path = executable_path

        class Firefox:
            """The browser driver."""

            def __init__(self, **keywords: object) -> None:
                if world.start_error is not None:
                    raise WebDriverException(str(world.start_error))
                self.keywords = keywords
                self.visited: list[str] = []
                self.quit_calls = 0
                self.cookie_error: Exception | None = None
                world.started.append(self)

            def get(self, url: str) -> None:
                self.visited.append(url)

            def get_cookie(self, name: str) -> dict[str, str] | None:
                if self.cookie_error is not None:
                    raise self.cookie_error
                return {"name": name, "value": "made-up"}

            def quit(self) -> None:
                self.quit_calls += 1

        class SeleniumManager:
            """Selenium Manager: records the arguments and returns a driver path."""

            def binary_paths(self, args: list[str]) -> dict[str, str]:
                world.manager_calls.append(list(args))
                if world.manager_error is not None:
                    raise world.manager_error
                return {"driver_path": world.manager_driver, "browser_path": ""}

        self.WebDriverException = WebDriverException
        self.Options = Options
        self.Service = Service
        self.Firefox = Firefox
        self.SeleniumManager = SeleniumManager

    def modules(self) -> list[types.ModuleType]:
        """Return the fake modules in the order they must be registered."""
        exceptions = make_module(
            "selenium.common.exceptions", WebDriverException=self.WebDriverException
        )
        common = make_module("selenium.common", exceptions=exceptions)
        manager = make_module(
            "selenium.webdriver.common.selenium_manager",
            SeleniumManager=self.SeleniumManager,
        )
        wd_common = make_module("selenium.webdriver.common", selenium_manager=manager)
        service = make_module(
            "selenium.webdriver.firefox.service", Service=self.Service
        )
        firefox = make_module("selenium.webdriver.firefox", service=service)
        webdriver = make_module(
            "selenium.webdriver",
            Firefox=self.Firefox,
            FirefoxOptions=self.Options,
            common=wd_common,
            firefox=firefox,
        )
        selenium = make_module("selenium", webdriver=webdriver, common=common)
        return [
            selenium,
            webdriver,
            wd_common,
            manager,
            firefox,
            service,
            common,
            exceptions,
        ]


@pytest.fixture
def fake_selenium(
    monkeypatch: pytest.MonkeyPatch, request: pytest.FixtureRequest
) -> FakeSelenium:
    """Install a fake ``selenium`` and an empty ``PATH``; return the recorder."""
    request.getfixturevalue("isolated_path")
    fake = FakeSelenium()
    for module in fake.modules():
        monkeypatch.setitem(sys.modules, module.__name__, module)
    return fake
