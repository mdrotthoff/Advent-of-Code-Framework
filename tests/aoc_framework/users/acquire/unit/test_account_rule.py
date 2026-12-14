"""Unit tests for the account rule applied to a refreshed token (FR-015, SC-004)."""

from __future__ import annotations

# Standard libraries
from typing import TYPE_CHECKING

# Third-party packages
import pytest

# Local application
from aoc_framework.users.acquire import refresh_token
from aoc_framework.users.errors import (
    AccountAlreadyRegisteredError,
    AccountMismatchError,
    AccountNotRecordedError,
    DuplicateTokenError,
    ExpiredTokenError,
    VerificationUnavailableError,
)
from aoc_framework.users.registry import add_user
from aoc_framework.users.store import AccountRecord, AccountStore, TokenStore

if TYPE_CHECKING:
    from collections.abc import Callable
    from pathlib import Path

    from aoc_framework.users.models import AccountDetails
    from tests.support.fake_owner import OwnerFake
    from tests.support.users_cli import FakeDriverFactory, FakeSleep

OLD_TOKEN = "0ld0ld0ld0ld0ld0"
NEW_TOKEN = "n3wn3wn3wn3wn3wn"
OCTOCAT: AccountRecord = {
    "provider": "github",
    "account_name": "octocat",
    "account_id": "111",
}
SAM: AccountRecord = {"provider": "google", "account_name": "sam", "account_id": "222"}


@pytest.fixture
def setup(
    fake_driver_factory: FakeDriverFactory,
    fake_sleep: FakeSleep,
    fake_owner_of: OwnerFake,
    request: pytest.FixtureRequest,
) -> Callable[..., AccountDetails]:
    """Return a function that runs a refresh for alex with the new token."""
    request.getfixturevalue("configured_data_dir")
    request.getfixturevalue("terminal")
    add_user(name="alex", token=OLD_TOKEN)
    fake_driver_factory.sign_in(token=NEW_TOKEN)

    def refresh(*, allow_owner_change: bool = False) -> AccountDetails:
        return refresh_token(
            name="alex",
            allow_owner_change=allow_owner_change,
            driver_factory=fake_driver_factory,
            sleep=fake_sleep,
            owner_of=fake_owner_of,
        )

    return refresh


def token_of(*, directory: Path, name: str = "alex") -> str:
    """Return a stored token."""
    return TokenStore(directory=directory).token_for(name=name)


def account_of(*, directory: Path, name: str = "alex") -> AccountRecord | None:
    """Return a recorded account."""
    return AccountStore(directory=directory).get(name=name)


@pytest.mark.unit
def test_the_first_verified_token_is_stored_and_its_account_recorded(
    setup: Callable[..., AccountDetails],
    configured_data_dir: Path,
    fake_owner_of: OwnerFake,
) -> None:
    """Show that the first verified token is stored and its account recorded."""
    # Arrange
    fake_owner_of.owners[NEW_TOKEN] = "github.octocat.111"

    # Act
    details = setup()

    # Assert
    assert token_of(directory=configured_data_dir) == NEW_TOKEN
    assert account_of(directory=configured_data_dir) == OCTOCAT
    assert details.account_id == "111"
    assert NEW_TOKEN not in repr(details)


@pytest.mark.unit
def test_the_same_account_after_a_rename_is_accepted_and_updated(
    setup: Callable[..., AccountDetails],
    configured_data_dir: Path,
    fake_owner_of: OwnerFake,
) -> None:
    """Show that the same account after a rename is accepted and updated."""
    # Arrange
    AccountStore(directory=configured_data_dir).record_verified(
        name="alex", record=OCTOCAT
    )
    fake_owner_of.owners[NEW_TOKEN] = "github.renamed.111"

    # Act
    setup()

    # Assert
    record = account_of(directory=configured_data_dir)
    assert record is not None
    assert (record["account_name"], record["account_id"]) == ("renamed", "111")
    assert token_of(directory=configured_data_dir) == NEW_TOKEN


