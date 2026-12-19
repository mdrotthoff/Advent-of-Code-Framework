"""Unit tests for removing, listing, and checking users (FR-008, FR-015, FR-020)."""

from __future__ import annotations

# Standard libraries
import json
import shutil
from typing import TYPE_CHECKING

# Third-party packages
import pytest

# Local application
from aoc_framework.users.errors import (
    AccountAlreadyRegisteredError,
    AccountMismatchError,
    ExpiredTokenError,
    MissingTokenError,
    UnknownUserError,
    VerificationUnavailableError,
)
from aoc_framework.users.models import AccountDetails
from aoc_framework.users.registry import (
    add_user,
    check_token,
    list_users,
    remove_user,
)
from aoc_framework.users.store import AccountRecord, AccountStore, TokenStore

if TYPE_CHECKING:
    from pathlib import Path

    from tests.support.fake_owner import OwnerFake

TOKEN = "0123456789abcdef"
OTHER_TOKEN = "fedcba9876543210"
OCTOCAT: AccountRecord = {
    "provider": "github",
    "account_name": "octocat",
    "account_id": "123456",
}
SAM: AccountRecord = {"provider": "google", "account_name": "sam", "account_id": "777"}


def two_users_with_data(*, directory: Path) -> None:
    """Register two verified users, each with a cached data folder and a file in it."""
    add_user(name="alex", token=TOKEN)
    add_user(name="sam", token=OTHER_TOKEN)
    accounts = AccountStore(directory=directory)
    accounts.record_verified(name="alex", record=OCTOCAT)
    accounts.record_verified(name="sam", record=SAM)
    for account_id in ("123456", "777"):
        (directory / account_id).mkdir()
        (directory / account_id / "2025_01_input.txt").write_text("x", encoding="utf-8")


@pytest.mark.unit
def test_remove_deletes_only_that_users_entries_and_keeps_the_data(
    configured_data_dir: Path,
) -> None:
    """Show that remove deletes only that users entries and keeps the data."""
    # Arrange
    two_users_with_data(directory=configured_data_dir)
    path = configured_data_dir / "accounts.json"
    sam_before = json.loads(path.read_text(encoding="utf-8"))["accounts"]["sam"]

    # Act
    remove_user(name="alex")

    # Assert
    entries = json.loads(path.read_text(encoding="utf-8"))["accounts"]
    assert entries == {"sam": {"token": OTHER_TOKEN, **SAM}}
    assert entries["sam"] == sam_before
    assert (configured_data_dir / "123456" / "2025_01_input.txt").exists()
    assert (configured_data_dir / "777" / "2025_01_input.txt").exists()


@pytest.mark.unit
def test_purge_data_deletes_only_that_users_folder(configured_data_dir: Path) -> None:
    """Show that purge data deletes only that users folder."""
    # Arrange
    two_users_with_data(directory=configured_data_dir)

    # Act
    remove_user(name="alex", purge_data=True)

    # Assert
    assert not (configured_data_dir / "123456").exists()
    assert (configured_data_dir / "777" / "2025_01_input.txt").exists()
    assert (configured_data_dir / "accounts.json").exists()


@pytest.mark.unit
def test_purge_data_without_a_recorded_account_deletes_nothing(
    configured_data_dir: Path,
) -> None:
    """Show that purge data without a recorded account deletes nothing."""
    # Arrange
    add_user(name="alex", token=TOKEN)
    (configured_data_dir / "123456").mkdir()

    # Act
    remove_user(name="alex", purge_data=True)

    # Assert
    assert (configured_data_dir / "123456").is_dir()


@pytest.mark.unit
def test_purge_data_refuses_a_folder_that_escapes_the_data_directory(
    configured_data_dir: Path, tmp_path: Path
) -> None:
    """Show that purge data refuses a folder that escapes the data directory."""
    # Arrange
    add_user(name="alex", token=TOKEN)
    AccountStore(directory=configured_data_dir).record_verified(
        name="alex", record=OCTOCAT
    )
    outside = tmp_path / "outside"
    outside.mkdir()
    (outside / "precious.txt").write_text("keep", encoding="utf-8")
    (configured_data_dir / "123456").symlink_to(outside, target_is_directory=True)

    # Act
    remove_user(name="alex", purge_data=True)

    # Assert
    assert (outside / "precious.txt").read_text(encoding="utf-8") == "keep"


