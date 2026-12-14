"""Integration tests: errors logged under the filter keep tokens out (FR-007)."""

# Standard libraries
import logging

# Third-party packages
import pytest

# Local application
from aoc_framework.users.errors import UserError
from aoc_framework.users.redaction import TOKEN_FILTER, attach_to_aocd_loggers


def raise_error(error: Exception) -> None:
    """Raise ``error``; a helper so the raise sits outside the ``try`` body."""
    raise error


@pytest.mark.integration
def test_logged_errors_and_tracebacks_contain_no_full_token(
    error_cases: list[tuple[type[UserError], dict[str, object], list[str]]],
    full_token: str,
    caplog: pytest.LogCaptureFixture,
) -> None:
    """Show that logged errors and tracebacks contain no full token."""
    # Arrange
    TOKEN_FILTER.register(token=full_token)
    logger = logging.getLogger("aocd.errors_integration")
    attach_to_aocd_loggers()

    # Act
    with caplog.at_level(logging.INFO, logger="aocd"):
        for error_type, kwargs, _required in error_cases:
            try:
                raise_error(error_type(**kwargs))  # pyrefly: ignore[bad-argument-type]  # the table's keyword arguments are typed object and fit each class
            except error_type:
                logger.exception("failed with token %s", full_token)

    # Assert
    assert full_token not in caplog.text
    assert caplog.text.count("Traceback") == len(error_cases)
