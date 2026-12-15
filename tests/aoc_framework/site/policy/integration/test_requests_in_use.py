"""Integration tests: the real aocd client against the fake site, policy in force.

Every kind of request goes out through aocd's own client, so these tests prove what
reaches the wire: the identification (FR-001, SC-001) and the spacing (FR-003, SC-002).
Time is fake throughout: nothing here sleeps.
"""

from __future__ import annotations

# Standard libraries
import itertools
import threading
from typing import TYPE_CHECKING

# Third-party packages
import pytest
from aocd.models import User
from aocd.utils import http

# Local application
from aoc_framework.site.gate import RequestGate
from aoc_framework.site.identity import DEFAULT_CONTACT_EMAIL, user_agent
from aoc_framework.site.settings import set_contact_email, set_request_gap
from aoc_framework.users._aocd import aocd_get_owner

if TYPE_CHECKING:
    from collections.abc import Callable
    from pathlib import Path

    from tests.support.clocks import FakeClock, FakeSleeper
    from tests.support.fake_site import FakeAccount, FakeAdvent

YEAR = 2016
DAY = 6
PAGE = f"https://adventofcode.com/{YEAR}/day/{DAY}"
INPUT = f"{PAGE}/input"
ANSWER = f"{PAGE}/answer"
GAP = 2.0
THREADS = 4
CALLS_PER_THREAD = 5

pytestmark = pytest.mark.usefixtures("configured_data_dir")
REAL = pytest.mark.usefixtures("real_policy")


@pytest.fixture
def accounts(
    account_a: FakeAccount, account_b: FakeAccount
) -> tuple[FakeAccount, FakeAccount]:
    """Return the two made-up accounts together."""
    return account_a, account_b


def every_kind_of_request(account: FakeAccount) -> None:
    """Make a page, an input, an answer, a statistics and an owner request."""
    http.get(PAGE, token=account.token)
    http.get(INPUT, token=account.token)
    http.post(ANSWER, token=account.token, fields={"level": "1", "answer": "42"})
    User(token=account.token).get_stats(YEAR)
    aocd_get_owner(account.token)


@pytest.mark.integration
@REAL
def test_every_kind_of_request_for_two_accounts_carries_the_same_identification(
    fake_advent: FakeAdvent, account_a: FakeAccount, account_b: FakeAccount
) -> None:
    """Show that every request of two accounts carries the same identification."""
    # Arrange
    fake_advent.register(account_a, account_b)

    # Act
    every_kind_of_request(account_a)
    every_kind_of_request(account_b)

    # Assert
    expected = user_agent(contact_email=DEFAULT_CONTACT_EMAIL)
    assert len(fake_advent.requests) >= 10
    assert set(fake_advent.user_agents()) == {expected}
    assert account_a.token not in expected
    assert account_b.token not in expected
    assert expected.endswith(f" ({DEFAULT_CONTACT_EMAIL})")


@pytest.mark.integration
@REAL
def test_the_first_request_is_not_delayed(
    fake_advent: FakeAdvent, fake_sleeper: FakeSleeper, account_a: FakeAccount
) -> None:
    """Show that the first request is not delayed."""
    # Arrange
    fake_advent.register(account_a)

    # Act
    aocd_get_owner(account_a.token)

    # Assert
    assert fake_sleeper.waits == []


@pytest.mark.integration
@REAL
def test_an_alternating_burst_is_spaced_by_at_least_the_gap_at_the_server(
    fake_advent: FakeAdvent,
    fake_clock: FakeClock,
    fake_sleeper: FakeSleeper,
    accounts: tuple[FakeAccount, FakeAccount],
) -> None:
    """Show that an alternating burst is spaced by at least the gap at the server."""
    # Arrange
    account_a, account_b = accounts
    fake_advent.clock = fake_clock.now
    fake_advent.register(account_a, account_b)

    # Act
    for number in range(20):
        account = account_a if number % 2 == 0 else account_b
        http.get(INPUT, token=account.token)

    # Assert
    times = fake_advent.arrival_times()
    gaps = [later - earlier for earlier, later in itertools.pairwise(times)]
    assert len(times) == 20
    assert all(gap >= GAP for gap in gaps)
    assert fake_sleeper.waits == [GAP] * 19


@pytest.mark.integration
@REAL
@pytest.mark.usefixtures("fast_thread_switching")
def test_concurrent_requests_get_slots_spaced_by_at_least_the_gap(
    fake_advent: FakeAdvent, account_a: FakeAccount, account_b: FakeAccount
) -> None:
    """Show that concurrent requests get slots spaced by at least the gap."""
    # Arrange
    fake_advent.register(account_a, account_b)
    waits: list[float] = []
    # a clock that never moves makes each wait the offset of one reserved slot
    http.__dict__.pop("_limiter", None)
    from aoc_framework.site import policy  # noqa: PLC0415  # imported when the test runs

    policy.install(
        client=http,
        gate=RequestGate(
            gap_provider=lambda: GAP, clock=lambda: 50.0, sleeper=waits.append
        ),
    )
    barrier = threading.Barrier(THREADS)

    def worker(number: int) -> None:
        account = account_a if number % 2 == 0 else account_b
        barrier.wait()
        for _ in range(CALLS_PER_THREAD):
            http.get(INPUT, token=account.token)

    threads = [threading.Thread(target=worker, args=(n,)) for n in range(THREADS)]

    # Act
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()

    # Assert
    total = THREADS * CALLS_PER_THREAD
    assert len(fake_advent.requests) == total
    assert sorted(waits) == [GAP * n for n in range(1, total)]
    assert len(set(fake_advent.user_agents())) == 1


@pytest.mark.integration
@REAL
def test_a_changed_gap_or_contact_affects_the_next_request(
    fake_advent: FakeAdvent, fake_sleeper: FakeSleeper, account_a: FakeAccount
) -> None:
    """Show that a changed gap or contact affects the next request."""
    # Arrange
    fake_advent.register(account_a)

    # Act
    http.get(PAGE, token=account_a.token)
    set_request_gap(seconds=5)
    set_contact_email(address="changed@example.org")
    http.get(PAGE, token=account_a.token)  # the slot reserved with the old gap
    http.get(PAGE, token=account_a.token)  # the new gap

    # Assert
    agents = fake_advent.user_agents()
    assert agents[0].endswith(f" ({DEFAULT_CONTACT_EMAIL})")  # pyrefly: ignore[missing-attribute]  # every request carried a User-Agent
    assert agents[1:] == [user_agent(contact_email="changed@example.org")] * 2
    assert fake_sleeper.waits == [GAP, 5.0]


@pytest.mark.integration
@REAL
def test_the_header_in_the_settings_file_is_used_from_the_very_first_request(
    fake_advent: FakeAdvent,
    account_a: FakeAccount,
    write_config: Callable[..., Path],
    configured_data_dir: Path,
) -> None:
    """Show that the header in the settings file is used from the very first request."""
    # Arrange
    write_config(configured_data_dir, contact_email="")
    fake_advent.register(account_a)

    # Act
    aocd_get_owner(account_a.token)

    # Assert
    assert fake_advent.user_agents() == [user_agent(contact_email="")]
