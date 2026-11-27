"""BDD: how a verified account is registered (US1, FR-005a, FR-009 to FR-011)."""

import pytest
from pytest_bdd import given, parsers, scenarios, then, when

from aoc_framework.users.models import AccountDetails
from aoc_framework.users.registration import (
    Adopt,
    Create,
    RecordAccount,
    Refuse,
    ReplaceToken,
    plan_registration,
)

pytestmark = pytest.mark.bdd

scenarios("features/registration_decisions.feature")


@given(parsers.parse('the entry "{name}" holds token "{token}" recorded as "{owner}"'))
def an_entry(context, name: str, token: str, owner: str) -> None:
    provider, account_name, account_id = owner.split(".")
    context.setdefault("entries", {})[name] = {
        "token": token,
        "provider": provider,
        "account_name": account_name,
        "account_id": account_id,
    }


@given(parsers.parse('the never-verified entry "{name}" holds token "{token}"'))
def a_never_verified_entry(context, name: str, token: str) -> None:
    context.setdefault("entries", {})[name] = {"token": token}


@given(parsers.parse('the never-verified entry "{name}" holds no token'))
def an_entry_without_a_token(context, name: str) -> None:
    context.setdefault("entries", {})[name] = {"token": ""}


@when(parsers.parse('the account "{owner}" is registered with token "{token}"'))
def the_account_is_registered(context, owner: str, token: str) -> None:
    provider, account_name, account_id = owner.split(".")
    details = AccountDetails(
        provider=provider, account_name=account_name, account_id=account_id
    )
    context["plan"] = plan_registration(
        entries=context.get("entries", {}), details=details, token=token
    )


@then(parsers.parse('the plan is to create "{name}"'))
def plan_create(context, name: str) -> None:
    assert context["plan"] == Create(name=name)


@then(parsers.parse('the plan is to replace the token of "{name}"'))
def plan_replace(context, name: str) -> None:
    assert context["plan"] == ReplaceToken(name=name)


@then(parsers.parse('the plan is to adopt "{old}" as "{new}"'))
def plan_adopt(context, old: str, new: str) -> None:
    assert context["plan"] == Adopt(old_name=old, new_name=new)


@then(parsers.parse('the plan is to record the account on "{name}"'))
def plan_record(context, name: str) -> None:
    assert context["plan"] == RecordAccount(name=name)


@then(parsers.parse('the plan is refused with "{error_name}"'))
def plan_refused(context, error_name: str) -> None:
    plan = context["plan"]
    assert isinstance(plan, Refuse)
    assert type(plan.error).__name__ == error_name
