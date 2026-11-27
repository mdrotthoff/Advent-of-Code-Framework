"""Fixtures for the site tests: a fake clock, a fake sleeper, client state, writers.

Nothing in the site tests ever waits for real. A ``FakeSleeper`` is the only way a
test "waits": it records the wait and advances its ``FakeClock``. The autouse
``site_state`` fixture puts aocd's process-wide HTTP client back as it found it, so
a test that installs or changes the request policy leaves no trace.
"""

import datetime as dt
from typing import TYPE_CHECKING, cast

import pytest
from aocd.utils import http
from pytest_bdd import given, parsers, then, when

from aoc_framework.site.identity import DEFAULT_CONTACT_EMAIL, user_agent
from aoc_framework.users._aocd import aocd_get_owner
from aoc_framework.users.registry import add_user, get_user

if TYPE_CHECKING:
    from collections.abc import Generator, MutableMapping


def client_headers() -> MutableMapping[str, str]:
    """Return the (mutable) default headers of aocd's HTTP client."""
    return cast("MutableMapping[str, str]", http.pool_manager.headers)


@pytest.fixture(autouse=True)
def site_state(preserved_client_state) -> Generator[None]:
    """Leave aocd's HTTP client and the cached settings as each test found them."""
    from aoc_framework.site.settings import reset_settings_cache  # noqa: PLC0415

    reset_settings_cache()
    with preserved_client_state():
        yield
    reset_settings_cache()


PAGE = "https://adventofcode.com/2016/day/6"


# Steps and fixtures shared by the BDD scenarios of every site module (written once).


@pytest.fixture
def people(account_a, account_b) -> dict[str, object]:
    """Map the scenario names to the made-up accounts."""
    return {account_a.name: account_a, account_b.name: account_b}


@pytest.fixture
def users() -> dict[str, object]:
    """Hold the registered users of the scenario by name."""
    return {}


@pytest.fixture
def results() -> dict[str, object]:
    """Hold values and errors produced by the scenario's When steps."""
    return {}


@given(parsers.parse("the fake site knows {first} and {second}"))
def the_site_knows(fake_advent, people, first: str, second: str) -> None:
    fake_advent.register(people[first], people[second])


@given(parsers.parse("{name} is a registered user"))
def a_registered_user(
    configured_data_dir,  # noqa: ARG001  # the data folder must exist first
    fake_advent,
    people,
    users,
    name: str,
) -> None:
    add_user(name=name, token=people[name].token)
    users[name] = get_user(name=name, owner_of=fake_advent.owner_of)


@given(parsers.parse("the clock is at {moment}"))
def the_clock_is_at(time_machine, moment: str) -> None:
    time_machine.move_to(dt.datetime.fromisoformat(moment), tick=False)


@given("the real request policy is installed")
def the_real_policy_is_installed(
    real_policy,  # noqa: ARG001  # requesting it installs the policy
    fake_advent,
    fake_clock,
) -> None:
    """Use the real gate and identification with the fake clock and sleeper.

    The fake site stamps each request with the same fake clock, so spacing can be
    checked from what the site saw.
    """
    fake_advent.clock = fake_clock.now


@when("casey makes a page, an input, an answer, a statistics and an owner request")
def every_kind_of_request(people) -> None:
    token = people["casey"].token
    http.get(PAGE, token=token)
    http.get(f"{PAGE}/input", token=token)
    http.post(f"{PAGE}/answer", token=token, fields={"level": "1", "answer": "1"})
    http.get("https://adventofcode.com/2016/leaderboard/self", token=token)
    aocd_get_owner(token)


@when(parsers.parse("casey makes {count:d} request in a row"))
@when(parsers.parse("casey makes {count:d} requests in a row"))
@when(parsers.parse("casey makes {count:d} request"))
def casey_makes_requests(people, count: int) -> None:
    for _ in range(count):
        http.get(f"{PAGE}/input", token=people["casey"].token)


@then("every request carried the identification")
def carried_identification(fake_advent) -> None:
    expected = user_agent(contact_email=DEFAULT_CONTACT_EMAIL)
    assert fake_advent.requests
    assert set(fake_advent.user_agents()) == {expected}


@then("every request carried the identification without a contact")
def carried_bare_identification(fake_advent) -> None:
    expected = user_agent(contact_email="")
    assert "(" not in expected
    assert set(fake_advent.user_agents()) == {expected}


@then("no request carried a token or a web address")
def no_token_or_address(fake_advent, people) -> None:
    for agent in set(fake_advent.user_agents()):
        assert "http" not in agent
        assert all(person.token not in agent for person in people.values())
