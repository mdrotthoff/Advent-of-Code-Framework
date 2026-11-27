"""Integration tests: errors logged under the filter keep tokens out (FR-007)."""

import logging

import pytest

from aoc_framework.users.redaction import TOKEN_FILTER, attach_to_aocd_loggers


def raise_error(error: Exception) -> None:
    """Raise ``error``; a helper so the raise sits outside the ``try`` body."""
    raise error


@pytest.mark.integration
def test_logged_errors_and_tracebacks_contain_no_full_token(
    error_cases, full_token: str, caplog: pytest.LogCaptureFixture
) -> None:
    TOKEN_FILTER.register(token=full_token)
    logger = logging.getLogger("aocd.errors_integration")
    attach_to_aocd_loggers()

    with caplog.at_level(logging.INFO, logger="aocd"):
        for error_type, kwargs, _required in error_cases:
            try:
                raise_error(error_type(**kwargs))
            except error_type:
                logger.exception("failed with token %s", full_token)

    assert full_token not in caplog.text
    assert caplog.text.count("Traceback") == len(error_cases)
