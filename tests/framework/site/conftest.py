"""Fixtures for the site tests: a fake clock, a fake sleeper, client state, writers.

Nothing in the site tests ever waits for real. A ``FakeSleeper`` is the only way a
test "waits": it records the wait and advances its ``FakeClock``. The autouse
``site_state`` fixture puts aocd's process-wide HTTP client back as it found it, so
a test that installs or changes the request policy leaves no trace.
"""

import contextlib
import json
from typing import TYPE_CHECKING, cast

import pytest
from aocd.utils import http

if TYPE_CHECKING:
    from collections.abc import Callable, Generator, Mapping, MutableMapping
    from pathlib import Path

FILE_MODE = 0o600
USER_AGENT = "User-Agent"
LIMITER = "_limiter"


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


def client_headers() -> MutableMapping[str, str]:
    """Return the (mutable) default headers of aocd's HTTP client."""
    return cast("MutableMapping[str, str]", http.pool_manager.headers)


@contextlib.contextmanager
def _preserved_client_state() -> Generator[None]:
    """Restore aocd's HTTP client header and limiter when the block ends."""
    headers = client_headers()
    saved_agent = headers.get(USER_AGENT)
    had_limiter = LIMITER in http.__dict__
    saved_limiter = http.__dict__.get(LIMITER)
    try:
        yield
    finally:
        if saved_agent is None:
            headers.pop(USER_AGENT, None)
        else:
            headers[USER_AGENT] = saved_agent
        if had_limiter:
            http.__dict__[LIMITER] = saved_limiter
        else:
            http.__dict__.pop(LIMITER, None)


@pytest.fixture
def preserved_client_state() -> Callable[[], contextlib.AbstractContextManager[None]]:
    """Return the context manager that restores aocd's client state on exit."""
    return _preserved_client_state


@pytest.fixture(autouse=True)
def site_state() -> Generator[None]:
    """Leave aocd's HTTP client and the cached settings as each test found them."""
    from framework.site.settings import reset_settings_cache  # noqa: PLC0415

    reset_settings_cache()
    with _preserved_client_state():
        yield
    reset_settings_cache()


@pytest.fixture
def fake_clock() -> FakeClock:
    """Return a clock at zero that only the test moves."""
    return FakeClock()


@pytest.fixture
def fake_sleeper(fake_clock: FakeClock) -> FakeSleeper:
    """Return a sleeper that records waits and advances ``fake_clock``."""
    return FakeSleeper(clock=fake_clock)


def _write_private_json(path: Path, data: Mapping[str, object]) -> Path:
    """Write ``data`` as JSON, readable by its owner only, and return the path."""
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    path.chmod(FILE_MODE)
    return path


@pytest.fixture
def write_config() -> Callable[..., Path]:
    """Return a function that writes ``config.json`` with the given keys."""

    def write(data_dir: Path, **values: object) -> Path:
        return _write_private_json(data_dir / "config.json", values)

    return write


@pytest.fixture
def write_account() -> Callable[..., Path]:
    """Return a function that adds an account record to ``users.json`` by hand.

    It writes the file directly, so it does not depend on the store code that later
    slices of the feature change.
    """

    def write(
        data_dir: Path,
        name: str,
        account_id: str,
        *,
        wait_limit: object = None,
    ) -> Path:
        path = data_dir / "users.json"
        records = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}
        record: dict[str, object] = {
            "provider": "github",
            "account_name": name,
            "account_id": account_id,
        }
        if wait_limit is not None:
            record["wait_limit"] = wait_limit
        records[name] = record
        return _write_private_json(path, records)

    return write
