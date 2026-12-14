"""Unit tests for the request gate (FR-003, FR-004, SC-002): no real waiting."""

from __future__ import annotations

# Standard libraries
import threading
from typing import TYPE_CHECKING

# Third-party packages
import pytest

# Local application
from aoc_framework.site.gate import RequestGate

if TYPE_CHECKING:
    from tests.support.clocks import FakeClock, FakeSleeper

GAP = 0.5  # exactly representable, so sums and comparisons are exact
THREADS = 4
CALLS_PER_THREAD = 5
ROUNDS = 25


class StaticClock:
    """A clock that never moves: each slot a gate hands out then shows as a wait."""

    @staticmethod
    def now() -> float:
        """Return the same instant every time."""
        return 100.0


class RecordingSleeper:
    """Records each wait and returns at once."""

    def __init__(self) -> None:
        """Start with no waits."""
        self.waits: list[float] = []

    def __call__(self, seconds: float) -> None:
        """Record a wait (a list append is atomic across threads)."""
        self.waits.append(seconds)


def make_gate(
    *, fake_clock: FakeClock, fake_sleeper: FakeSleeper, gap: float = 2.0
) -> RequestGate:
    """Return a gate on the fake clock and sleeper with a fixed gap."""
    return RequestGate(
        gap_provider=lambda: gap, clock=fake_clock.now, sleeper=fake_sleeper
    )


@pytest.mark.unit
def test_the_first_call_never_waits(
    fake_clock: FakeClock, fake_sleeper: FakeSleeper
) -> None:
    """Show that the first call never waits."""
    # Act
    make_gate(fake_clock=fake_clock, fake_sleeper=fake_sleeper).wait()

    # Assert
    assert fake_sleeper.waits == []


@pytest.mark.unit
def test_a_call_earlier_than_the_gap_waits_exactly_the_remainder(
    fake_clock: FakeClock, fake_sleeper: FakeSleeper
) -> None:
    """Show that a call earlier than the gap waits exactly the remainder."""
    # Arrange
    gate = make_gate(fake_clock=fake_clock, fake_sleeper=fake_sleeper, gap=2.0)

    # Act
    gate.wait()
    fake_clock.advance(0.5)

    gate.wait()

    # Assert
    assert fake_sleeper.waits == [1.5]
    assert fake_clock.now() == 2.0


@pytest.mark.unit
def test_a_call_later_than_the_gap_does_not_wait(
    fake_clock: FakeClock, fake_sleeper: FakeSleeper
) -> None:
    """Show that a call later than the gap does not wait."""
    # Arrange
    gate = make_gate(fake_clock=fake_clock, fake_sleeper=fake_sleeper, gap=2.0)

    # Act
    gate.wait()
    fake_clock.advance(2.0)

    gate.wait()
    fake_clock.advance(10.0)
    gate.wait()

    # Assert
    assert fake_sleeper.waits == []


@pytest.mark.unit
def test_the_gap_is_read_on_every_call(
    fake_clock: FakeClock, fake_sleeper: FakeSleeper
) -> None:
    """Show that the gap is read on every call."""
    # Arrange
    gap = [2.0]
    gate = RequestGate(
        gap_provider=lambda: gap[0], clock=fake_clock.now, sleeper=fake_sleeper
    )

    gate.wait()  # first call, reserves the slot at 0 + 2.0
    gap[0] = 5.0
    gate.wait()  # waits for the slot reserved with the old gap, reserves 2.0 + 5.0

    # Act
    gate.wait()  # waits the new gap

    # Assert
    assert fake_sleeper.waits == [2.0, 5.0]


@pytest.mark.unit
def test_a_gap_of_zero_never_waits_and_never_calls_the_sleeper(
    fake_clock: FakeClock, fake_sleeper: FakeSleeper
) -> None:
    """Show that a gap of zero never waits and never calls the sleeper."""
    # Arrange
    gate = make_gate(fake_clock=fake_clock, fake_sleeper=fake_sleeper, gap=0.0)

    # Act
    for _ in range(5):
        gate.wait()

    # Assert
    assert fake_sleeper.waits == []


@pytest.mark.unit
def test_alternating_callers_share_one_gap(
    fake_clock: FakeClock, fake_sleeper: FakeSleeper
) -> None:
    """Show that alternating callers share one gap."""
    # Arrange
    gate = make_gate(fake_clock=fake_clock, fake_sleeper=fake_sleeper, gap=2.0)
    moments = []

    # Act
    for _caller in ("a", "b", "a", "b", "a"):
        gate.wait()
        moments.append(fake_clock.now())

    # Assert
    assert moments == [0.0, 2.0, 4.0, 6.0, 8.0]


def run_burst(*, gate: RequestGate) -> None:
    """Make ``THREADS * CALLS_PER_THREAD`` calls from threads released together."""
    barrier = threading.Barrier(THREADS)

    def worker() -> None:
        barrier.wait()
        for _ in range(CALLS_PER_THREAD):
            gate.wait()

    threads = [threading.Thread(target=worker) for _ in range(THREADS)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()


@pytest.mark.unit
@pytest.mark.usefixtures("fast_thread_switching")
def test_concurrent_callers_get_slots_spaced_by_at_least_the_gap() -> None:
    """Show that concurrent callers get slots spaced by at least the gap."""
    # Act / Assert
    for _ in range(ROUNDS):
        sleeper = RecordingSleeper()
        gate = RequestGate(
            gap_provider=lambda: GAP, clock=StaticClock.now, sleeper=sleeper
        )

        run_burst(gate=gate)

        # The clock never moves, so every wait is the offset of one reserved slot:
        # the slots are the multiples of the gap, none used twice, none skipped.
        total = THREADS * CALLS_PER_THREAD
        assert sorted(sleeper.waits) == [GAP * n for n in range(1, total)]
        assert sum(sleeper.waits) == GAP * total * (total - 1) / 2


@pytest.mark.unit
def test_the_wait_happens_outside_the_lock_so_another_thread_can_reserve_a_slot() -> (
    None
):
    """Show that the wait happens outside the lock, so another thread can reserve."""
    # Arrange
    entered = threading.Event()
    release = threading.Event()
    waits: list[float] = []
    stuck: list[bool] = []

    def sleeper(seconds: float) -> None:
        waits.append(seconds)
        if len(waits) == 1:
            entered.set()
            # a gate that sleeps inside its lock keeps the second caller out, so this
            # wait runs out instead of being released
            stuck.append(not release.wait(timeout=2))

    gate = RequestGate(gap_provider=lambda: GAP, clock=StaticClock.now, sleeper=sleeper)
    gate.wait()  # the first call: no wait, reserves the first slot
    first = threading.Thread(target=gate.wait)

    # Act / Assert
    first.start()
    assert entered.wait(timeout=10)

    gate.wait()  # while `first` is still inside its sleeper
    release.set()
    first.join()

    assert stuck == [False]
    assert waits == [GAP, 2 * GAP]


@pytest.mark.unit
def test_the_default_clock_and_sleeper_are_the_real_ones(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Show that the default clock and sleeper are the real ones."""
    # Arrange
    recorded: list[float] = []
    monkeypatch.setattr("time.sleep", recorded.append)
    gate = RequestGate(gap_provider=lambda: 3.0)

    # Act
    gate.wait()
    gate.wait()

    # Assert
    assert len(recorded) == 1
    assert 2.0 < recorded[0] <= 3.0  # the real clock moved a little between the calls
