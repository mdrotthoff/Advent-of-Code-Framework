"""Unit tests for the listing fields and for ``align_user_name`` (feature 004)."""

from __future__ import annotations

# Standard libraries
from typing import TYPE_CHECKING

# Third-party packages
import pytest

# Local application
from aoc_framework.users.accounts import AccountsFile
from aoc_framework.users.errors import (
    InvalidUserNameError,
    NameInUseError,
    NameNotDerivableError,
    NeedsSignInError,
    UnknownUserError,
)
from aoc_framework.users.registration import AlignResult
from aoc_framework.users.registry import align_user_name, list_users

if TYPE_CHECKING:
    from collections.abc import Callable, Mapping
    from pathlib import Path

    from aoc_framework.users.accounts import Entry

TOKEN_A = "t0k3n0ne0123456789"
TOKEN_B = "t0k3ntw00123456789"
OCTOCAT = {"provider": "github", "account_name": "octocat", "account_id": "1001"}
SAM = {"provider": "google", "account_name": "Sam Doe", "account_id": "1002"}


@pytest.fixture
def writes(monkeypatch: pytest.MonkeyPatch) -> list[object]:
    """Record every write of the combined file while still performing it."""
    seen: list[object] = []
    real = AccountsFile.write

    def spy(self: AccountsFile, data: Mapping[str, Entry]) -> None:
        seen.append(dict(data))
        real(self, data)

    monkeypatch.setattr(AccountsFile, "write", spy)
    return seen


@pytest.mark.unit
def test_every_kind_of_entry_gets_its_two_fields(
    write_accounts: Callable[[Mapping[str, Mapping[str, object]]], Path],
) -> None:
    """Show that every kind of entry gets its two fields."""
    # Arrange
    write_accounts(
        {
            "github-octocat": {"token": TOKEN_A, **OCTOCAT},
            "uat-b": {"token": TOKEN_B, **SAM},
            "legacy": {"token": "t0k3nthr33123456789"},
            "github-weird": {
                "token": "t0k3nf0ur0123456789",
                "provider": "unknown",
                "account_name": "x",
                "account_id": "7",
            },
        }
    )

    # Act
    flags = {
        item.name: (item.needs_sign_in, item.matches_account) for item in list_users()
    }

    # Assert
    assert flags == {
        "github-octocat": (False, True),
        "uat-b": (False, False),
        "legacy": (True, False),
        "github-weird": (False, False),
    }
    assert [item.name for item in list_users()] == sorted(flags)


@pytest.mark.unit
def test_a_suffixed_name_still_matches_while_the_base_name_belongs_to_another(
    write_accounts: Callable[[Mapping[str, Mapping[str, object]]], Path],
) -> None:
    """Show that a suffixed name matches while the base name is another's."""
    # Arrange
    other = {**OCTOCAT, "account_id": "9999"}
    write_accounts(
        {
            "github-octocat": {"token": TOKEN_A, **other},
            "github-octocat-1001": {"token": TOKEN_B, **OCTOCAT},
        }
    )

    # Act / Assert
    assert all(item.matches_account for item in list_users())


@pytest.mark.unit
def test_listing_writes_nothing(
    write_accounts: Callable[[Mapping[str, Mapping[str, object]]], Path],
    writes: list[object],
) -> None:
    """Show that listing writes nothing."""
    # Arrange
    write_accounts({"uat-a": {"token": TOKEN_A, **OCTOCAT}})
    writes.clear()

    # Act
    list_users()

    # Assert
    assert writes == []


@pytest.mark.unit
def test_align_renames_in_one_write(
    write_accounts: Callable[[Mapping[str, Mapping[str, object]]], Path],
    read_accounts: Callable[[], dict[str, object]],
    writes: list[object],
) -> None:
    """Show that align renames in one write."""
    # Arrange
    write_accounts(
        {"uat-a": {"token": TOKEN_A, **OCTOCAT, "wait_limit": 90, "note": "kept"}}
    )
    writes.clear()

    # Act
    result = align_user_name(name="uat-a")

    # Assert
    assert result == AlignResult(old="uat-a", new="github-octocat", changed=True)
    assert read_accounts() == {
        "github-octocat": {
            "token": TOKEN_A,
            **OCTOCAT,
            "wait_limit": 90,
            "note": "kept",
        }
    }
    assert len(writes) == 1
    assert TOKEN_A not in repr(result)


@pytest.mark.unit
def test_a_name_that_already_matches_writes_nothing(
    write_accounts: Callable[[Mapping[str, Mapping[str, object]]], Path],
    writes: list[object],
) -> None:
    """Show that a name that already matches writes nothing."""
    # Arrange
    write_accounts({"github-octocat": {"token": TOKEN_A, **OCTOCAT}})
    writes.clear()

    # Act
    result = align_user_name(name="github-octocat")

    # Assert
    assert result == AlignResult(
        old="github-octocat", new="github-octocat", changed=False
    )
    assert writes == []


@pytest.mark.unit
def test_a_different_account_holding_the_name_gives_the_suffixed_name(
    write_accounts: Callable[[Mapping[str, Mapping[str, object]]], Path],
    read_accounts: Callable[[], dict[str, object]],
) -> None:
    """Show that a different account holding the name gives the suffixed name."""
    # Arrange
    write_accounts(
        {
            "github-octocat": {"token": TOKEN_A, **OCTOCAT, "account_id": "9999"},
            "uat-a": {"token": TOKEN_B, **OCTOCAT},
        }
    )

    # Act
    result = align_user_name(name="uat-a")

    # Assert
    assert result.new == "github-octocat-1001"
    assert sorted(read_accounts()) == ["github-octocat", "github-octocat-1001"]


@pytest.mark.unit
@pytest.mark.parametrize(
    ("entries", "name", "error"),
    [
        ({"uat-a": {"token": TOKEN_A}}, "uat-a", NeedsSignInError),
        ({"uat-a": {"token": TOKEN_A, **OCTOCAT}}, "ghost", UnknownUserError),
        ({"uat-a": {"token": TOKEN_A, **OCTOCAT}}, "", UnknownUserError),
        ({"uat-a": {"token": TOKEN_A, **OCTOCAT}}, "Bad Name", InvalidUserNameError),
        (
            {
                "uat-a": {"token": TOKEN_A, **OCTOCAT},
                "github-octocat": {"token": TOKEN_B},
            },
            "uat-a",
            NameInUseError,
        ),
        (
            {"uat-a": {"token": TOKEN_A, **OCTOCAT, "provider": "unknown"}},
            "uat-a",
            NameNotDerivableError,
        ),
    ],
)
def test_a_refusal_writes_nothing(
    write_accounts: Callable[..., Path],
    writes: list[object],
    entries: Mapping[str, Mapping[str, object]],
    name: str,
    error: type[Exception],
) -> None:
    """Show that a refusal writes nothing."""
    # Arrange
    write_accounts(entries)
    writes.clear()

    # Act / Assert
    with pytest.raises(error):
        align_user_name(name=name)

    assert writes == []


@pytest.mark.unit
def test_an_unknown_name_lists_the_known_ones(
    write_accounts: Callable[[Mapping[str, Mapping[str, object]]], Path],
) -> None:
    """Show that an unknown name lists the known ones."""
    # Arrange
    write_accounts({"uat-a": {"token": TOKEN_A, **OCTOCAT}})

    # Act / Assert
    with pytest.raises(UnknownUserError) as caught:
        align_user_name(name="ghost")

    assert "uat-a" in str(caught.value)