@pytest.mark.unit
def test_a_different_account_is_refused_naming_both_and_stores_nothing(
    setup: Callable[..., AccountDetails],
    configured_data_dir: Path,
    fake_owner_of: OwnerFake,
) -> None:
    """Show that a different account is refused naming both and stores nothing."""
    # Arrange
    AccountStore(directory=configured_data_dir).record_verified(
        name="alex", record=OCTOCAT
    )
    fake_owner_of.owners[NEW_TOKEN] = "google.sam.222"

    # Act / Assert
    with pytest.raises(AccountMismatchError) as raised:
        setup()

    assert "github/octocat" in str(raised.value)
    assert "google/sam" in str(raised.value)
    assert NEW_TOKEN not in str(raised.value)
    assert token_of(directory=configured_data_dir) == OLD_TOKEN
    assert account_of(directory=configured_data_dir) == OCTOCAT


@pytest.mark.unit
def test_allow_owner_change_stores_the_token_and_records_the_new_account(
    setup: Callable[..., AccountDetails],
    configured_data_dir: Path,
    fake_owner_of: OwnerFake,
) -> None:
    """Show that allow owner change stores the token and records the new account."""
    # Arrange
    AccountStore(directory=configured_data_dir).record_verified(
        name="alex", record=OCTOCAT
    )
    fake_owner_of.owners[NEW_TOKEN] = "google.sam.222"

    # Act
    setup(allow_owner_change=True)

    # Assert
    assert token_of(directory=configured_data_dir) == NEW_TOKEN
    assert account_of(directory=configured_data_dir) == SAM


@pytest.mark.unit
def test_a_dead_token_is_refused_and_stores_nothing(
    setup: Callable[..., AccountDetails], configured_data_dir: Path
) -> None:
    """Show that a dead token is refused and stores nothing."""
    # Act / Assert
    with pytest.raises(ExpiredTokenError):
        setup()

    assert token_of(directory=configured_data_dir) == OLD_TOKEN
    assert account_of(directory=configured_data_dir) is None


@pytest.mark.unit
def test_an_account_that_cannot_be_determined_is_refused(
    setup: Callable[..., AccountDetails],
    configured_data_dir: Path,
    fake_owner_of: OwnerFake,
) -> None:
    """Show that an account that cannot be determined is refused."""
    # Arrange
    fake_owner_of.owners[NEW_TOKEN] = "unknown.unknown.0"

    # Act / Assert
    with pytest.raises(AccountNotRecordedError):
        setup()

    assert token_of(directory=configured_data_dir) == OLD_TOKEN
    assert account_of(directory=configured_data_dir) is None


@pytest.mark.unit
def test_an_unreachable_site_stores_nothing(
    setup: Callable[..., AccountDetails],
    configured_data_dir: Path,
    fake_owner_of: OwnerFake,
) -> None:
    """Show that an unreachable site stores nothing."""
    # Arrange
    fake_owner_of.failure = OSError("down")

    # Act / Assert
    with pytest.raises(VerificationUnavailableError):
        setup()

    assert token_of(directory=configured_data_dir) == OLD_TOKEN
    assert account_of(directory=configured_data_dir) is None


@pytest.mark.unit
def test_an_account_held_by_another_local_user_is_refused(
    setup: Callable[..., AccountDetails],
    configured_data_dir: Path,
    fake_owner_of: OwnerFake,
) -> None:
    """Show that an account held by another local user is refused."""
    # Arrange
    add_user(name="sam", token="5am5am5am5am5am5")
    AccountStore(directory=configured_data_dir).record_verified(
        name="sam", record=OCTOCAT
    )
    fake_owner_of.owners[NEW_TOKEN] = "github.octocat.111"

    # Act / Assert
    with pytest.raises(AccountAlreadyRegisteredError) as raised:
        setup()

    assert "sam" in str(raised.value)
    assert token_of(directory=configured_data_dir) == OLD_TOKEN
    assert account_of(directory=configured_data_dir) is None


@pytest.mark.unit
def test_a_token_already_held_by_another_user_records_no_account(
    setup: Callable[..., AccountDetails],
    configured_data_dir: Path,
    fake_owner_of: OwnerFake,
) -> None:
    """Show that a token already held by another user records no account."""
    # Arrange
    add_user(name="sam", token=NEW_TOKEN)
    fake_owner_of.owners[NEW_TOKEN] = "github.octocat.111"

    # Act / Assert
    with pytest.raises(DuplicateTokenError):
        setup()

    assert token_of(directory=configured_data_dir) == OLD_TOKEN
    assert account_of(directory=configured_data_dir) is None
