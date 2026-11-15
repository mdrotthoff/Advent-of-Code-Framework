"""Integration tests: the gate installed on the real aocd client spaces requests."""

import itertools

import pytest
from aocd.utils import http

GAP = 2.0
PAGE = "https://adventofcode.com/2016/day/6"
INPUT = f"{PAGE}/input"
ANSWER = f"{PAGE}/answer"


@pytest.mark.integration
@pytest.mark.usefixtures("configured_data_dir", "real_policy")
def test_get_and_post_calls_of_two_accounts_are_spaced_by_the_gap(
    fake_advent, fake_clock, fake_sleeper, account_a, account_b
) -> None:
    fake_advent.clock = fake_clock.now
    fake_advent.register(account_a, account_b)

    for index in range(6):
        account = account_a if index % 2 == 0 else account_b
        if index % 3 == 2:
            http.post(ANSWER, token=account.token, fields={"level": "1", "answer": "1"})
        else:
            http.get(INPUT, token=account.token)

    times = fake_advent.arrival_times()
    assert len(times) == 6
    assert all(later - earlier >= GAP for earlier, later in itertools.pairwise(times))
    assert fake_sleeper.waits == [GAP] * 5  # the first request is never delayed
    assert {r.method for r in fake_advent.requests} == {"GET", "POST"}
