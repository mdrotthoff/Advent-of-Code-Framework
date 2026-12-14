"""BDD: derived local names (US1, FR-002 to FR-006)."""

# Standard libraries
from collections.abc import Callable  # pytest-bdd reads annotations at run time
from typing import Any

# Third-party packages
import pytest
from pytest_bdd import given, parsers, scenarios, then, when

# Local application
from aoc_framework.users.models import AccountDetails
from aoc_framework.users.naming import derive_name

pytestmark = pytest.mark.bdd

scenarios("derived_names.feature")


@given(
    parsers.parse('an account at "{provider}" named "{name}" with id "{account_id}"')
)
def an_account(
    context: dict[str, Any], provider: str, name: str, account_id: str
) -> None:
    """Given an account at "<provider>" named "<name>" with id "<account_id>"."""
    context["details"] = AccountDetails(
        provider=provider, account_name=name, account_id=account_id
    )


@given(
    parsers.parse(
        'an account at "{provider}" named "{char}" repeated {count:d} times '
        'with id "{account_id}"'
    )
)
def a_long_named_account(
    context: dict[str, Any], provider: str, char: str, count: int, account_id: str
) -> None:
    """Given an account at <provider> named <char> repeated <count> times."""
    context["details"] = AccountDetails(
        provider=provider, account_name=char * count, account_id=account_id
    )


@given(parsers.parse('the names "{names}" are held by other accounts'))
def names_are_held(context: dict[str, Any], names: str) -> None:
    """Given the names "<names>" are held by other accounts."""
    context["taken"] = [name.strip() for name in names.split(",")]


@when("the local name is derived")
def the_local_name_is_derived(
    context: dict[str, Any], capture: Callable[[Callable[[], object]], None]
) -> None:
    """When the local name is derived."""
    taken = context.get("taken", [])
    capture(lambda: derive_name(details=context["details"], taken=taken))


@then(parsers.parse('the local name is "{name}"'))
def the_local_name_is(context: dict[str, Any], name: str) -> None:
    """Then the local name is "<name>"."""
    result = context["result"]
    assert result == name or (
        len(name) < len(result) == 32 and result.startswith(name)
    ), result


@then(parsers.parse("the local name has {length:d} characters"))
def the_local_name_has_length(context: dict[str, Any], length: int) -> None:
    """Then the local name has <length> characters."""
    assert len(context["result"]) == length
