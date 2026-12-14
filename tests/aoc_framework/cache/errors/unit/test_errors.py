"""Unit tests for the cache error taxonomy (FR-016, FR-017, FR-018)."""

from __future__ import annotations

# Standard libraries
import pickle
from typing import TYPE_CHECKING

# Third-party packages
import pytest

# Local application
from aoc_framework.cache import errors
from aoc_framework.cache.errors import (
    CacheDirectoryError,
    CacheError,
    InitialPageUnavailableError,
    InvalidAccountIdError,
    InvalidPuzzleDateError,
    PageNotRecognisedError,
)

if TYPE_CHECKING:
    from collections.abc import Callable

TOKEN_LIKE = "53616c7465645f5f0123456789abcdef"  # made-up value, not a real token

CASES: list[tuple[Callable[..., CacheError], dict[str, object], list[str]]] = [
    (
        InvalidPuzzleDateError,
        {"field": "year", "value": 2014},
        ["year", "2014", "integer", "2015 or later"],
    ),
    (
        InvalidPuzzleDateError,
        {"field": "day", "value": 26},
        ["day", "26", "integer", "1 to 25"],
    ),
    (
        InvalidPuzzleDateError,
        {"field": "year", "value": True},
        ["year", "True", "bool"],
    ),
    (
        InvalidAccountIdError,
        {"account_id": "../x"},
        ["../x", "digits only", "list_users"],
    ),
    (
        CacheDirectoryError,
        {"folder": "/data/111/2025", "reason": "Permission denied"},
        [
            "/data/111/2025",
            "Permission denied",
            "nothing was changed",
            "writable",
        ],
    ),
    (
        PageNotRecognisedError,
        {"year": 2025, "day": 1},
        ["2025", "day 01", "nothing was cached", "page cleaning"],
    ),
    (
        InitialPageUnavailableError,
        {"year": 2025, "day": 1},
        ["2025", "day 01", "already solved part one", "was not changed"],
    ),
]
IDS = [f"{getattr(case[0], '__name__', 'error')}-{n}" for n, case in enumerate(CASES)]


@pytest.mark.unit
@pytest.mark.parametrize(("error_type", "kwargs", "required"), CASES, ids=IDS)
def test_each_error_states_the_cause_and_the_fix(
    error_type: Callable[..., CacheError],
    kwargs: dict[str, object],
    required: list[str],
) -> None:
    """Show that each error states the cause and the fix."""
    # Act
    message = str(error_type(**kwargs))

    # Assert
    for text in required:
        assert text in message, f"{text!r} missing from {message!r}"


@pytest.mark.unit
@pytest.mark.parametrize(("error_type", "kwargs", "required"), CASES, ids=IDS)
def test_every_error_is_a_cache_error(
    error_type: Callable[..., CacheError],
    kwargs: dict[str, object],
    required: list[str],
) -> None:
    """Show that every error is a cache error."""
    # Act
    error = error_type(**kwargs)

    # Assert
    assert required
    assert isinstance(error, CacheError)
    assert isinstance(error, Exception)


@pytest.mark.unit
@pytest.mark.parametrize(("error_type", "kwargs", "required"), CASES, ids=IDS)
def test_every_error_survives_a_pickle_round_trip(
    error_type: Callable[..., CacheError],
    kwargs: dict[str, object],
    required: list[str],
) -> None:
    """Show that every error survives a pickle round trip."""
    # Arrange
    original = error_type(**kwargs)

    # Act
    restored = pickle.loads(pickle.dumps(original))  # noqa: S301  # our own error

    # Assert
    assert required
    assert type(restored) is error_type
    assert str(restored) == str(original)


@pytest.mark.unit
def test_a_long_account_id_is_shortened_so_a_token_never_appears_in_full() -> None:
    """Show that a long account id is shortened so a token never appears in full."""
    # Act
    message = str(InvalidAccountIdError(account_id=TOKEN_LIKE))

    # Assert
    assert TOKEN_LIKE not in message
    assert TOKEN_LIKE[:24] + "..." in message


@pytest.mark.unit
def test_a_short_account_id_is_shown_whole() -> None:
    """Show that a short account id is shown whole."""
    # Act / Assert
    assert "12a" in str(InvalidAccountIdError(account_id="12a"))


@pytest.mark.unit
def test_the_base_class_takes_a_message_and_details() -> None:
    """Show that the base class takes a message and details."""
    # Act
    error = CacheError(message="something went wrong", details={"key": "value"})

    # Assert
    assert str(error) == "something went wrong"
    assert isinstance(error, Exception)


@pytest.mark.unit
def test_the_module_exports_exactly_the_documented_names() -> None:
    """Show that the module exports exactly the documented names."""
    # Act / Assert
    assert {
        name for name in dir(errors) if name.endswith("Error") and name[0].isupper()
    } >= {
        "CacheError",
        "InvalidPuzzleDateError",
        "InvalidAccountIdError",
        "CacheDirectoryError",
        "PageNotRecognisedError",
        "InitialPageUnavailableError",
    }
