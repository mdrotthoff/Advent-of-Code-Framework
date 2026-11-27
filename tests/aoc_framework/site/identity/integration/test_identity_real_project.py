"""Integration tests: the identification of the real project reaches the wire."""

import tomllib
from pathlib import Path

import pytest
from aocd.utils import http

from aoc_framework.site.identity import (
    DEFAULT_CONTACT_EMAIL,
    project_identity,
    user_agent,
)
from aoc_framework.users._aocd import aocd_get_owner

REPO_ROOT = Path(__file__).resolve().parents[5]


@pytest.mark.integration
def test_the_real_project_file_gives_the_documented_identification() -> None:
    project = tomllib.loads((REPO_ROOT / "pyproject.toml").read_text(encoding="utf-8"))
    name, version = project_identity()

    assert (name, version) == (
        project["project"]["name"],
        project["project"]["version"],
    )
    assert user_agent(contact_email=DEFAULT_CONTACT_EMAIL) == (
        f"{name}/{version} ({DEFAULT_CONTACT_EMAIL})"
    )
    assert user_agent(contact_email=DEFAULT_CONTACT_EMAIL) == (
        "advent-of-code/0.1.0 (drotthoff@gmail.com)"
    )


@pytest.mark.integration
@pytest.mark.usefixtures("configured_data_dir", "real_policy")
def test_the_same_text_reaches_a_request_through_the_real_client(
    fake_advent, account_a
) -> None:
    fake_advent.register(account_a)

    aocd_get_owner(account_a.token)

    assert fake_advent.user_agents() == [
        user_agent(contact_email=DEFAULT_CONTACT_EMAIL)
    ]
    assert http.pool_manager.headers["User-Agent"] == fake_advent.user_agents()[0]
    assert account_a.token not in fake_advent.user_agents()[0]
