"""The request gate: at least a minimum gap between any two requests (FR-003, FR-004).

One gate serves every user and every thread of the running program. A caller reserves
its slot while holding a lock (so no two callers can ever be given the same slot), then
leaves the lock and waits for its slot, so waiting never blocks another caller from
reserving the slot after it. The gap is read from a provider on every call, so a change
of the setting applies to the next request.

Like ``policy``, this module imports only the standard library (research R-08).
"""

# Standard libraries
import math
import threading
import time
from collections.abc import Callable

# Third-party packages
# None

# Local application
# None


def _real_sleep(seconds: float) -> None:
    """Sleep for real; looked up on every call so tests can replace ``time.sleep``."""
    time.sleep(seconds)


class RequestGate:
    """Spaces calls at least ``gap`` seconds apart, across threads."""

    # Initialization
    def __init__(
        self,
        gap_provider: Callable[[], float],
        clock: Callable[[], float] = time.monotonic,
        sleeper: Callable[[float], None] = _real_sleep,
    ) -> None:
        """Describe the gate.

        Args:
            gap_provider: Returns the current gap in seconds; called on every wait.
            clock: A monotonic clock in seconds (the wall clock could move backwards).
            sleeper: Waits for the given number of seconds; tests inject a fake.
        """
        self._gap_provider = gap_provider
        self._clock = clock
        self._sleeper = sleeper
        self._lock = threading.Lock()
        self._next_allowed = -math.inf

    # Public methods
    def wait(self) -> None:
        """Block until a request may be sent; the first call never waits."""
        gap = self._gap_provider()
        with self._lock:
            now = self._clock()
            start = max(now, self._next_allowed)
            self._next_allowed = start + gap
        delay = start - now
        if delay > 0:  # outside the lock: other callers can reserve later slots
            self._sleeper(delay)
