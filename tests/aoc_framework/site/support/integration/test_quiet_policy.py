"""Self-tests of the suite-wide quiet policy and the ``real_policy`` fixture."""

# Standard libraries
import time
from pathlib import Path

# Third-party packages
import pytest
from aocd.utils import http
from pytest_httpserver import HTTPServer

# Local application
from aoc_framework.site.identity import DEFAULT_CONTACT_EMAIL, user_agent
from tests.support.clocks import FakeSleeper
from tests.support.fake_owner import LoopbackAdvent

REQUESTS = 8


@pytest.mark.integration
def test_a_plain_test_makes_many_real_client_requests_with_no_wait_and_no_config(
    configured_data_dir: Path, loopback_advent: LoopbackAdvent, httpserver: HTTPServer
) -> None:
    """Show that a plain test makes many real requests with no wait and no config."""
    # Arrange
    loopback_advent.inputs["made-up-token"] = "data"
    url = httpserver.url_for("/2016/day/6/input")
    started = time.monotonic()

    # Act
    for _ in range(REQUESTS):
        http.get(url, token="made-up-token")

    # Assert
    assert time.monotonic() - started < 1.0  # the default gap is 2 s per request
    assert len(loopback_advent.cookies) == REQUESTS
    assert not (configured_data_dir / "config.json").exists()
    assert list(configured_data_dir.iterdir()) == []


@pytest.mark.integration
def test_the_quiet_policy_still_identifies_every_request(
    loopback_advent: LoopbackAdvent, httpserver: HTTPServer
) -> None:
    """Show that the quiet policy still identifies every request."""
    # Arrange
    loopback_advent.inputs["made-up-token"] = "data"

    # Act
    http.get(httpserver.url_for("/2016/day/6/input"), token="made-up-token")

    # Assert
    sent = loopback_advent.requests[0].headers["User-Agent"]
    assert sent == user_agent(contact_email=DEFAULT_CONTACT_EMAIL)


@pytest.mark.integration
@pytest.mark.usefixtures("configured_data_dir", "real_policy")
def test_a_test_that_asks_for_the_real_policy_gets_the_real_gate(
    loopback_advent: LoopbackAdvent, httpserver: HTTPServer, fake_sleeper: FakeSleeper
) -> None:
    """Show that a test that asks for the real policy gets the real gate."""
    # Arrange
    loopback_advent.inputs["made-up-token"] = "data"
    url = httpserver.url_for("/2016/day/6/input")

    http.get(url, token="made-up-token")

    # Act
    http.get(url, token="made-up-token")

    # Assert
    assert fake_sleeper.waits == [2.0]


@pytest.mark.integration
def test_the_client_is_restored_after_a_test_that_changed_it() -> None:
    """Show that the client is restored after a test that changed it."""
    # Act / Assert
    # the previous tests installed policies; this one starts from the restored client
    assert http.__dict__.get("_limiter") is not None
    assert "User-Agent" in http.pool_manager.headers
