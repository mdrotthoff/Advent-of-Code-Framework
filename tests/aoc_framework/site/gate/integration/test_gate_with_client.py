"""Integration tests: the gate installed on the real aocd client spaces requests."""

from __future__ import annotations

# Standard libraries
import itertools
from typing import TYPE_CHECKING

# Third-party packages
import pytest
from aocd.utils import http

# Local application
# None

if TYPE_CHECKING:
    from tests.support.clocks import FakeClock, FakeSleeper
    from tests.support.fake_site import FakeAccount, FakeAdvent

GAP = 2.0
PAGE = "https://adventofcode.com/2016/day/6"
INPUT = f"{PAGE}/input"
ANSWER = f"{PAGE}/answer"


@pytest.mark.integration
@pytest.mark.usefixtures("configured_data_dir", "real_policy")
def test_get_and_post_calls_of_two_accounts_are_spaced_by_the_gap(
    fake_advent: FakeAdvent,
    fake_clock: FakeClock,
    fake_sleeper: FakeSleeper,
    account_a: FakeAccount,
    account_b: FakeAccount,
) -> None:
    """Show that get and post calls of two accounts are spaced by the gap."""
    # Arrange
    fake_advent.clock = fake_clock.now
    fake_advent.register(account_a, account_b)

    # Act
    for index in range(6):
        account = account_a if index % 2 == 0 else account_b
        if index % 3 == 2:
            http.post(ANSWER, token=account.token, fields={"level": "1", "answer": "1"})
        else:
            http.get(INPUT, token=account.token)

    # Assert
    times = fake_advent.arrival_times()
    assert len(times) == 6
    assert all(later - earlier >= GAP for earlier, later in itertools.pairwise(times))
    assert fake_sleeper.waits == [GAP] * 5  # the first request is never delayed
    assert {r.method for r in fake_advent.requests} == {"GET", "POST"}
