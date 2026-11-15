"""Fixtures for the site tests: a fake clock, a fake sleeper, client state, writers.

Nothing in the site tests ever waits for real. A ``FakeSleeper`` is the only way a
test "waits": it records the wait and advances its ``FakeClock``. The autouse
``site_state`` fixture puts aocd's process-wide HTTP client back as it found it, so
a test that installs or changes the request policy leaves no trace.
"""

from typing import TYPE_CHECKING, cast

import pytest
from aocd.utils import http

if TYPE_CHECKING:
    from collections.abc import Generator, MutableMapping


def client_headers() -> MutableMapping[str, str]:
    """Return the (mutable) default headers of aocd's HTTP client."""
    return cast("MutableMapping[str, str]", http.pool_manager.headers)


@pytest.fixture(autouse=True)
def site_state(preserved_client_state) -> Generator[None]:
    """Leave aocd's HTTP client and the cached settings as each test found them."""
    from framework.site.settings import reset_settings_cache  # noqa: PLC0415

    reset_settings_cache()
    with preserved_client_state():
        yield
    reset_settings_cache()
