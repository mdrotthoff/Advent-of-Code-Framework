"""BDD: every request is identified and spaced (US1; FR-001 to FR-003)."""

import itertools
import threading
import time

import pytest
from aocd.utils import http
from pytest_bdd import given, parsers, scenarios, then, when

from aoc_framework.site import policy
from aoc_framework.site.gate import RequestGate

pytestmark = pytest.mark.bdd

scenarios("features/polite_requests.feature")

PAGE = "https://adventofcode.com/2016/day/6"
GAP = 2.0


@given("a settings file with the contact address empty")
def an_empty_contact(configured_data_dir, write_config) -> None:
    write_config(configured_data_dir, contact_email="")


@given("the request policy uses a clock that never moves")
def a_frozen_clock(configured_data_dir, fake_advent, results) -> None:
    waits: list[float] = []
    results["waits"] = waits
    gate = RequestGate(
        gap_provider=lambda: GAP, clock=lambda: 50.0, sleeper=waits.append
    )
    policy.install(client=http, gate=gate)


@when(parsers.parse("casey and robin alternate for {count:d} requests"))
def alternating_requests(people, results, count: int) -> None:
    started = time.monotonic()
    for index in range(count):
        who = people["casey"] if index % 2 == 0 else people["robin"]
        http.get(f"{PAGE}/input", token=who.token)
    results["real_seconds"] = time.monotonic() - started


@when(parsers.parse("{seconds:d} seconds pass"))
def time_passes(fake_clock, seconds: int) -> None:
    fake_clock.advance(seconds)


@when(parsers.parse("{threads:d} threads make {each:d} requests each together"))
def threads_make_requests(
    people, fast_thread_switching, threads: int, each: int
) -> None:
    barrier = threading.Barrier(threads)

    def work(number: int) -> None:
        who = people["casey"] if number % 2 == 0 else people["robin"]
        barrier.wait()
        for _ in range(each):
            http.get(f"{PAGE}/input", token=who.token)

    workers = [threading.Thread(target=work, args=(n,)) for n in range(threads)]
    for worker in workers:
        worker.start()
    for worker in workers:
        worker.join()


@then(parsers.parse("the second request waited {seconds:d} seconds"))
def second_waited(fake_sleeper, seconds: int) -> None:
    assert fake_sleeper.waits == [float(seconds)]


@then("no further wait was needed")
def no_further_wait(fake_sleeper) -> None:
    assert len(fake_sleeper.waits) <= 1
    assert fake_sleeper.waits in ([], [GAP])


@then(parsers.parse("every request is at least {seconds:d} seconds after the last"))
def spaced_at_the_site(fake_advent, fake_clock, seconds: int) -> None:
    times = [r.at for r in fake_advent.requests if r.path != "/settings"]
    assert len(times) == 10
    assert all(b - a >= seconds for a, b in itertools.pairwise(times))


@then(parsers.parse("the reserved slots are exactly {seconds:d} seconds apart"))
def slots_apart(results, seconds: int) -> None:
    assert sorted(results["waits"]) == [float(seconds) * n for n in range(1, 20)]


@then("no real time was spent waiting")
def no_real_time(results, fake_sleeper) -> None:
    assert fake_sleeper.total == 18.0  # nine waits of two seconds, all pretended
    assert results["real_seconds"] < 1.0
