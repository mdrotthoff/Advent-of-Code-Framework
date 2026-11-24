"""Self-tests of the site test fixtures: fake clock, fake sleeper, state, writers."""

import json
import stat
from typing import TYPE_CHECKING, cast

import pytest
from aocd.utils import http

if TYPE_CHECKING:
    from collections.abc import MutableMapping
    from pathlib import Path


@pytest.mark.unit
def test_the_fake_clock_starts_at_zero_and_only_moves_when_advanced(fake_clock) -> None:
    assert fake_clock.now() == 0.0

    fake_clock.advance(2.5)
    fake_clock.advance(0.5)

    assert fake_clock.now() == 3.0


@pytest.mark.unit
def test_the_fake_sleeper_records_each_wait_and_advances_its_clock(
    fake_clock, fake_sleeper
) -> None:
    fake_sleeper(1.5)
    fake_sleeper(2.0)

    assert fake_sleeper.waits == [1.5, 2.0]
    assert fake_clock.now() == 3.5
    assert fake_sleeper.total == 3.5


@pytest.mark.unit
def test_the_fake_sleeper_never_really_sleeps(fake_sleeper) -> None:
    import time  # noqa: PLC0415

    before = time.monotonic()
    fake_sleeper(3600.0)

    assert time.monotonic() - before < 1.0


@pytest.mark.unit
def test_preserved_client_state_restores_an_instance_limiter_and_the_header(
    preserved_client_state,
) -> None:
    headers = cast("MutableMapping[str, str]", http.pool_manager.headers)
    original_header = headers["User-Agent"]
    marker = lambda: None  # noqa: E731
    http.__dict__["_limiter"] = marker

    with preserved_client_state():
        http.__dict__["_limiter"] = lambda: "changed"
        headers["User-Agent"] = "changed"

    assert http.__dict__["_limiter"] is marker
    assert headers["User-Agent"] == original_header
    del http.__dict__["_limiter"]


@pytest.mark.unit
def test_preserved_client_state_removes_a_limiter_the_instance_did_not_have(
    preserved_client_state,
) -> None:
    http.__dict__.pop("_limiter", None)

    with preserved_client_state():
        http.__dict__["_limiter"] = lambda: None

    assert "_limiter" not in http.__dict__


@pytest.mark.unit
def test_write_config_writes_the_values_owner_only(
    write_config, tmp_path: Path
) -> None:
    path = write_config(tmp_path, request_gap=3.0, contact_email="")

    assert json.loads(path.read_text(encoding="utf-8")) == {
        "request_gap": 3.0,
        "contact_email": "",
    }
    assert path == tmp_path / "config.json"
    assert stat.S_IMODE(path.stat().st_mode) == 0o600


@pytest.mark.unit
def test_write_account_adds_a_valid_record_with_an_optional_wait_limit(
    write_account, tmp_path: Path
) -> None:
    write_account(tmp_path, "casey", "1111111", wait_limit=60.0)
    path = write_account(tmp_path, "robin", "2222222")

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
