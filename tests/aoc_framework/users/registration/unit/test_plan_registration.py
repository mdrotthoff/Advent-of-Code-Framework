"""Unit tests for the pure registration decision (feature 004, FR-005 to FR-011)."""

from __future__ import annotations

# Standard libraries
import copy
from typing import TYPE_CHECKING, cast

# Third-party packages
import pytest
from hypothesis import given, settings
from hypothesis import strategies as st

# Local application
from aoc_framework.users.errors import (
    DuplicateTokenError,
    NameInUseError,
    NameNotDerivableError,
)
from aoc_framework.users.models import AccountDetails
from aoc_framework.users.registration import (
    Adopt,
    Create,
    Outcome,
    RecordAccount,
    Refuse,
    ReplaceToken,
    plan_registration,
)

if TYPE_CHECKING:
    from collections.abc import Callable

    from aoc_framework.users.accounts import Entry

TOKEN = "made-up-token-new-0123456789"
OTHER = "made-up-token-other-0123456789"
OCTOCAT = AccountDetails(provider="github", account_name="octocat", account_id="1001")
SAM = AccountDetails(provider="google", account_name="Sam Doe", account_id="1002")


def verified(token: str, details: AccountDetails, **extra: object) -> Entry:
    """Return an entry that has a recorded account."""
    return cast("Entry", {"token": token, **details.to_record(), **extra})


def unverified(token: str) -> Entry:
    """Return an entry that was never verified."""
    return {"token": token}


@pytest.mark.unit
def test_a_new_account_is_created_under_its_derived_name() -> None:
    """Show that a new account is created under its derived name."""
    # Act
    plan = plan_registration(entries={}, details=OCTOCAT, token=TOKEN)

    # Assert
    assert plan == Create(name="github-octocat")


@pytest.mark.unit
def test_a_new_account_next_to_other_accounts_is_created() -> None:
    """Show that a new account next to other accounts is created."""
    # Arrange
    entries = {"google-sam-doe": verified(OTHER, SAM)}

    # Act
    plan = plan_registration(entries=entries, details=OCTOCAT, token=TOKEN)

    # Assert
    assert plan == Create(name="github-octocat")


@pytest.mark.unit
@pytest.mark.parametrize("held_by", [None, "legacy"])
def test_a_registered_account_gets_its_token_replaced_under_its_own_name(
    held_by: str | None,
) -> None:
    """Show that a registered account gets its token replaced under its own name."""
    # Arrange
    entries = {"legacy": verified(OTHER, OCTOCAT)}
    token = OTHER if held_by else TOKEN

    # Act
    plan = plan_registration(entries=entries, details=OCTOCAT, token=token)

    # Assert
    assert plan == ReplaceToken(name="legacy")


@pytest.mark.unit
@pytest.mark.parametrize("holder", [verified, lambda token, _d=None: unverified(token)])
def test_a_registered_account_whose_token_is_held_by_another_entry_is_refused(
    holder: Callable[..., object],
) -> None:
    """Show that a registered account whose token another entry holds is refused."""
    # Arrange
    entries = {
        "legacy": verified(OTHER, OCTOCAT),
        "thief": holder(TOKEN, SAM) if holder is verified else holder(TOKEN),
    }

    # Act
    plan = plan_registration(entries=entries, details=OCTOCAT, token=TOKEN)  # pyrefly: ignore[bad-argument-type]  # the holder builds an Entry in both parametrized cases

    # Assert
    assert isinstance(plan, Refuse)
    assert isinstance(plan.error, DuplicateTokenError)


@pytest.mark.unit
def test_an_unverified_entry_holding_the_token_is_adopted_and_renamed() -> None:
    """Show that an unverified entry holding the token is adopted and renamed."""
    # Arrange
    entries = {"uat-a": unverified(TOKEN)}

    # Act
    plan = plan_registration(entries=entries, details=OCTOCAT, token=TOKEN)

    # Assert
    assert plan == Adopt(old_name="uat-a", new_name="github-octocat")


@pytest.mark.unit
def test_an_unverified_entry_already_named_as_derived_only_records_the_account() -> (
    None
):
    """Show that an unverified entry named as derived only records the account."""
    # Arrange
    entries = {"github-octocat": unverified(TOKEN)}

    # Act
    plan = plan_registration(entries=entries, details=OCTOCAT, token=TOKEN)

    # Assert
    assert plan == RecordAccount(name="github-octocat")


@pytest.mark.unit
def test_adoption_is_refused_when_another_unverified_entry_uses_the_derived_name() -> (
    None
):
    """Show that adoption is refused when another unverified entry has that name."""
    # Arrange
    entries = {"uat-a": unverified(TOKEN), "github-octocat": unverified(OTHER)}

    # Act
    plan = plan_registration(entries=entries, details=OCTOCAT, token=TOKEN)

    # Assert
    assert isinstance(plan, Refuse)
    assert isinstance(plan.error, NameInUseError)


