"""Integration tests: ``sign_in`` with real files, a fake browser and a fake site."""

from __future__ import annotations

# Standard libraries
from typing import TYPE_CHECKING

# Third-party packages
import pytest

# Local application
from aoc_framework.users.acquire import refresh_token
from aoc_framework.users.registration import Outcome

if TYPE_CHECKING:
    from collections.abc import Callable, Mapping
    from pathlib import Path

    from tests.support.sign_in_kit import SignInKit

TOKENS = ["t0k3n0ne0123456789", "t0k3ntw00123456789", "t0k3nthr33123456789"]


@pytest.mark.integration
def test_accounts_at_three_providers_get_their_own_names_and_entries(
    kit: SignInKit, read_accounts: Callable[[], dict[str, object]]
) -> None:
    """Show that accounts at three providers get their own names and entries."""
    # Arrange
    one = kit.sign(token=TOKENS[0], owner="github.mdrotthoff.1001")
    two = kit.sign(token=TOKENS[1], owner="reddit.drotthoff.1002")

    # Act
    three = kit.sign(token=TOKENS[2], owner="google.David Rotthoff.1003")

    # Assert
    assert [one.name, two.name, three.name] == [
        "github-mdrotthoff",
        "reddit-drotthoff",
        "google-david-rotthoff",
    ]
    assert sorted(read_accounts()) == sorted([one.name, two.name, three.name])


@pytest.mark.integration
def test_the_same_account_again_replaces_the_token_and_keeps_one_entry(
    kit: SignInKit, read_accounts: Callable[[], dict[str, object]]
) -> None:
    """Show that the same account again replaces the token and keeps one entry."""
    # Arrange
    first = kit.sign(token=TOKENS[0], owner="github.mdrotthoff.1001")

    # Act
    second = kit.sign(token=TOKENS[1], owner="github.mdrotthoff2.1001")

    # Assert
    assert second.name == first.name
    assert second.outcome is Outcome.TOKEN_REPLACED
    entries = read_accounts()
    assert list(entries) == ["github-mdrotthoff"]
    assert entries["github-mdrotthoff"]["token"] == TOKENS[1]  # pyrefly: ignore[bad-index]  # read_accounts returns the raw document as dict[str, object]
    assert entries["github-mdrotthoff"]["account_name"] == "mdrotthoff2"  # pyrefly: ignore[bad-index]  # read_accounts returns the raw document as dict[str, object]


@pytest.mark.integration
def test_two_accounts_with_the_same_name_get_an_id_suffix(
    kit: SignInKit, read_accounts: Callable[[], dict[str, object]]
) -> None:
    """Show that two accounts with the same name get an id suffix."""
    # Arrange
    first = kit.sign(token=TOKENS[0], owner="github.octocat.1001")

    # Act
    second = kit.sign(token=TOKENS[1], owner="github.octocat.2002")

    # Assert
    assert (first.name, second.name) == ("github-octocat", "github-octocat-2002")
    assert sorted(read_accounts()) == ["github-octocat", "github-octocat-2002"]


@pytest.mark.integration
def test_refresh_of_an_existing_account_changes_only_its_entry(
    kit: SignInKit,
    write_accounts: Callable[[Mapping[str, Mapping[str, object]]], Path],
    read_accounts: Callable[[], dict[str, object]],
) -> None:
    """Show that refresh of an existing account changes only its entry."""
    # Arrange
    alex = {
        "token": TOKENS[0],
        "provider": "github",
        "account_name": "o",
        "account_id": "1001",
    }
    sam = {
        "token": TOKENS[2],
        "provider": "google",
        "account_name": "s",
        "account_id": "9",
    }
    write_accounts({"alex": alex, "sam": sam})
    kit.prepare(token=TOKENS[1], owner="github.o.1001")

    # Act
    refresh_token(
        name="alex",
        driver_factory=kit.factory,
        sleep=kit.sleep,
        owner_of=kit.owner_of,
    )

    # Assert
    entries = read_accounts()
    assert entries["sam"] == sam
    assert entries["alex"]["token"] == TOKENS[1]  # pyrefly: ignore[bad-index]  # read_accounts returns the raw document as dict[str, object]
