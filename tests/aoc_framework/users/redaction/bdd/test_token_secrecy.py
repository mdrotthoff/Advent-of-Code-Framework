"""BDD: tokens are shown only masked (US2-4, FR-007, SC-002)."""

import logging

import pytest
from pytest_bdd import given, parsers, scenarios, then, when

from aoc_framework.users.redaction import TOKEN_FILTER, attach_to_aocd_loggers
from aoc_framework.users.registry import get_user

pytestmark = pytest.mark.bdd

scenarios("features/token_secrecy.feature")


@given(parsers.parse('the token "{token}" is registered for redaction'))
def the_token_is_registered_for_redaction(token: str) -> None:
    TOKEN_FILTER.register(token=token)
    attach_to_aocd_loggers()


@when("a log line containing that token is written by aocd")
def a_log_line_containing_that_token_is_written(caplog) -> None:
    caplog.set_level(logging.INFO, logger="aocd.utils")
    token = "0123456789abcdef"  # made-up value
    logging.getLogger("aocd.utils").info("session %s is dead", token)


@when(parsers.parse('the representation of user "{name}" is shown'))
def the_representation_is_shown(context, name: str) -> None:
    context["representation"] = repr(get_user(name=name))


@then(parsers.parse('the captured log shows "{text}"'))
def the_captured_log_shows(caplog, text: str) -> None:
    assert text in caplog.text


@then(parsers.parse('the captured log does not show "{text}"'))
def the_captured_log_does_not_show(caplog, text: str) -> None:
    assert text not in caplog.text


@then(parsers.parse('the representation does not contain "{text}"'))
def the_representation_does_not_contain(context, text: str) -> None:
    assert text not in str(context["representation"])


@then(parsers.parse('the representation contains "{text}"'))
def the_representation_contains(context, text: str) -> None:
    assert text in str(context["representation"])
