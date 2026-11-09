"""Fixtures shared by every test under ``tests/framework``.

The autouse ``aocd_state`` fixture keeps each test independent of aocd's
process-wide state (environment variables, module constants, the user memo, and
logger filters), so tests are safe under pytest-xdist and in random order. The
fake owner lookup and the loopback Advent of Code server are used by both the
``users`` and the ``cache`` tests.
"""

import logging
import os
import re
import sys
from typing import TYPE_CHECKING

import pytest
import urllib3
from aocd.exceptions import DeadTokenError
from werkzeug.wrappers import Response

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
HTTP_OK = 200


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
