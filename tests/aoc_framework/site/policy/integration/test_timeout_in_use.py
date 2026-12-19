"""Integration test: a site that never answers does not hold a request for ever.

A real urllib3 pool manager, with the policy installed, asks a loopback server that
answers too late (no network beyond loopback).
"""

from __future__ import annotations

# Standard libraries
import time
from types import SimpleNamespace
from typing import TYPE_CHECKING

# Third-party packages
import pytest
import urllib3
from werkzeug.wrappers import Response

# Local application
from aoc_framework.site import policy
from aoc_framework.site.settings import DEFAULTS

if TYPE_CHECKING:
    from pytest_httpserver import HTTPServer
    from werkzeug.wrappers import Request

SHORT = 0.2
LATE = 3.0


def answer_too_late(_request: Request) -> Response:
    """Answer after the read timeout has passed."""
    time.sleep(LATE)
    return Response("late")


@pytest.mark.integration
def test_a_site_that_answers_too_late_ends_the_request_with_a_timeout(
    httpserver: HTTPServer, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Show that a read that outlasts the timeout raises instead of waiting on."""
    # Arrange
    monkeypatch.setattr(policy, "CONNECT_TIMEOUT", SHORT)
    monkeypatch.setattr(policy, "READ_TIMEOUT", SHORT)
    httpserver.expect_request("/slow").respond_with_handler(answer_too_late)
    manager = urllib3.PoolManager()
    client = SimpleNamespace(pool_manager=manager, _limiter=lambda: None)
    policy.install(client=client, settings_source=lambda: DEFAULTS)
    started = time.monotonic()

    # Act
    with pytest.raises(urllib3.exceptions.HTTPError):
        manager.request("GET", httpserver.url_for("/slow"), retries=False)

    # Assert
    assert time.monotonic() - started < LATE