@pytest.mark.unit
def test_purge_data_never_follows_a_link_to_another_folder_in_the_data_directory(
    configured_data_dir: Path,
) -> None:
    """Show that purging data never follows a link out of the data directory."""
    # Arrange
    two_users_with_data(directory=configured_data_dir)
    (configured_data_dir / "123456" / "2025_01_input.txt").unlink()
    (configured_data_dir / "123456").rmdir()
    (configured_data_dir / "123456").symlink_to("777", target_is_directory=True)

    # Act
    remove_user(name="alex", purge_data=True)

    # Assert
    assert (configured_data_dir / "777" / "2025_01_input.txt").exists()


@pytest.mark.unit
def test_removing_an_unknown_user_deletes_nothing(configured_data_dir: Path) -> None:
    """Show that removing an unknown user deletes nothing."""
    # Arrange
    two_users_with_data(directory=configured_data_dir)

    # Act / Assert
    with pytest.raises(UnknownUserError):
        remove_user(name="ghost", purge_data=True)

    assert (configured_data_dir / "123456").is_dir()
    assert (configured_data_dir / "777").is_dir()


@pytest.mark.unit
def test_list_users_shows_details_or_not_yet_verified_and_never_a_token(
    configured_data_dir: Path,
) -> None:
    """Show that list users shows details or not yet verified and never a token."""
    # Arrange
    add_user(name="sam", token=OTHER_TOKEN)
    add_user(name="alex", token=TOKEN)
    add_user(name="zed")
    AccountStore(directory=configured_data_dir).record_verified(
        name="alex", record=OCTOCAT
    )

    # Act
    summaries = list_users()

    # Assert
    assert [summary.name for summary in summaries] == ["alex", "sam", "zed"]
    assert summaries[0].account == AccountDetails.from_record(record=OCTOCAT)
    assert summaries[1].account is None
    assert summaries[2].account is None
    assert TOKEN not in repr(summaries)
    assert OTHER_TOKEN not in repr(summaries)


@pytest.mark.unit
@pytest.mark.usefixtures("configured_data_dir")
def test_list_users_on_an_empty_workspace_is_empty() -> None:
    """Show that list users on an empty workspace is empty."""
    # Act / Assert
    assert list_users() == []


@pytest.mark.unit
def test_check_token_records_the_account_on_first_success(
    configured_data_dir: Path, fake_owner_of: OwnerFake
) -> None:
    """Show that check token records the account on first success."""
    # Arrange
    add_user(name="alex", token=TOKEN)
    fake_owner_of.owners[TOKEN] = "github.octocat.123456"

    # Act
    details = check_token(name="alex", owner_of=fake_owner_of)

    # Assert
    assert details == AccountDetails.from_record(record=OCTOCAT)
    assert fake_owner_of.calls == [TOKEN]
    assert AccountStore(directory=configured_data_dir).get(name="alex") == OCTOCAT


@pytest.mark.unit
def test_check_token_updates_the_name_of_the_same_account(
    configured_data_dir: Path, fake_owner_of: OwnerFake
) -> None:
    """Show that check token updates the name of the same account."""
    # Arrange
    add_user(name="alex", token=TOKEN)
    AccountStore(directory=configured_data_dir).record_verified(
        name="alex", record=OCTOCAT
    )
    fake_owner_of.owners[TOKEN] = "github.renamed.123456"

    # Act
    check_token(name="alex", owner_of=fake_owner_of)

    # Assert
    record = AccountStore(directory=configured_data_dir).get(name="alex")
    assert record is not None
    assert record["account_name"] == "renamed"
    assert record["account_id"] == "123456"


@pytest.mark.unit
def test_check_token_refuses_a_different_account_unless_allowed(
    configured_data_dir: Path, fake_owner_of: OwnerFake
) -> None:
    """Show that check token refuses a different account unless allowed."""
    # Arrange
    add_user(name="alex", token=TOKEN)
    AccountStore(directory=configured_data_dir).record_verified(
        name="alex", record=OCTOCAT
    )
    fake_owner_of.owners[TOKEN] = "google.sam.777"

    # Act / Assert
    with pytest.raises(AccountMismatchError) as raised:
        check_token(name="alex", owner_of=fake_owner_of)

    assert "github/octocat" in str(raised.value)
    assert "google/sam" in str(raised.value)
    assert AccountStore(directory=configured_data_dir).get(name="alex") == OCTOCAT

    check_token(name="alex", owner_of=fake_owner_of, allow_owner_change=True)

    assert AccountStore(directory=configured_data_dir).get(name="alex") == SAM


