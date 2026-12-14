"""Shared steps of the site scenarios (requests, identification, policy)."""

# Standard libraries
import datetime as dt

# Third-party packages
from aocd.utils import http
from pytest_bdd import given, parsers, then, when
from time_machine import TimeMachineFixture

# Local application
from aoc_framework.site.identity import DEFAULT_CONTACT_EMAIL, user_agent
from aoc_framework.users._aocd import aocd_get_owner
from tests.support.clocks import FakeClock
from tests.support.fake_site import (
    FakeAccount,
    FakeAdvent,
)

PAGE = "https://adventofcode.com/2016/day/6"


@given(parsers.parse("the clock is at {moment}"))
def the_clock_is_at(time_machine: TimeMachineFixture, moment: str) -> None:
    """Freeze the clock at the given moment."""
    time_machine.move_to(dt.datetime.fromisoformat(moment), tick=False)


@given("the real request policy is installed")
def the_real_policy_is_installed(
    real_policy: object,  # requesting it installs the policy
    fake_advent: FakeAdvent,
    fake_clock: FakeClock,
) -> None:
    """Use the real gate and identification with the fake clock and sleeper.

    The fake site stamps each request with the same fake clock, so spacing can be
    checked from what the site saw.
    """
    fake_advent.clock = fake_clock.now


@when("casey makes a page, an input, an answer, a statistics and an owner request")
def every_kind_of_request(people: dict[str, FakeAccount]) -> None:
    """Make one request of every kind the site distinguishes."""
    token = people["casey"].token
    http.get(PAGE, token=token)
    http.get(f"{PAGE}/input", token=token)
    http.post(f"{PAGE}/answer", token=token, fields={"level": "1", "answer": "1"})
    http.get("https://adventofcode.com/2016/leaderboard/self", token=token)
    aocd_get_owner(token)


@when(parsers.parse("casey makes {count:d} request in a row"))
@when(parsers.parse("casey makes {count:d} requests in a row"))
@when(parsers.parse("casey makes {count:d} request"))
def casey_makes_requests(people: dict[str, FakeAccount], count: int) -> None:
    """Make the given number of input requests as casey."""
    for _ in range(count):
        http.get(f"{PAGE}/input", token=people["casey"].token)


@then("every request carried the identification")
def carried_identification(fake_advent: FakeAdvent) -> None:
    """Check that every request carried the default identification."""
    expected = user_agent(contact_email=DEFAULT_CONTACT_EMAIL)
    assert fake_advent.requests
    assert set(fake_advent.user_agents()) == {expected}


@then("every request carried the identification without a contact")
def carried_bare_identification(fake_advent: FakeAdvent) -> None:
    """Check that every request carried the identification without a contact."""
    expected = user_agent(contact_email="")
    assert "(" not in expected
    assert set(fake_advent.user_agents()) == {expected}


@then("no request carried a token or a web address")
def no_token_or_address(
    fake_advent: FakeAdvent, people: dict[str, FakeAccount]
) -> None:
    """Check that no user agent leaked a token or a web address."""
    for agent in set(fake_advent.user_agents()):
        assert "http" not in agent  # pyrefly: ignore[not-iterable]  # always sent
        assert all(
            person.token not in agent  # pyrefly: ignore[not-iterable]  # always sent
            for person in people.values()
        )
