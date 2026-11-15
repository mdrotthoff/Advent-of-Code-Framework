"""Fixtures for the site tests: a fake clock, a fake sleeper, client state, writers.

Nothing in the site tests ever waits for real. A ``FakeSleeper`` is the only way a
test "waits": it records the wait and advances its ``FakeClock``. The autouse
``site_state`` fixture puts aocd's process-wide HTTP client back as it found it, so
a test that installs or changes the request policy leaves no trace.
"""

import json
from typing import TYPE_CHECKING, cast

import pytest
from aocd.utils import http

if TYPE_CHECKING:
    from collections.abc import Callable, Generator, Mapping, MutableMapping
    from pathlib import Path

FILE_MODE = 0o600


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
