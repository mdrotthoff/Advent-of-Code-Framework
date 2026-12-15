"""Fixtures for the tests of ``tools/registry_check.py``.

An autouse fixture clears every ``CI_*`` variable and ``REGISTRY_CHECK_TOKEN`` so that a
real job's environment cannot change a test; each test passes its values explicitly.
Tokens are built at run time from pieces, never written as literals.
"""

# Standard libraries
import os
import subprocess
from collections.abc import Callable
from pathlib import Path

# Third-party packages
import pytest

# Local application
# None

NAME = "advent-of-code-framework"
VERSION = "0.3.0"
PROJECT = "7"
COMMIT = "a" * 40


def make_token() -> str:
    """Return a made-up token built at run time."""
    return "tok" + "en-" + "z9" * 8


@pytest.fixture(autouse=True)
def clean_ci_environment(monkeypatch: pytest.MonkeyPatch) -> None:
    """Remove every CI variable and the alternative token from the environment."""
    for name in list(os.environ):
        if name.startswith("CI_") or name == "REGISTRY_CHECK_TOKEN":
            monkeypatch.delenv(name)


@pytest.fixture
def token() -> str:
    """Return the made-up job token."""
    return make_token()


@pytest.fixture
def pyproject(tmp_path: Path) -> Path:
    """Return a project file with the package name and version of the tests."""
    path = tmp_path / "pyproject.toml"
    path.write_text(
        f'[project]\nname = "Advent_of.Code-Framework"\nversion = "{VERSION}"\n',
        encoding="utf-8",
    )
    return path


@pytest.fixture
def make_environment(token: str) -> Callable[..., dict[str, str]]:
    """Return a builder of the environment of a CI job that points at ``api``."""

    def build(api: str, **extra: str) -> dict[str, str]:
        return {
            "CI_API_V4_URL": api,
            "CI_PROJECT_ID": PROJECT,
            "CI_JOB_TOKEN": token,
            **extra,
        }

    return build


@pytest.fixture
def remote_repo(tmp_path: Path) -> tuple[Path, str]:
    """Return a local repository on branch ``main`` and its tip commit id."""
    path = tmp_path / "remote"
    path.mkdir()
    environment = {
        **{k: v for k, v in os.environ.items() if not k.startswith("GIT_")},
        "GIT_CONFIG_GLOBAL": os.devnull,
        "GIT_CONFIG_SYSTEM": os.devnull,
        "GIT_AUTHOR_NAME": "A",
        "GIT_AUTHOR_EMAIL": "a@example.org",
        "GIT_COMMITTER_NAME": "A",
        "GIT_COMMITTER_EMAIL": "a@example.org",
    }
    for args in (
        ["init", "-q", "-b", "main"],
        ["commit", "-q", "--allow-empty", "-m", "one"],
    ):
        subprocess.run(  # noqa: S603  # fixed test commands
            ["git", "-C", str(path), *args],  # noqa: S607  # git is found on PATH
            check=True,
            env=environment,
            capture_output=True,
        )
    tip = subprocess.run(  # noqa: S603  # fixed test command
        ["git", "-C", str(path), "rev-parse", "HEAD"],  # noqa: S607  # git is found on PATH
        check=True,
        env=environment,
        capture_output=True,
        text=True,
    ).stdout.strip()
    return path, tip
