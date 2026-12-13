"""Fixtures for the multi-user support tests.

The generic aocd-state, fake-owner and loopback-server fixtures are defined in
``tests/support`` and registered by ``tests/aoc_framework/conftest.py``; the sign-in
fakes and the shared user steps are registered here.
"""

from typing import TYPE_CHECKING

import pytest
from tests.support.steps.users import *  # noqa: F403
from tests.support.users_cli import *  # noqa: F403

from aoc_framework.users import errors

if TYPE_CHECKING:
    from pathlib import Path


FULL_TOKEN = "53616c7465645f5f0123456789abcdef"  # made-up value, not a real token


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
        (errors.UserExistsError, {"name": "alex"}, ["alex", "sign_in"]),
        (
            errors.DataFolderNotFoundError,
            {},
            ["configure_aocd(data_dir=...)", "AOC_FRAMEWORK_DATA_DIR", "absolute"],
        ),
        (
            errors.DataFolderRejectedError,
            {
                "source": "AOC_FRAMEWORK_DATA_DIR",
                "folder": "data",
                "reason": "not an absolute path (empty, relative or home-relative)",
            },
            [
                "'data'",
                "AOC_FRAMEWORK_DATA_DIR",
                "not an absolute path",
                "absolute path",
            ],
        ),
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
        (
            errors.NotInteractiveError,
            {"operation": "refresh_token"},
            ["interactive terminal"],
        ),
        (
            errors.NoDisplayError,
            {"operation": "refresh_token"},
            ["display", "DISPLAY"],
        ),
        (
            errors.LoginTimeoutError,
            {"name": "alex", "seconds": 300.0},
            [
                "alex",
                "300",
                "nothing was stored",
                "refresh_token(name='alex')",
            ],
        ),
        (
            errors.BrowserStartError,
            {"detail": "Firefox exited"},
            ["Firefox exited", "nothing was stored", "plain_firefox_factory"],
        ),
        (
            errors.BrowserClosedError,
            {"name": "alex"},
            [
                "alex",
                "nothing was stored",
                "refresh_token(name='alex')",
            ],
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
        (
            errors.LoginTimeoutError,
            {"name": None, "seconds": 300.0},
            ["300", "nothing was stored", "sign_in()"],
        ),
        (
            errors.BrowserClosedError,
            {"name": None},
            ["closed", "nothing was stored", "sign_in()"],
        ),
        (
            errors.ExpiredTokenError,
            {"name": None, "token": FULL_TOKEN},
            ["...cdef", "nothing was stored", "sign_in()"],
        ),
        (
            errors.VerificationUnavailableError,
            {"name": None},
            ["could not be reached", "nothing was stored"],
        ),
        (
            errors.AccountNotRecordedError,
            {"name": None},
            ["could not be determined", "nothing was stored", "sign_in()"],
        ),
        (
            errors.NameNotDerivableError,
            {"provider": "unknown"},
            ["unknown", "nothing was stored", "github, google, twitter or reddit"],
        ),
        (
            errors.NeedsSignInError,
            {"name": "alex"},
            ["alex", "no verified account", "sign_in()"],
        ),
        (
            errors.NameInUseError,
            {"name": "github-octocat"},
            [
                "github-octocat",
                "no verified account",
                "nothing was stored",
                "remove_user(name='github-octocat')",
            ],
        ),
        (
            errors.NoTokenEnteredError,
            {},
            ["No token was entered", "nothing was stored"],
        ),
    ]


# --- Shared BDD steps and helpers (used by the ``bdd/`` folders under this package) ---


# --- Small files that stand in for Firefox (used by the browser tests) ---


class FileMaker:
    """Creates the small files that stand in for Firefox."""

    @staticmethod
    def script(path: Path) -> Path:
        """Create an executable shell script (a launcher), like ``/usr/bin/firefox``."""
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(b"#!/bin/sh\nexec true\n")
        path.chmod(0o755)
        return path

    @staticmethod
    def binary(path: Path) -> Path:
        """Create an executable file that starts like a real program (ELF header)."""
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(b"\x7fELF" + b"\x00" * 12)
        path.chmod(0o755)
        return path

    @staticmethod
    def link(path: Path, *, target: Path) -> Path:
        """Create a symbolic link ``path`` pointing at ``target``."""
        path.parent.mkdir(parents=True, exist_ok=True)
        path.symlink_to(target)
        return path


@pytest.fixture
def files() -> FileMaker:
    """Return a helper that creates launcher scripts, binaries, and links."""
    return FileMaker()


# --- Scripted hidden prompt (feature 004) ---
