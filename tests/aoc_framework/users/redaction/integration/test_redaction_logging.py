"""Integration tests: the redaction filter on the real aocd loggers (FR-007, SC-002)."""

# Standard libraries
import logging

# Third-party packages
import aocd.utils  # noqa: F401  # imported so the real aocd loggers exist
import pytest

# Local application
from aoc_framework.users.redaction import TOKEN_FILTER, attach_to_aocd_loggers

TOKEN = "0123456789abcdef"  # made-up value, not a real token


def existing_aocd_logger_names() -> list[str]:
    """Return the names of the ``aocd`` logger and each existing ``aocd.*`` logger."""
    names = {"aocd"}
    names.update(
        name for name in logging.root.manager.loggerDict if name.startswith("aocd.")
    )
    return sorted(names)


@pytest.mark.integration
@pytest.mark.parametrize("level", [logging.DEBUG, logging.INFO, logging.WARNING])
def test_aocd_utils_log_line_is_masked_at_every_level(
    caplog: pytest.LogCaptureFixture, level: int
) -> None:
    """Show that aocd utils log line is masked at every level."""
    # Arrange
    TOKEN_FILTER.register(token=TOKEN)
    attach_to_aocd_loggers()

    # Act
    with caplog.at_level(level, logger="aocd"):
        logging.getLogger("aocd.utils").log(
            level, "session %s is dead - status_code=%s", TOKEN, 302
        )

    # Assert
    assert TOKEN not in caplog.text
    assert "session ...cdef is dead - status_code=302" in caplog.text


@pytest.mark.integration
@pytest.mark.parametrize(
    "logger_name", ["aocd", "aocd.models", "aocd.cookies", "aocd.runner"]
)
def test_records_from_other_aocd_loggers_are_masked_too(
    caplog: pytest.LogCaptureFixture, logger_name: str
) -> None:
    """Show that records from other aocd loggers are masked too."""
    # Arrange
    TOKEN_FILTER.register(token=TOKEN)
    attach_to_aocd_loggers()

    # Act
    with caplog.at_level(logging.INFO, logger="aocd"):
        logging.getLogger(logger_name).warning("using token %s", TOKEN)

    # Assert
    assert TOKEN not in caplog.text
    assert "using token ...cdef" in caplog.text


@pytest.mark.integration
def test_attaching_twice_adds_the_filter_once_to_each_logger() -> None:
    """Show that attaching twice adds the filter once to each logger."""
    # Act
    attach_to_aocd_loggers()
    attach_to_aocd_loggers()

    # Assert
    for name in existing_aocd_logger_names():
        assert logging.getLogger(name).filters.count(TOKEN_FILTER) == 1


@pytest.mark.integration
def test_loggers_created_later_are_covered_only_after_attaching_again(
    caplog: pytest.LogCaptureFixture,
) -> None:
    """Show that loggers created later are covered only after attaching again."""
    # Arrange
    TOKEN_FILTER.register(token=TOKEN)
    attach_to_aocd_loggers()

    # Act
    late = logging.getLogger("aocd.created_after_attach")

    # Assert
    assert TOKEN_FILTER not in late.filters

    attach_to_aocd_loggers()
    with caplog.at_level(logging.INFO, logger="aocd"):
        late.warning("token %s", TOKEN)

    assert TOKEN_FILTER in late.filters
    assert TOKEN not in caplog.text
