"""Unit tests for the pure registration decision (feature 004, FR-005 to FR-011)."""

import copy
from typing import TYPE_CHECKING, cast

import pytest
from hypothesis import given, settings
from hypothesis import strategies as st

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
    plan = plan_registration(entries={}, details=OCTOCAT, token=TOKEN)

    assert plan == Create(name="github-octocat")


@pytest.mark.unit
def test_a_new_account_next_to_other_accounts_is_created() -> None:
    entries = {"google-sam-doe": verified(OTHER, SAM)}

    plan = plan_registration(entries=entries, details=OCTOCAT, token=TOKEN)

    assert plan == Create(name="github-octocat")


@pytest.mark.unit
@pytest.mark.parametrize("held_by", [None, "legacy"])
def test_a_registered_account_gets_its_token_replaced_under_its_own_name(
    held_by: str | None,
) -> None:
    entries = {"legacy": verified(OTHER, OCTOCAT)}
    token = OTHER if held_by else TOKEN

    plan = plan_registration(entries=entries, details=OCTOCAT, token=token)

    assert plan == ReplaceToken(name="legacy")


@pytest.mark.unit
@pytest.mark.parametrize("holder", [verified, lambda token, _d=None: unverified(token)])
def test_a_registered_account_whose_token_is_held_by_another_entry_is_refused(
    holder,
) -> None:
    entries = {
        "legacy": verified(OTHER, OCTOCAT),
        "thief": holder(TOKEN, SAM) if holder is verified else holder(TOKEN),
    }

    plan = plan_registration(entries=entries, details=OCTOCAT, token=TOKEN)

    assert isinstance(plan, Refuse)
    assert isinstance(plan.error, DuplicateTokenError)


@pytest.mark.unit
def test_an_unverified_entry_holding_the_token_is_adopted_and_renamed() -> None:
    entries = {"uat-a": unverified(TOKEN)}

    plan = plan_registration(entries=entries, details=OCTOCAT, token=TOKEN)

    assert plan == Adopt(old_name="uat-a", new_name="github-octocat")


@pytest.mark.unit
def test_an_unverified_entry_already_named_as_derived_only_records_the_account() -> (
    None
):
    entries = {"github-octocat": unverified(TOKEN)}

    plan = plan_registration(entries=entries, details=OCTOCAT, token=TOKEN)

    assert plan == RecordAccount(name="github-octocat")


@pytest.mark.unit
def test_adoption_is_refused_when_another_unverified_entry_uses_the_derived_name() -> (
    None
):
    entries = {"uat-a": unverified(TOKEN), "github-octocat": unverified(OTHER)}

    plan = plan_registration(entries=entries, details=OCTOCAT, token=TOKEN)

    assert isinstance(plan, Refuse)
    assert isinstance(plan.error, NameInUseError)


@pytest.mark.unit
def test_a_verified_entry_holding_the_token_of_an_unregistered_account_is_refused() -> (
    None
):
    entries = {"legacy": verified(TOKEN, SAM)}

    plan = plan_registration(entries=entries, details=OCTOCAT, token=TOKEN)

    assert isinstance(plan, Refuse)
    assert isinstance(plan.error, DuplicateTokenError)


@pytest.mark.unit
def test_a_derived_name_used_by_an_unverified_entry_is_refused_without_a_suffix() -> (
    None
):
    entries = {"github-octocat": unverified(OTHER)}

    plan = plan_registration(entries=entries, details=OCTOCAT, token=TOKEN)

    assert isinstance(plan, Refuse)
    assert isinstance(plan.error, NameInUseError)
    assert "github-octocat" in str(plan.error)


@pytest.mark.unit
def test_a_different_verified_account_holding_the_name_gives_the_suffixed_name() -> (
    None
):
    other = AccountDetails(provider="github", account_name="octocat", account_id="9999")
    entries = {"github-octocat": verified(OTHER, other)}

    plan = plan_registration(entries=entries, details=OCTOCAT, token=TOKEN)

    assert plan == Create(name="github-octocat-1001")


@pytest.mark.unit
@pytest.mark.parametrize("provider", ["unknown", "mastodon"])
def test_an_unusable_provider_is_refused(provider: str) -> None:
    details = AccountDetails(provider=provider, account_name="x", account_id="5")

    plan = plan_registration(entries={}, details=details, token=TOKEN)

    assert isinstance(plan, Refuse)
    assert isinstance(plan.error, NameNotDerivableError)


@pytest.mark.unit
def test_an_empty_token_is_never_held_by_anyone() -> None:
    entries = {"one": unverified(""), "two": unverified("")}

    plan = plan_registration(entries=entries, details=OCTOCAT, token="")

    assert plan == Create(name="github-octocat")


@pytest.mark.unit
def test_two_entries_without_a_token_do_not_conflict_with_a_new_token() -> None:
    entries = {"one": unverified(""), "two": unverified("")}

    plan = plan_registration(entries=entries, details=OCTOCAT, token=TOKEN)

    assert plan == Create(name="github-octocat")


@pytest.mark.unit
def test_the_decision_never_changes_its_input() -> None:
    entries = {"uat-a": unverified(TOKEN), "legacy": verified(OTHER, SAM)}
    before = copy.deepcopy(entries)

    plan_registration(entries=entries, details=OCTOCAT, token=TOKEN)

    assert entries == before


@pytest.mark.unit
def test_outcomes_have_the_documented_values() -> None:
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
    entries: dict[str, Entry] = {name: unverified(f"token-{name}") for name in names}
    token = TOKEN
    if 0 <= holder_index < len(names):
        token = f"token-{names[holder_index]}"
    details = AccountDetails(
        provider=provider, account_name="octocat", account_id="1001"
    )

    plan = plan_registration(entries=entries, details=details, token=token)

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
