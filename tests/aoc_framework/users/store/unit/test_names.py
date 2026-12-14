"""Unit tests for user-name validation (FR-004)."""

# Standard libraries
# None

# Third-party packages
import pytest

# Local application
from aoc_framework.users.errors import InvalidUserNameError
from aoc_framework.users.store import validate_name

VALID_NAMES = ["a", "alex", "alex-2", "alex_2", "a" * 32, "x0-_9"]
INVALID_NAMES = [
    ("", "empty"),
    ("a" * 33, "33"),
    ("Alex", "upper"),
    ("aLex", "upper"),
    ("1alex", "start"),
    ("-alex", "start"),
    ("_alex", "start"),
    ("al ex", "character"),
    ("alex\n", "character"),
    ("alex.sam", "character"),
    ("álex", "start"),
    ("alexé", "character"),
]


@pytest.mark.unit
@pytest.mark.parametrize("name", VALID_NAMES)
def test_valid_names_are_accepted_and_returned_unchanged(name: str) -> None:
    """Show that valid names are accepted and returned unchanged."""
    # Act / Assert
    assert validate_name(name=name) == name


@pytest.mark.unit
@pytest.mark.parametrize(("name", "reason_word"), INVALID_NAMES)
def test_invalid_names_are_rejected_with_the_allowed_form(
    name: str, reason_word: str
) -> None:
    """Show that invalid names are rejected with the allowed form."""
    # Act / Assert
    with pytest.raises(InvalidUserNameError) as raised:
        validate_name(name=name)

    message = str(raised.value)
    assert reason_word in message
    assert "^[a-z][a-z0-9_-]{0,31}$" in message


@pytest.mark.unit
def test_upper_case_names_are_never_converted() -> None:
    """Show that upper case names are never converted."""
    # Act / Assert
    with pytest.raises(InvalidUserNameError):
        validate_name(name="Alex")
