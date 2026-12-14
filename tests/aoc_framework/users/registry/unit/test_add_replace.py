"""Unit tests for adding users and replacing tokens (FR-004, FR-008, FR-009)."""

from __future__ import annotations

# Standard libraries
import json
from typing import TYPE_CHECKING

# Third-party packages
import pytest

# Local application
from aoc_framework.users import registry
from aoc_framework.users.errors import (
    DuplicateTokenError,
    InvalidUserNameError,
    LockTimeoutError,
    UnknownUserError,
    UserExistsError,
)
from aoc_framework.users.registry import add_user, get_user, list_users, replace_token
from aoc_framework.users.store import (
    AccountRecord,
    AccountStore,
    LockSettings,
    TokenStore,
    exclusive_lock,
)

if TYPE_CHECKING:
    from pathlib import Path

    from tests.support.fake_owner import OwnerFake

TOKEN = "0123456789abcdef"
OTHER_TOKEN = "fedcba9876543210"
THIRD_TOKEN = "aaaa1111bbbb2222"
OCTOCAT: AccountRecord = {
    "provider": "github",
    "account_name": "octocat",
    "account_id": "123456",
}


@pytest.mark.unit
def test_add_user_with_a_token(configured_data_dir: Path) -> None:
    """Show that add user with a token."""
    # Act
    add_user(name="alex", token=TOKEN)

    # Assert
    assert [summary.name for summary in list_users()] == ["alex"]
    assert TokenStore(directory=configured_data_dir).token_for(name="alex") == TOKEN


@pytest.mark.unit
@pytest.mark.parametrize("token", [None, ""])
def test_add_user_without_a_token_registers_the_name_only(
    configured_data_dir: Path, token: str | None
) -> None:
    """Show that add user without a token registers the name only."""
    # Act
    add_user(name="alex", token=token)

    # Assert
    entries = json.loads(
        (configured_data_dir / "accounts.json").read_text(encoding="utf-8")
    )["accounts"]
    assert entries == {"alex": {"token": ""}}


@pytest.mark.unit
@pytest.mark.usefixtures("configured_data_dir")
def test_add_user_never_contacts_advent_of_code(fake_owner_of: OwnerFake) -> None:
    """Show that add user never contacts advent of code."""
    # Arrange
    add_user(name="alex", token=TOKEN)

    # Act
    replace_token(name="alex", token=OTHER_TOKEN)

    # pytest-socket would fail this test on any network access; the fake records none.

    # Assert
    assert fake_owner_of.calls == []


@pytest.mark.unit
@pytest.mark.usefixtures("configured_data_dir")
def test_adding_an_existing_name_is_refused() -> None:
    """Show that adding an existing name is refused."""
    # Arrange
    add_user(name="alex", token=TOKEN)

    # Act / Assert
    with pytest.raises(UserExistsError):
        add_user(name="alex", token=OTHER_TOKEN)


@pytest.mark.unit
def test_an_invalid_name_writes_nothing(configured_data_dir: Path) -> None:
    """Show that an invalid name writes nothing."""
    # Act / Assert
    with pytest.raises(InvalidUserNameError):
        add_user(name="Alex", token=TOKEN)

    assert list(configured_data_dir.iterdir()) == []


@pytest.mark.unit
@pytest.mark.usefixtures("configured_data_dir")
def test_a_token_registered_under_another_name_is_refused() -> None:
    """Show that a token registered under another name is refused."""
    # Arrange
    add_user(name="alex", token=TOKEN)

    # Act / Assert
    with pytest.raises(DuplicateTokenError) as raised:
        add_user(name="sam", token=TOKEN)

    assert "alex" in str(raised.value)
    assert [summary.name for summary in list_users()] == ["alex"]


@pytest.mark.unit
def test_replace_token_changes_only_that_users_token(configured_data_dir: Path) -> None:
    """Show that replace token changes only that users token."""
    # Arrange
    add_user(name="alex", token=TOKEN)
    add_user(name="sam", token=OTHER_TOKEN)

    # Act
    replace_token(name="alex", token=THIRD_TOKEN)

    # Assert
    tokens = TokenStore(directory=configured_data_dir)
    assert tokens.token_for(name="alex") == THIRD_TOKEN
    assert tokens.token_for(name="sam") == OTHER_TOKEN


@pytest.mark.unit
def test_replace_token_keeps_the_recorded_account(configured_data_dir: Path) -> None:
    """Show that replace token keeps the recorded account."""
    # Arrange
    add_user(name="alex", token=TOKEN)
    AccountStore(directory=configured_data_dir).record_verified(
        name="alex", record=OCTOCAT
    )

    # Act
    replace_token(name="alex", token=THIRD_TOKEN)

    # Assert
    assert AccountStore(directory=configured_data_dir).get(name="alex") == OCTOCAT


@pytest.mark.unit
@pytest.mark.usefixtures("configured_data_dir")
def test_replace_token_can_give_a_tokenless_user_a_token() -> None:
    """Show that replace token can give a tokenless user a token."""
    # Arrange
    add_user(name="alex")

    # Act
    replace_token(name="alex", token=TOKEN)

    # Assert
    assert get_user(name="alex").name == "alex"


@pytest.mark.unit
@pytest.mark.usefixtures("configured_data_dir")
def test_replace_token_needs_an_existing_user_and_a_real_token() -> None:
    """Show that replace token needs an existing user and a real token."""
    # Arrange
    add_user(name="alex", token=TOKEN)

    # Act / Assert
    with pytest.raises(UnknownUserError):
        replace_token(name="ghost", token=OTHER_TOKEN)
    with pytest.raises(ValueError, match="empty"):
        replace_token(name="alex", token="")


@pytest.mark.unit
@pytest.mark.usefixtures("configured_data_dir")
def test_replace_token_refuses_a_token_held_by_another_user() -> None:
    """Show that replace token refuses a token held by another user."""
    # Arrange
    add_user(name="alex", token=TOKEN)
    add_user(name="sam", token=OTHER_TOKEN)

    # Act / Assert
    with pytest.raises(DuplicateTokenError):
        replace_token(name="sam", token=TOKEN)


@pytest.mark.unit
def test_the_lock_seam_lets_tests_use_a_short_timeout(
    configured_data_dir: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Show that the lock seam lets tests use a short timeout."""
    # Arrange
    monkeypatch.setattr(registry, "LOCK_SETTINGS", LockSettings(timeout=0.2))

    # Act / Assert
    with (
        exclusive_lock(
            path=configured_data_dir / ".tokens.lock", settings=LockSettings()
        ),
        pytest.raises(LockTimeoutError),
    ):
        add_user(name="alex", token=TOKEN)
