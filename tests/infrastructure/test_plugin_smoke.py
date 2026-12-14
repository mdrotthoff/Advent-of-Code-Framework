"""Smoke tests proving the async and time-travel plugins are active."""

# Standard libraries
import asyncio
import datetime as dt

# Third-party packages
import pytest
import time_machine

# Local application
# None


@pytest.mark.infrastructure
@pytest.mark.asyncio
async def test_async_tests_are_awaited() -> None:
    """Show that an async test is awaited."""
    # Act / Assert
    await asyncio.sleep(0)


@pytest.mark.infrastructure
@time_machine.travel(dt.datetime(2025, 12, 1, 5, 0, tzinfo=dt.UTC), tick=False)
def test_clock_can_be_frozen() -> None:
    """Show that clock can be frozen."""
    # Act / Assert
    assert dt.datetime.now(tz=dt.UTC) == dt.datetime(2025, 12, 1, 5, 0, tzinfo=dt.UTC)
