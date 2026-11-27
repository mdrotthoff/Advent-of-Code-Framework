"""Self-tests of the suite-wide quiet policy and the ``real_policy`` fixture."""

import time

import pytest
from aocd.utils import http

from aoc_framework.site.identity import DEFAULT_CONTACT_EMAIL, user_agent

REQUESTS = 8


@pytest.mark.integration
def test_a_plain_test_makes_many_real_client_requests_with_no_wait_and_no_config(
    configured_data_dir, loopback_advent, httpserver
) -> None:
    loopback_advent.inputs["made-up-token"] = "data"
    url = httpserver.url_for("/2016/day/6/input")
    started = time.monotonic()

    for _ in range(REQUESTS):
        http.get(url, token="made-up-token")

    assert time.monotonic() - started < 1.0  # the default gap is 2 s per request
    assert len(loopback_advent.cookies) == REQUESTS
    assert not (configured_data_dir / "config.json").exists()
    assert list(configured_data_dir.iterdir()) == []


@pytest.mark.integration
def test_the_quiet_policy_still_identifies_every_request(
    loopback_advent, httpserver
) -> None:
    loopback_advent.inputs["made-up-token"] = "data"

    http.get(httpserver.url_for("/2016/day/6/input"), token="made-up-token")

    sent = loopback_advent.requests[0].headers["User-Agent"]
    assert sent == user_agent(contact_email=DEFAULT_CONTACT_EMAIL)


@pytest.mark.integration
@pytest.mark.usefixtures("configured_data_dir", "real_policy")
def test_a_test_that_asks_for_the_real_policy_gets_the_real_gate(
    loopback_advent, httpserver, fake_sleeper
) -> None:
    loopback_advent.inputs["made-up-token"] = "data"
    url = httpserver.url_for("/2016/day/6/input")

    http.get(url, token="made-up-token")
    http.get(url, token="made-up-token")

    assert fake_sleeper.waits == [2.0]


@pytest.mark.integration
def test_the_client_is_restored_after_a_test_that_changed_it() -> None:
    # the previous tests installed policies; this one starts from the restored client
    assert http.__dict__.get("_limiter") is not None
    assert "User-Agent" in http.pool_manager.headers
