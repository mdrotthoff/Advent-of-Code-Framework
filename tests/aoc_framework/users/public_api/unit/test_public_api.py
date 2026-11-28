"""Unit tests for the public API of ``aoc_framework.users`` (FR-002, contract)."""

import annotationlib
import inspect

import pytest

from aoc_framework import users
from aoc_framework.users import errors

EXPECTED_PARAMETERS = {
    "remove_user": ["name", "purge_data"],
    "list_users": [],
    "get_user": ["name", "owner_of"],
    "check_token": ["name", "owner_of", "allow_owner_change"],
    "guard_dead_token": ["user"],
    "refresh_token": [
        "name",
        "allow_owner_change",
        "login_timeout",
        "poll_interval",
        "driver_factory",
        "sleep",
        "owner_of",
    ],
    "sign_in": [
        "login_timeout",
        "poll_interval",
        "driver_factory",
        "sleep",
        "owner_of",
    ],
    "enter_token": ["prompt", "owner_of"],
    "derive_name": ["details", "taken"],
    "align_user_name": ["name"],
    "plain_firefox_factory": [
        "firefox",
        "profile_parent",
        "grace_seconds",
        "terminate_wait_seconds",
        "popen",
        "sleep",
        "which",
        "monotonic",
        "start_failure_seconds",
    ],
    "configure_aocd": ["data_dir", "create"],
}


def signature_of(function_name: str) -> inspect.Signature:
    """Return a public function's signature without resolving type-only names."""
    return inspect.signature(
        getattr(users, function_name),
        annotation_format=annotationlib.Format.FORWARDREF,
    )


@pytest.mark.unit
@pytest.mark.parametrize("function_name", sorted(EXPECTED_PARAMETERS))
def test_every_public_function_takes_only_positional_or_keyword_parameters(
    function_name: str,
) -> None:
    signature = signature_of(function_name)

    kinds = {parameter.kind for parameter in signature.parameters.values()}
    assert kinds <= {inspect.Parameter.POSITIONAL_OR_KEYWORD}
    assert list(signature.parameters) == EXPECTED_PARAMETERS[function_name]


@pytest.mark.unit
@pytest.mark.parametrize("function_name", sorted(EXPECTED_PARAMETERS))
def test_no_public_function_has_an_implicit_default_user(function_name: str) -> None:
    parameters = signature_of(function_name).parameters

    for required in ("name", "user"):
        if required in parameters:
            assert parameters[required].default is inspect.Parameter.empty


@pytest.mark.unit
def test_every_user_error_is_exported() -> None:
    declared = {
        name
        for name, value in vars(errors).items()
        if inspect.isclass(value) and issubclass(value, errors.UserError)
    }

    assert declared <= set(users.__all__)
    assert all(getattr(users, name) is getattr(errors, name) for name in declared)


@pytest.mark.unit
def test_all_names_resolve_and_the_expected_types_are_exported() -> None:
    assert all(hasattr(users, name) for name in users.__all__)
    assert {"AocUser", "AccountDetails", "UserSummary"} <= set(users.__all__)
    assert set(EXPECTED_PARAMETERS) <= set(users.__all__)


@pytest.mark.unit
@pytest.mark.parametrize("name", ["add_user", "replace_token"])
def test_the_functions_that_create_unverified_entries_are_not_public(name: str) -> None:
    assert not hasattr(users, name)
    assert name not in users.__all__


@pytest.mark.unit
@pytest.mark.parametrize("name", ["add_user", "replace_token"])
def test_they_stay_internal_functions_of_the_registry(name: str) -> None:
    from aoc_framework.users import registry  # noqa: PLC0415  # the module under check

    function = getattr(registry, name)

    assert inspect.isfunction(function)
    assert "internal" in (function.__doc__ or "").lower()


@pytest.mark.unit
def test_every_public_function_is_covered_by_the_parameter_table() -> None:
    public_functions = {
        name for name in users.__all__ if inspect.isfunction(getattr(users, name))
    }

    assert public_functions - set(EXPECTED_PARAMETERS) == set()