@pytest.mark.unit
def test_check_token_refuses_an_account_held_by_another_user(
    configured_data_dir: Path, fake_owner_of: OwnerFake
) -> None:
    """Show that check token refuses an account held by another user."""
    # Arrange
    add_user(name="alex", token=TOKEN)
    add_user(name="sam", token=OTHER_TOKEN)
    AccountStore(directory=configured_data_dir).record_verified(
        name="alex", record=OCTOCAT
    )
    fake_owner_of.owners[OTHER_TOKEN] = "github.octocat.123456"

    # Act / Assert
    with pytest.raises(AccountAlreadyRegisteredError) as raised:
        check_token(name="sam", owner_of=fake_owner_of)

    assert "alex" in str(raised.value)
    assert AccountStore(directory=configured_data_dir).get(name="sam") is None


@pytest.mark.unit
@pytest.mark.usefixtures("configured_data_dir")
def test_check_token_reports_an_expired_token(fake_owner_of: OwnerFake) -> None:
    """Show that check token reports an expired token."""
    # Arrange
    add_user(name="alex", token=TOKEN)

    # Act / Assert
    with pytest.raises(ExpiredTokenError):
        check_token(name="alex", owner_of=fake_owner_of)


@pytest.mark.unit
def test_check_token_reports_an_unreachable_site_and_records_nothing(
    configured_data_dir: Path, fake_owner_of: OwnerFake
) -> None:
    """Show that check token reports an unreachable site and records nothing."""
    # Arrange
    add_user(name="alex", token=TOKEN)
    fake_owner_of.failure = OSError("down")

    # Act / Assert
    with pytest.raises(VerificationUnavailableError):
        check_token(name="alex", owner_of=fake_owner_of)

    assert AccountStore(directory=configured_data_dir).get(name="alex") is None


@pytest.mark.unit
def test_check_token_returns_but_does_not_record_an_undeterminable_account(
    configured_data_dir: Path, fake_owner_of: OwnerFake
) -> None:
    """Show that check token returns but does not record an undeterminable account."""
    # Arrange
    add_user(name="alex", token=TOKEN)
    fake_owner_of.owners[TOKEN] = "unknown.unknown.0"

    # Act
    details = check_token(name="alex", owner_of=fake_owner_of)

    # Assert
    assert details.is_determinable is False
    assert AccountStore(directory=configured_data_dir).get(name="alex") is None


@pytest.mark.unit
def test_check_token_needs_a_known_user_with_a_token(
    configured_data_dir: Path, fake_owner_of: OwnerFake
) -> None:
    """Show that check token needs a known user with a token."""
    # Arrange
    add_user(name="alex")

    # Act / Assert
    with pytest.raises(MissingTokenError):
        check_token(name="alex", owner_of=fake_owner_of)
    with pytest.raises(UnknownUserError):
        check_token(name="ghost", owner_of=fake_owner_of)

    assert fake_owner_of.calls == []
    assert TokenStore(directory=configured_data_dir).names() == ["alex"]


@pytest.mark.unit
@pytest.mark.parametrize("kind", ["missing", "plain_file"])
def test_purge_data_skips_an_account_folder_that_is_missing_or_not_a_directory(
    configured_data_dir: Path, kind: str
) -> None:
    """Show that purging an unusable account folder removes the user and no more."""
    # Arrange
    two_users_with_data(directory=configured_data_dir)
    folder = configured_data_dir / "123456"
    shutil.rmtree(folder)
    if kind == "plain_file":
        folder.write_text("not a folder", encoding="utf-8")

    # Act
    remove_user(name="alex", purge_data=True)

    # Assert
    assert [item.name for item in list_users()] == ["sam"]
    assert (configured_data_dir / "777" / "2025_01_input.txt").exists()
    assert folder.exists() is (kind == "plain_file")
