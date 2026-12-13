"""Smoke tests proving the async and time-travel plugins are active."""

import asyncio
import datetime as dt

import pytest
import time_machine


@pytest.mark.infrastructure
@pytest.mark.asyncio
async def test_async_tests_are_awaited() -> None:
    await asyncio.sleep(0)


@pytest.mark.infrastructure
@time_machine.travel(dt.datetime(2025, 12, 1, 5, 0, tzinfo=dt.UTC), tick=False)
def test_clock_can_be_frozen() -> None:
    assert dt.datetime.now(tz=dt.UTC) == dt.datetime(2025, 12, 1, 5, 0, tzinfo=dt.UTC)
