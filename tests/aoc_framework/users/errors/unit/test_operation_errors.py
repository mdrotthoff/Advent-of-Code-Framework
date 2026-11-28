"""Unit tests: the terminal and display errors name the operation (FR-011, SC-005)."""

import pickle

import pytest

from aoc_framework import users
from aoc_framework.users.errors import NoDisplayError, NotInteractiveError, UserError

OPERATIONS = ["sign_in", "enter_token", "refresh_token"]


@pytest.mark.unit
@pytest.mark.parametrize("operation", OPERATIONS)
def test_the_terminal_error_names_the_operation_and_the_replaced_input(
    operation: str,
) -> None:
    message = str(NotInteractiveError(operation=operation))

    assert operation in message
    assert "interactive terminal" in message
    assert "here-document" in message
    assert "pipe" in message


@pytest.mark.unit
@pytest.mark.parametrize("operation", OPERATIONS)
def test_the_display_error_names_the_operation(operation: str) -> None:
    message = str(NoDisplayError(operation=operation))

    assert operation in message
    assert "display" in message
    assert "DISPLAY" in message


@pytest.mark.unit
@pytest.mark.parametrize("error_type", [NotInteractiveError, NoDisplayError])
def test_the_details_are_public_and_are_a_copy(
    error_type: type[NotInteractiveError | NoDisplayError],
) -> None:
    error = error_type(operation="sign_in")

    assert error.details == {"operation": "sign_in"}
    error.details["operation"] = "changed"
    assert error.details == {"operation": "sign_in"}


@pytest.mark.unit
@pytest.mark.parametrize("error_type", [NotInteractiveError, NoDisplayError])
def test_the_errors_survive_pickling(
    error_type: type[NotInteractiveError | NoDisplayError],
) -> None:
    error = error_type(operation="enter_token")

    copy = pickle.loads(pickle.dumps(error))  # noqa: S301  # our own error object

    assert type(copy) is error_type
    assert str(copy) == str(error)
    assert copy.details == error.details


@pytest.mark.unit
def test_the_class_names_the_base_and_the_exports_are_unchanged() -> None:
    assert issubclass(NotInteractiveError, UserError)
    assert issubclass(NoDisplayError, UserError)
    assert users.NotInteractiveError is NotInteractiveError
    assert users.NoDisplayError is NoDisplayError
