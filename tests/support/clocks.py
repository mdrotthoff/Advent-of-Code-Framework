"""A fake clock and sleeper, and the request policy that uses them."""

# Standard libraries
# None

# Third-party packages
import pytest
from aocd.utils import http

# Local application
# None

__all__ = ["fake_clock", "fake_sleeper", "real_policy"]


class FakeClock:
    """A monotonic clock that only moves when the test advances it."""

    def __init__(self, *, start: float = 0.0) -> None:
        """Start the clock at ``start`` seconds."""
        self._now = start

    def now(self) -> float:
        """Return the current time in seconds."""
        return self._now

    def advance(self, seconds: float) -> None:
        """Move the clock forward by ``seconds``."""
        self._now += seconds


class FakeSleeper:
    """A waiting function that records each wait and advances a ``FakeClock``."""

    def __init__(self, *, clock: FakeClock) -> None:
        """Wait on ``clock``: every call moves it forward and is recorded."""
        self._clock = clock
        self.waits: list[float] = []

    @property
    def total(self) -> float:
        """The total time waited so far."""
        return sum(self.waits)

    def __call__(self, seconds: float) -> None:
        """Record a wait of ``seconds`` and advance the clock; never sleeps."""
        self.waits.append(seconds)
        self._clock.advance(seconds)


@pytest.fixture
def fake_clock() -> FakeClock:
    """Return a clock at zero that only the test moves."""
    return FakeClock()


@pytest.fixture
def fake_sleeper(fake_clock: FakeClock) -> FakeSleeper:
    """Return a sleeper that records waits and advances ``fake_clock``."""
    return FakeSleeper(clock=fake_clock)


@pytest.fixture
def real_policy(
    request: pytest.FixtureRequest, fake_clock: FakeClock, fake_sleeper: FakeSleeper
) -> object:
    """Install the real policy on aocd's client with the fake clock and sleeper.

    The gap and the contact come from the settings files of the test's data folder, as
    in a real run; only time is fake. The fake site stubs the client's limiter, so it is
    set up first and the real limiter is installed over that stub.
    """
    if "fake_advent" in request.fixturenames:
        request.getfixturevalue("fake_advent")
    from aoc_framework.site import policy  # noqa: PLC0415  # imported when the fixture runs
    from aoc_framework.site.gate import RequestGate  # noqa: PLC0415  # imported when the fixture runs
    from aoc_framework.site.settings import current_settings  # noqa: PLC0415  # imported when the fixture runs

    gate = RequestGate(
        gap_provider=lambda: current_settings().request_gap,
        clock=fake_clock.now,
        sleeper=fake_sleeper,
    )
    return policy.install(client=http, gate=gate)
