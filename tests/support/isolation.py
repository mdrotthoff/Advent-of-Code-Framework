"""Autouse fixtures that keep each test independent of process-wide state."""

from __future__ import annotations

# Standard libraries
import contextlib
import logging
import os
import sys
import tempfile
from dataclasses import replace
from typing import TYPE_CHECKING, cast

# Third-party packages
import pytest
from aocd.utils import http

# Local application
from aoc_framework.users import paths
from aoc_framework.users.redaction import TOKEN_FILTER

if TYPE_CHECKING:
    from collections.abc import Callable, Generator, Iterator, MutableMapping


__all__ = [
    "aocd_state",
    "isolated_places",
    "preserved_client_state",
    "quiet_policy",
    "site_state",
]


AOCD_ENV_VARS = ("AOCD_DIR", "AOCD_CONFIG_DIR")


FRAMEWORK_ENV_VAR = "AOC_FRAMEWORK_DATA_DIR"


AOCD_MODULE_CONSTANTS = {
    "aocd.models": ("AOCD_DATA_DIR", "AOCD_CONFIG_DIR"),
    "aocd.cookies": ("AOCD_CONFIG_DIR",),
    "aocd.runner": ("AOCD_CONFIG_DIR",),
}


def aocd_loggers() -> list[logging.Logger]:
    """Return the ``aocd`` logger and every ``aocd.*`` logger that exists right now."""
    names = {"aocd"}
    names.update(
        name for name in logging.root.manager.loggerDict if name.startswith("aocd.")
    )
    return [logging.getLogger(name) for name in sorted(names)]


USER_AGENT = "User-Agent"


LIMITER = "_limiter"


@contextlib.contextmanager
def _preserved_client_state() -> Generator[None]:
    """Put aocd's HTTP client back as it was found: header mapping, agent, limiter."""
    pool = http.pool_manager
    saved_headers = cast("MutableMapping[str, str]", pool.headers)
    saved_entries = dict(saved_headers)
    had_limiter = LIMITER in http.__dict__
    saved_limiter = http.__dict__.get(LIMITER)
    try:
        yield
    finally:
        pool.headers = saved_headers
        saved_headers.clear()
        saved_headers.update(saved_entries)
        if had_limiter:
            http.__dict__[LIMITER] = saved_limiter
        else:
            http.__dict__.pop(LIMITER, None)


@pytest.fixture
def preserved_client_state() -> Callable[[], contextlib.AbstractContextManager[None]]:
    """Return the context manager that restores aocd's client state on exit."""
    return _preserved_client_state


@pytest.fixture(autouse=True)
def aocd_state() -> Iterator[None]:
    """Save and restore all aocd process-wide state around each test.

    The chosen data folder (the private record of ``configure_aocd`` and the variable
    ``AOC_FRAMEWORK_DATA_DIR``) is cleared at the start, so an exported variable on a
    developer's machine can never change a test, and restored afterwards.
    """
    saved_env = {
        name: os.environ.get(name) for name in (*AOCD_ENV_VARS, FRAMEWORK_ENV_VAR)
    }
    saved_record = paths._CONFIGURED  # the record is private on purpose
    paths._CONFIGURED = None
    os.environ.pop(FRAMEWORK_ENV_VAR, None)
    saved_constants = {
        (module_name, constant): getattr(sys.modules[module_name], constant)
        for module_name, constants in AOCD_MODULE_CONSTANTS.items()
        if module_name in sys.modules
        for constant in constants
    }
    models = sys.modules.get("aocd.models")
    saved_memo = getattr(models.User, "_token2id", None) if models else None
    saved_filters = {logger.name: list(logger.filters) for logger in aocd_loggers()}
    yield
    for name, value in saved_env.items():
        if value is None:
            os.environ.pop(name, None)
        else:
            os.environ[name] = value
    paths._CONFIGURED = saved_record
    for (module_name, constant), value in saved_constants.items():
        setattr(sys.modules[module_name], constant, value)
    if models:
        models.User._token2id = saved_memo  # restoring upstream class state
    for logger in aocd_loggers():
        logger.filters[:] = saved_filters.get(logger.name, [])
    TOKEN_FILTER.clear()


@pytest.fixture(autouse=True)
def quiet_policy(request: pytest.FixtureRequest) -> Generator[None]:
    """Give every test a request policy that never waits and never reads a file.

    The policy is installed on aocd's client when the gateway is imported, with the real
    clock and the real settings files. A test that does not ask for ``real_policy``
    runs under a gate with a gap of zero and fixed settings instead, so no test waits
    for real or creates ``config.json`` (SC-009); the client is restored afterwards.
    """
    with _preserved_client_state():
        if "real_policy" not in request.fixturenames:
            from aoc_framework.site import policy  # noqa: PLC0415  # imported when the fixture runs
            from aoc_framework.site.settings import DEFAULTS  # noqa: PLC0415  # imported when the fixture runs

            quiet = replace(DEFAULTS, request_gap=0.0)
            policy.install(client=http, settings_source=lambda: quiet)
        yield


def client_headers() -> MutableMapping[str, str]:
    """Return the (mutable) default headers of aocd's HTTP client."""
    return cast("MutableMapping[str, str]", http.pool_manager.headers)


@pytest.fixture(autouse=True)
def site_state(
    preserved_client_state: Callable[[], contextlib.AbstractContextManager[None]],
) -> Generator[None]:
    """Leave aocd's HTTP client and the cached settings as each test found them."""
    from aoc_framework.site.settings import reset_settings_cache  # noqa: PLC0415  # imported when the fixture runs

    reset_settings_cache()
    with preserved_client_state():
        yield
    reset_settings_cache()


@pytest.fixture(autouse=True)
def isolated_places(
    tmp_path_factory: pytest.TempPathFactory, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Point the home folder and the system temp folder at throwaway folders.

    A test that fails after starting a session never reaches its cleanup. Without
    this, the profile it created would stay in the real ``/tmp`` or
    ``~/snap/firefox/common``.
    """
    base = tmp_path_factory.mktemp("isolated")
    (base / "home").mkdir()
    (base / "system-temp").mkdir()
    monkeypatch.setenv("HOME", str(base / "home"))
    monkeypatch.setattr(tempfile, "tempdir", str(base / "system-temp"))
