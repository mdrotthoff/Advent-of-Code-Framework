"""Shared fixtures for the multi-user support tests.

The ``aocd_state`` fixture keeps every test independent of aocd's process-wide
state, so the tests are safe under pytest-xdist and in random order.
"""

import logging
import os
import re
import sys
from typing import TYPE_CHECKING

import pytest
from aocd.exceptions import DeadTokenError
from werkzeug.wrappers import Response

from framework.users import errors
from framework.users.paths import configure_aocd
from framework.users.redaction import TOKEN_FILTER

if TYPE_CHECKING:
    from collections.abc import Iterator
    from pathlib import Path

    from pytest_httpserver import HTTPServer
    from werkzeug.wrappers import Request

AOCD_ENV_VARS = ("AOCD_DIR", "AOCD_CONFIG_DIR")
AOCD_MODULE_CONSTANTS = {
    "aocd.models": ("AOCD_DATA_DIR", "AOCD_CONFIG_DIR"),
    "aocd.cookies": ("AOCD_CONFIG_DIR",),
    "aocd.runner": ("AOCD_CONFIG_DIR",),
}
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
            ["alex", "300", "nothing was stored", "refresh_token(name='alex')"],
        ),
        (
            errors.BrowserStartError,
            {"detail": "geckodriver missing"},
            ["geckodriver missing", "nothing was stored"],
        ),
        (
            errors.BrowserClosedError,
            {"name": "alex"},
            ["alex", "nothing was stored", "refresh_token(name='alex')"],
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
        self.cookies: list[str | None] = []
        self.requests: list[Request] = []
        server.expect_request(re.compile(r"/\d+/day/\d+/input")).respond_with_handler(
            self._respond
        )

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