@pytest.mark.unit
def test_a_verified_entry_holding_the_token_of_an_unregistered_account_is_refused() -> (
    None
):
    """Show that a verified entry holding an unregistered account's token is refused."""
    # Arrange
    entries = {"legacy": verified(TOKEN, SAM)}

    # Act
    plan = plan_registration(entries=entries, details=OCTOCAT, token=TOKEN)

    # Assert
    assert isinstance(plan, Refuse)
    assert isinstance(plan.error, DuplicateTokenError)


@pytest.mark.unit
def test_a_derived_name_used_by_an_unverified_entry_is_refused_without_a_suffix() -> (
    None
):
    """Show that a derived name used by an unverified entry is refused unsuffixed."""
    # Arrange
    entries = {"github-octocat": unverified(OTHER)}

    # Act
    plan = plan_registration(entries=entries, details=OCTOCAT, token=TOKEN)

    # Assert
    assert isinstance(plan, Refuse)
    assert isinstance(plan.error, NameInUseError)
    assert "github-octocat" in str(plan.error)


@pytest.mark.unit
def test_a_different_verified_account_holding_the_name_gives_the_suffixed_name() -> (
    None
):
    """Show that a different verified account holding the name gets a suffix."""
    # Arrange
    other = AccountDetails(provider="github", account_name="octocat", account_id="9999")
    entries = {"github-octocat": verified(OTHER, other)}

    # Act
    plan = plan_registration(entries=entries, details=OCTOCAT, token=TOKEN)

    # Assert
    assert plan == Create(name="github-octocat-1001")


@pytest.mark.unit
@pytest.mark.parametrize("provider", ["unknown", "mastodon"])
def test_an_unusable_provider_is_refused(provider: str) -> None:
    """Show that an unusable provider is refused."""
    # Arrange
    details = AccountDetails(provider=provider, account_name="x", account_id="5")

    # Act
    plan = plan_registration(entries={}, details=details, token=TOKEN)

    # Assert
    assert isinstance(plan, Refuse)
    assert isinstance(plan.error, NameNotDerivableError)


@pytest.mark.unit
def test_an_empty_token_is_never_held_by_anyone() -> None:
    """Show that an empty token is never held by anyone."""
    # Arrange
    entries = {"one": unverified(""), "two": unverified("")}

    # Act
    plan = plan_registration(entries=entries, details=OCTOCAT, token="")

    # Assert
    assert plan == Create(name="github-octocat")


@pytest.mark.unit
def test_two_entries_without_a_token_do_not_conflict_with_a_new_token() -> None:
    """Show that two entries without a token do not conflict with a new token."""
    # Arrange
    entries = {"one": unverified(""), "two": unverified("")}

    # Act
    plan = plan_registration(entries=entries, details=OCTOCAT, token=TOKEN)

    # Assert
    assert plan == Create(name="github-octocat")


@pytest.mark.unit
def test_the_decision_never_changes_its_input() -> None:
    """Show that the decision never changes its input."""
    # Arrange
    entries = {"uat-a": unverified(TOKEN), "legacy": verified(OTHER, SAM)}
    before = copy.deepcopy(entries)

    # Act
    plan_registration(entries=entries, details=OCTOCAT, token=TOKEN)

    # Assert
    assert entries == before


@pytest.mark.unit
def test_outcomes_have_the_documented_values() -> None:
    """Show that outcomes have the documented values."""
    # Act / Assert
    assert {outcome.name for outcome in Outcome} == {
        "CREATED",
        "TOKEN_REPLACED",
        "ADOPTED",
    }


NAMES = st.from_regex(r"[a-z][a-z0-9-]{0,12}", fullmatch=True)


@pytest.mark.unit
@settings(deadline=None, max_examples=50)
@given(
    names=st.lists(NAMES, min_size=0, max_size=4, unique=True),
    holder_index=st.integers(min_value=-1, max_value=3),
    provider=st.sampled_from(["github", "google", "twitter", "reddit"]),
)
def test_a_plan_never_overwrites_an_unrelated_entry_or_acts_on_a_missing_one(
    names: list[str], holder_index: int, provider: str
) -> None:
    """Show that a plan never overwrites an unrelated entry or acts on a missing one."""
    # Arrange
    entries: dict[str, Entry] = {name: unverified(f"token-{name}") for name in names}
    token = TOKEN
    if 0 <= holder_index < len(names):
        token = f"token-{names[holder_index]}"
    details = AccountDetails(
        provider=provider, account_name="octocat", account_id="1001"
    )

    # Act
    plan = plan_registration(entries=entries, details=details, token=token)

    # Assert
    match plan:
        case Create(name=name):
            assert name not in entries
        case Adopt(old_name=old, new_name=new):
            assert old in entries
            assert new == old or new not in entries
        case ReplaceToken(name=name) | RecordAccount(name=name):
            assert name in entries
        case Refuse():
            pass
