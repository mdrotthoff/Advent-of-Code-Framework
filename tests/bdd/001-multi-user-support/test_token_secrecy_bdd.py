"""BDD: tokens are shown only masked (US2-4, FR-007, SC-002)."""

# Standard libraries
import logging
from typing import Any

# Third-party packages
import pytest
from pytest_bdd import given, parsers, scenarios, then, when

# Local application
from aoc_framework.users.redaction import TOKEN_FILTER, attach_to_aocd_loggers
from aoc_framework.users.registry import get_user

pytestmark = pytest.mark.bdd

scenarios("token_secrecy.feature")


@given(parsers.parse('the token "{token}" is registered for redaction'))
def the_token_is_registered_for_redaction(token: str) -> None:
    """Given the token "<token>" is registered for redaction."""
    TOKEN_FILTER.register(token=token)
    attach_to_aocd_loggers()


@when("a log line containing that token is written by aocd")
def a_log_line_containing_that_token_is_written(
    caplog: pytest.LogCaptureFixture,
) -> None:
    """When a log line containing that token is written by aocd."""
    caplog.set_level(logging.INFO, logger="aocd.utils")
    token = "0123456789abcdef"  # made-up value
    logging.getLogger("aocd.utils").info("session %s is dead", token)


@when(parsers.parse('the representation of user "{name}" is shown'))
def the_representation_is_shown(context: dict[str, Any], name: str) -> None:
    """When the representation of user "<name>" is shown."""
    context["representation"] = repr(get_user(name=name))


@then(parsers.parse('the captured log shows "{text}"'))
def the_captured_log_shows(caplog: pytest.LogCaptureFixture, text: str) -> None:
    """Then the captured log shows "<text>"."""
    assert text in caplog.text


@then(parsers.parse('the captured log does not show "{text}"'))
def the_captured_log_does_not_show(caplog: pytest.LogCaptureFixture, text: str) -> None:
    """Then the captured log does not show "<text>"."""
    assert text not in caplog.text


@then(parsers.parse('the representation does not contain "{text}"'))
def the_representation_does_not_contain(context: dict[str, Any], text: str) -> None:
    """Then the representation does not contain "<text>"."""
    assert text not in str(context["representation"])


@then(parsers.parse('the representation contains "{text}"'))
def the_representation_contains(context: dict[str, Any], text: str) -> None:
    """Then the representation contains "<text>"."""
    assert text in str(context["representation"])
