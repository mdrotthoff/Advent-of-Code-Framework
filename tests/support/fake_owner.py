"""A fake account-owner lookup and a loopback Advent of Code server."""

from __future__ import annotations

# Standard libraries
import re
from typing import TYPE_CHECKING

# Third-party packages
import pytest
import urllib3
from aocd.exceptions import DeadTokenError
from werkzeug.wrappers import Response

# Local application
# None

if TYPE_CHECKING:
    from pytest_httpserver import HTTPServer
    from werkzeug.wrappers import Request


__all__ = ["fake_owner_of", "loopback_advent"]


HTTP_OK = 200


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
