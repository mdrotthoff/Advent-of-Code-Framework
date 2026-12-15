"""Self-tests of the site test fixtures: fake clock, fake sleeper, state, writers."""

from __future__ import annotations

# Standard libraries
import json
import stat
from typing import TYPE_CHECKING, cast

# Third-party packages
import pytest
from aocd.utils import http

# Local application
# None

if TYPE_CHECKING:
    from collections.abc import Callable, MutableMapping
    from contextlib import AbstractContextManager
    from pathlib import Path

    from tests.support.clocks import FakeClock, FakeSleeper


@pytest.mark.unit
def test_the_fake_clock_starts_at_zero_and_only_moves_when_advanced(
    fake_clock: FakeClock,
) -> None:
    """Show that the fake clock starts at zero and only moves when advanced."""
    # Act / Assert
    assert fake_clock.now() == 0.0

    fake_clock.advance(2.5)
    fake_clock.advance(0.5)

    assert fake_clock.now() == 3.0


@pytest.mark.unit
def test_the_fake_sleeper_records_each_wait_and_advances_its_clock(
    fake_clock: FakeClock, fake_sleeper: FakeSleeper
) -> None:
    """Show that the fake sleeper records each wait and advances its clock."""
    # Arrange
    fake_sleeper(1.5)

    # Act
    fake_sleeper(2.0)

    # Assert
    assert fake_sleeper.waits == [1.5, 2.0]
    assert fake_clock.now() == 3.5
    assert fake_sleeper.total == 3.5


@pytest.mark.unit
def test_the_fake_sleeper_never_really_sleeps(fake_sleeper: FakeSleeper) -> None:
    """Show that the fake sleeper never really sleeps."""
    # Arrange
    import time  # noqa: PLC0415  # imported when the test runs

    before = time.monotonic()

    # Act
    fake_sleeper(3600.0)

    # Assert
    assert time.monotonic() - before < 1.0


@pytest.mark.unit
def test_preserved_client_state_restores_an_instance_limiter_and_the_header(
    preserved_client_state: Callable[[], AbstractContextManager[None]],
) -> None:
    """Show that preserved client state restores an instance limiter and the header."""
    # Arrange
    headers = cast("MutableMapping[str, str]", http.pool_manager.headers)
    original_header = headers["User-Agent"]
    marker = lambda: None  # noqa: E731  # a stand-in limiter
    http.__dict__["_limiter"] = marker

    # Act
    with preserved_client_state():
        http.__dict__["_limiter"] = lambda: "changed"
        headers["User-Agent"] = "changed"

    # Assert
    assert http.__dict__["_limiter"] is marker
    assert headers["User-Agent"] == original_header
    del http.__dict__["_limiter"]


@pytest.mark.unit
def test_preserved_client_state_removes_a_limiter_the_instance_did_not_have(
    preserved_client_state: Callable[[], AbstractContextManager[None]],
) -> None:
    """Show that preserved client state removes a limiter the instance did not have."""
    # Arrange
    http.__dict__.pop("_limiter", None)

    # Act
    with preserved_client_state():
        http.__dict__["_limiter"] = lambda: None

    # Assert
    assert "_limiter" not in http.__dict__


@pytest.mark.unit
def test_write_config_writes_the_values_owner_only(
    write_config: Callable[..., Path], tmp_path: Path
) -> None:
    """Show that write config writes the values owner only."""
    # Act
    path = write_config(tmp_path, request_gap=3.0, contact_email="")

    # Assert
    assert json.loads(path.read_text(encoding="utf-8")) == {
        "request_gap": 3.0,
        "contact_email": "",
    }
    assert path == tmp_path / "config.json"
    assert stat.S_IMODE(path.stat().st_mode) == 0o600


@pytest.mark.unit
def test_write_account_adds_a_valid_record_with_an_optional_wait_limit(
    write_account: Callable[..., Path], tmp_path: Path
) -> None:
    """Show that write account adds a valid record with an optional wait limit."""
    # Act
    write_account(tmp_path, "casey", "1111111", wait_limit=60.0)
    path = write_account(tmp_path, "robin", "2222222")

    # Assert
    document = json.loads(path.read_text(encoding="utf-8"))
    assert document["format"] == 1
    records = document["accounts"]
    assert records["casey"] == {
        "token": "",
        "provider": "github",
        "account_name": "casey",
        "account_id": "1111111",
        "wait_limit": 60.0,
    }
    assert "wait_limit" not in records["robin"]
    assert stat.S_IMODE(path.stat().st_mode) == 0o600
