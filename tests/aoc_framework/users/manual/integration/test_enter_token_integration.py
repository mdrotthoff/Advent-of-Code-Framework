"""Integration tests: token entry with real files, meeting ``sign_in`` (feature 004)."""

from __future__ import annotations

# Standard libraries
from typing import TYPE_CHECKING

# Third-party packages
import pytest

# Local application
from aoc_framework.users.acquire import sign_in
from aoc_framework.users.errors import DuplicateTokenError
from aoc_framework.users.registration import Outcome

if TYPE_CHECKING:
    from collections.abc import Callable

    from tests.support.entry_kit import EntryKit
    from tests.support.users_cli import FakeDriverFactory, FakeSleep

FIRST = "t0k3n0ne0123456789"
SECOND = "t0k3ntw00123456789"
OCTOCAT = "github.octocat.1001"
SAM = "google.Sam Doe.1002"


@pytest.mark.integration
def test_two_accounts_are_created_and_a_refused_duplicate_changes_nothing(
    entry: EntryKit, read_accounts: Callable[[], dict[str, object]]
) -> None:
    """Show that two accounts are created and a refused duplicate changes nothing."""
    # Arrange
    entry.knows(FIRST, OCTOCAT)
    entry.knows(SECOND, SAM)
    one = entry.enter(FIRST)
    two = entry.enter(SECOND)
    before = (entry.directory / "accounts.json").read_bytes()
    entry.knows(SECOND, OCTOCAT)  # the site now says the second token is octocat's

    # Act / Assert
    with pytest.raises(DuplicateTokenError):
        entry.enter(SECOND)

    assert [one.name, two.name] == ["github-octocat", "google-sam-doe"]
    assert sorted(read_accounts()) == ["github-octocat", "google-sam-doe"]
    assert (entry.directory / "accounts.json").read_bytes() == before


@pytest.mark.integration
def test_token_entry_and_sign_in_meet_in_one_entry(
    entry: EntryKit,
    fake_driver_factory: FakeDriverFactory,
    fake_sleep: FakeSleep,
    read_accounts: Callable[[], dict[str, object]],
) -> None:
    """Show that token entry and sign in meet in one entry."""
    # Arrange
    entry.knows(FIRST, OCTOCAT)
    created = entry.enter(FIRST)
    entry.knows(SECOND, OCTOCAT)
    fake_driver_factory.sign_in(token=SECOND)

    # Act
    replaced = sign_in(
        driver_factory=fake_driver_factory,
        sleep=fake_sleep,
        owner_of=entry.owner_of,
    )

    # Assert
    assert created.outcome is Outcome.CREATED
    assert (replaced.name, replaced.outcome) == (created.name, Outcome.TOKEN_REPLACED)
    entries = read_accounts()
    assert list(entries) == [created.name]
    assert entries[created.name]["token"] == SECOND  # pyrefly: ignore[bad-index]  # read_accounts returns the raw document as dict[str, object]
