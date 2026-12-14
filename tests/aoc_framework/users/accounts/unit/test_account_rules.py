"""Unit tests for the two uniqueness rules of the combined account file."""

# Standard libraries
from typing import cast

# Third-party packages
import pytest

# Local application
from aoc_framework.users.accounts import (
    Entry,
    require_free_account,
    require_unused_token,
)
from aoc_framework.users.errors import (
    AccountAlreadyRegisteredError,
    DuplicateTokenError,
)

ACCOUNT = {"provider": "github", "account_name": "octocat", "account_id": "1001"}


def entries_of(**by_name: dict[str, str]) -> dict[str, Entry]:
    """Build entries from keyword arguments (name to its fields)."""
    return {name: cast("Entry", fields) for name, fields in by_name.items()}


@pytest.mark.unit
def test_a_token_that_no_other_entry_holds_is_unused() -> None:
    """Show that a token that no other entry holds passes the rule."""
    # Arrange
    entries = entries_of(sam={"token": "made-up-sam"}, alex={"token": "made-up-alex"})

    # Act / Assert
    assert (
        require_unused_token(entries=entries, name="alex", token="made-up-new") is None
    )


@pytest.mark.unit
def test_a_token_held_by_another_entry_is_refused_naming_both() -> None:
    """Show that a token held by another entry raises with both names."""
    # Arrange
    entries = entries_of(sam={"token": "made-up-token"}, alex={"token": ""})

    # Act / Assert
    with pytest.raises(DuplicateTokenError) as raised:
        require_unused_token(entries=entries, name="alex", token="made-up-token")

    assert raised.value.details == {"name": "alex", "other": "sam"}


@pytest.mark.unit
def test_a_token_held_by_the_same_entry_is_unused() -> None:
    """Show that the entry's own token passes the rule."""
    # Arrange
    entries = entries_of(alex={"token": "made-up-token"})

    # Act / Assert
    assert (
        require_unused_token(entries=entries, name="alex", token="made-up-token")
        is None
    )


@pytest.mark.unit
def test_an_account_that_no_entry_records_is_free() -> None:
    """Show that an account id that no entry records passes the rule."""
    # Arrange
    entries = entries_of(alex={"token": "made-up-alex"})

    # Act / Assert
    assert require_free_account(entries=entries, name="alex", account_id="1001") is None


@pytest.mark.unit
def test_an_account_recorded_by_another_entry_is_refused_naming_both() -> None:
    """Show that an account recorded by another entry raises with both names."""
    # Arrange
    entries = entries_of(sam={"token": "made-up-sam", **ACCOUNT})

    # Act / Assert
    with pytest.raises(AccountAlreadyRegisteredError) as raised:
        require_free_account(entries=entries, name="alex", account_id="1001")

    assert raised.value.details == {"name": "alex", "existing": "sam"}


@pytest.mark.unit
def test_an_account_recorded_by_the_same_entry_is_free() -> None:
    """Show that the entry's own account passes the rule."""
    # Arrange
    entries = entries_of(alex={"token": "made-up-alex", **ACCOUNT})

    # Act / Assert
    assert require_free_account(entries=entries, name="alex", account_id="1001") is None


@pytest.mark.unit
def test_with_two_other_holders_the_first_in_sorted_order_is_named() -> None:
    """Show that two other holders give the first name in sorted order."""
    # Arrange
    entries = entries_of(
        zed={"token": "made-up-zed", **ACCOUNT},
        sam={"token": "made-up-sam", **ACCOUNT},
    )

    # Act / Assert
    with pytest.raises(AccountAlreadyRegisteredError) as raised:
        require_free_account(entries=entries, name="alex", account_id="1001")

    assert raised.value.details["existing"] == "sam"
