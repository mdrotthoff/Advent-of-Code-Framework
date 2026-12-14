"""BDD: how a verified account is registered (US1, FR-005a, FR-009 to FR-011)."""

# Standard libraries
from typing import Any

# Third-party packages
import pytest
from pytest_bdd import given, parsers, scenarios, then, when

# Local application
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

scenarios("registration_decisions.feature")


@given(parsers.parse('the entry "{name}" holds token "{token}" recorded as "{owner}"'))
def an_entry(context: dict[str, Any], name: str, token: str, owner: str) -> None:
    """Given the entry "<name>" holds token "<token>" recorded as "<owner>"."""
    provider, account_name, account_id = owner.split(".")
    context.setdefault("entries", {})[name] = {
        "token": token,
        "provider": provider,
        "account_name": account_name,
        "account_id": account_id,
    }


@given(parsers.parse('the never-verified entry "{name}" holds token "{token}"'))
def a_never_verified_entry(context: dict[str, Any], name: str, token: str) -> None:
    """Given the never-verified entry "<name>" holds token "<token>"."""
    context.setdefault("entries", {})[name] = {"token": token}


@given(parsers.parse('the never-verified entry "{name}" holds no token'))
def an_entry_without_a_token(context: dict[str, Any], name: str) -> None:
    """Given the never-verified entry "<name>" holds no token."""
    context.setdefault("entries", {})[name] = {"token": ""}


@when(parsers.parse('the account "{owner}" is registered with token "{token}"'))
def the_account_is_registered(context: dict[str, Any], owner: str, token: str) -> None:
    """When the account "<owner>" is registered with token "<token>"."""
    provider, account_name, account_id = owner.split(".")
    details = AccountDetails(
        provider=provider, account_name=account_name, account_id=account_id
    )
    context["plan"] = plan_registration(
        entries=context.get("entries", {}), details=details, token=token
    )


@then(parsers.parse('the plan is to create "{name}"'))
def plan_create(context: dict[str, Any], name: str) -> None:
    """Then the plan is to create "<name>"."""
    assert context["plan"] == Create(name=name)


@then(parsers.parse('the plan is to replace the token of "{name}"'))
def plan_replace(context: dict[str, Any], name: str) -> None:
    """Then the plan is to replace the token of "<name>"."""
    assert context["plan"] == ReplaceToken(name=name)


@then(parsers.parse('the plan is to adopt "{old}" as "{new}"'))
def plan_adopt(context: dict[str, Any], old: str, new: str) -> None:
    """Then the plan is to adopt "<old>" as "<new>"."""
    assert context["plan"] == Adopt(old_name=old, new_name=new)


@then(parsers.parse('the plan is to record the account on "{name}"'))
def plan_record(context: dict[str, Any], name: str) -> None:
    """Then the plan is to record the account on "<name>"."""
    assert context["plan"] == RecordAccount(name=name)


@then(parsers.parse('the plan is refused with "{error_name}"'))
def plan_refused(context: dict[str, Any], error_name: str) -> None:
    """Then the plan is refused with "<error_name>"."""
    plan = context["plan"]
    assert isinstance(plan, Refuse)
    assert type(plan.error).__name__ == error_name
