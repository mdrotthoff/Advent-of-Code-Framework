"""Shared fixtures for the multi-user support tests.

The ``aocd_state`` fixture keeps every test independent of aocd's process-wide
state, so the tests are safe under pytest-xdist and in random order.
"""

import logging
import os
import sys
from typing import TYPE_CHECKING

import pytest

from framework.users import errors
from framework.users.redaction import TOKEN_FILTER

if TYPE_CHECKING:
    from collections.abc import Iterator
    from pathlib import Path

AOCD_ENV_VARS = ("AOCD_DIR", "AOCD_CONFIG_DIR")
AOCD_MODULE_CONSTANTS = {
    "aocd.models": ("AOCD_DATA_DIR", "AOCD_CONFIG_DIR"),
    "aocd.cookies": ("AOCD_CONFIG_DIR",),
    "aocd.runner": ("AOCD_CONFIG_DIR",),
}
FULL_TOKEN = "53616c7465645f5f0123456789abcdef"  # made-up value, not a real token


def aocd_loggers() -> list[logging.Logger]:
    """Return the ``aocd`` logger and every ``aocd.*`` logger that exists right now."""
    names = {"aocd"}
    names.update(
        name for name in logging.root.manager.loggerDict if name.startswith("aocd.")
    )
    return [logging.getLogger(name) for name in sorted(names)]


@pytest.fixture
def aoc_data_dir(tmp_path: Path) -> Path:
    """Return an empty temporary directory standing in for ``aoc-data/``."""
    path = tmp_path / "aoc-data"
    path.mkdir()
    return path


@pytest.fixture(autouse=True)
def aocd_state() -> Iterator[None]:
    """Save and restore all aocd process-wide state around each test."""
    saved_env = {name: os.environ.get(name) for name in AOCD_ENV_VARS}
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
    for (module_name, constant), value in saved_constants.items():
        setattr(sys.modules[module_name], constant, value)
    if models:
        models.User._token2id = saved_memo  # noqa: SLF001  # restoring upstream class state
    for logger in aocd_loggers():
        logger.filters[:] = saved_filters.get(logger.name, [])
    TOKEN_FILTER.clear()


@pytest.fixture
def full_token() -> str:
    """Return a made-up full-length token used to prove it never leaks."""
    return FULL_TOKEN


@pytest.fixture
def error_cases() -> list[tuple[type[errors.UserError], dict[str, object], list[str]]]:
    """Return ``(error class, keyword arguments, required substrings)`` per error."""
    return [
        (
            errors.InvalidUserNameError,
            {"name": "Alex", "reason": "upper case"},
            ["Alex", "upper case", "^[a-z][a-z0-9_-]{0,31}$"],
        ),
        (errors.UserExistsError, {"name": "alex"}, ["alex", "replace_token"]),
        (
            errors.UnknownUserError,
            {"name": "ghost", "known": ["alex", "sam"]},
            ["ghost", "alex", "sam"],
        ),
        (errors.DuplicateTokenError, {"name": "sam", "other": "alex"}, ["sam", "alex"]),
        (
            errors.MissingTokenError,
            {"name": "alex"},
            ["alex", "refresh_token(name='alex')"],
        ),
        (
            errors.ExpiredTokenError,
            {"name": "alex", "token": FULL_TOKEN},
            ["alex", "...cdef", "refresh_token(name='alex')"],
        ),
        (
            errors.AccountNotRecordedError,
            {"name": "alex"},
            ["alex", "check_token(name='alex')"],
        ),
        (
            errors.AccountMismatchError,
            {"name": "alex", "recorded": "github/octocat", "found": "google/sam"},
            ["alex", "github/octocat", "google/sam", "allow_owner_change"],
        ),
        (
            errors.DamagedTokenFileError,
            {"path": "aoc-data/tokens.json"},
            ["aoc-data/tokens.json", "unchanged"],
        ),
        (
            errors.LockTimeoutError,
            {"path": "aoc-data/.tokens.lock", "seconds": 5.0},
            ["aoc-data/.tokens.lock", "5", "Nothing was changed"],
        ),
        (errors.NotInteractiveError, {}, ["interactive terminal"]),
        (errors.NoDisplayError, {}, ["display", "DISPLAY"]),
        (
            errors.LoginTimeoutError,
            {"name": "alex", "seconds": 300.0},
            ["alex", "300", "nothing was stored", "refresh_token(name='alex')"],
        ),
        (
            errors.BrowserStartError,
            {"detail": "geckodriver missing"},
            ["geckodriver missing", "nothing was stored"],
        ),
        (
            errors.BrowserClosedError,
            {"name": "alex"},
            ["alex", "nothing was stored", "refresh_token(name='alex')"],
        ),
        (
            errors.VerificationUnavailableError,
            {"name": "alex"},
            ["alex", "nothing was stored"],
        ),
        (
            errors.AccountAlreadyRegisteredError,
            {"name": "sam", "existing": "alex"},
            ["sam", "alex", "nothing was stored"],
        ),
    ]
