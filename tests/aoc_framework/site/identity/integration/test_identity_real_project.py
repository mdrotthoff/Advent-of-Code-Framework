"""Integration tests: the identification of the real project reaches the wire."""

from __future__ import annotations

# Standard libraries
import tomllib
from pathlib import Path
from typing import TYPE_CHECKING

# Third-party packages
import pytest
from aocd.utils import http

# Local application
from aoc_framework import _about
from aoc_framework.site.identity import (
    DEFAULT_CONTACT_EMAIL,
    project_identity,
    user_agent,
)
from aoc_framework.users._aocd import aocd_get_owner

if TYPE_CHECKING:
    from tests.support.fake_site import FakeAccount, FakeAdvent

REPO_ROOT = Path(__file__).resolve().parents[5]


@pytest.mark.integration
def test_the_real_package_gives_the_documented_identification() -> None:
    """Show that the real package gives the documented identification."""
    # Act
    name, version = project_identity()

    # Assert
    assert (name, version) == (_about.NAME, _about.VERSION)
    assert user_agent(contact_email=DEFAULT_CONTACT_EMAIL) == (
        f"advent-of-code-framework/{version} ({DEFAULT_CONTACT_EMAIL})"
    )


@pytest.mark.integration
def test_the_project_file_holds_the_same_name_and_version() -> None:
    """Show that the project file holds the same name and version."""
    # Act
    project = tomllib.loads((REPO_ROOT / "pyproject.toml").read_text(encoding="utf-8"))

    # Assert
    assert (project["project"]["name"], project["project"]["version"]) == (
        _about.NAME,
        _about.VERSION,
    )


@pytest.mark.integration
@pytest.mark.usefixtures("configured_data_dir", "real_policy")
def test_the_same_text_reaches_a_request_through_the_real_client(
    fake_advent: FakeAdvent, account_a: FakeAccount
) -> None:
    """Show that the same text reaches a request through the real client."""
    # Arrange
    fake_advent.register(account_a)

    # Act
    aocd_get_owner(account_a.token)

    # Assert
    assert fake_advent.user_agents() == [
        user_agent(contact_email=DEFAULT_CONTACT_EMAIL)
    ]
    assert http.pool_manager.headers["User-Agent"] == fake_advent.user_agents()[0]
    assert account_a.token not in fake_advent.user_agents()[0]  # pyrefly: ignore[not-iterable]  # the request was made, so its User-Agent is a str
