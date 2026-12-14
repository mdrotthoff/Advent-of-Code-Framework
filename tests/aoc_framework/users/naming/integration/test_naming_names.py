"""Integration tests: derived names work in the real stores (feature 004)."""

from __future__ import annotations

# Standard libraries
from typing import TYPE_CHECKING

# Third-party packages
import pytest

# Local application
from aoc_framework.users.models import AccountDetails
from aoc_framework.users.naming import derive_name
from aoc_framework.users.store import AccountStore, TokenStore

if TYPE_CHECKING:
    from pathlib import Path

ACCOUNTS = [
    AccountDetails(provider="github", account_name="mdrotthoff", account_id="1001"),
    AccountDetails(provider="google", account_name="David Rotthoff", account_id="1002"),
    AccountDetails(provider="reddit", account_name="drotthoff", account_id="1003"),
    AccountDetails(provider="twitter", account_name="José Núñez", account_id="1004"),
    AccountDetails(provider="github", account_name="!!!", account_id="1005"),
    AccountDetails(provider="github", account_name="x" * 80, account_id="1006"),
]


@pytest.mark.integration
def test_every_derived_name_round_trips_through_the_real_stores(
    configured_data_dir: Path,
) -> None:
    """Show that every derived name round trips through the real stores."""
    # Arrange
    tokens = TokenStore(directory=configured_data_dir)
    accounts = AccountStore(directory=configured_data_dir)
    names = []

    # Act
    for number, account in enumerate(ACCOUNTS):
        name = derive_name(details=account, taken=names)
        names.append(name)
        tokens.add(name=name, token=f"made-up-token-{number}")
        accounts.set(name=name, record=account.to_record())

    # Assert
    assert tokens.names() == sorted(names)
    for number, (name, account) in enumerate(zip(names, ACCOUNTS, strict=True)):
        assert tokens.token_for(name=name) == f"made-up-token-{number}"
        assert accounts.get(name=name) == account.to_record()
    assert len(set(names)) == len(ACCOUNTS)
