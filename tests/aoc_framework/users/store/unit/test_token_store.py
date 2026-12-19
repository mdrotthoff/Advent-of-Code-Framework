"""Unit tests for the token store (FR-004, FR-005, FR-007, FR-008, FR-009)."""

from __future__ import annotations

# Standard libraries
import json
import logging
from functools import partial
from typing import TYPE_CHECKING

# Third-party packages
import pytest

# Local application
from aoc_framework.users.errors import (
    DamagedTokenFileError,
    DuplicateTokenError,
    InvalidUserNameError,
    UnknownUserError,
    UserExistsError,
)
from aoc_framework.users.redaction import TOKEN_FILTER
from aoc_framework.users.store import TokenStore

if TYPE_CHECKING:
    from pathlib import Path

    from pytest_mock import MockerFixture

FIRST = "aaaa1111bbbb2222"
SECOND = "cccc3333dddd4444"


def make_store(tmp_path: Path) -> TokenStore:
    """Return a token store in a not-yet-created ``aoc-data`` folder."""
    return TokenStore(directory=tmp_path / "aoc-data")


def file_json(store: TokenStore) -> dict[str, object]:
    """Return the entries of the combined file as written."""
    return json.loads(store.path.read_text(encoding="utf-8"))["accounts"]


@pytest.mark.unit
def test_add_and_read_back_tokens(tmp_path: Path) -> None:
    """Show that add and read back tokens."""
    # Arrange
    store = make_store(tmp_path)

    store.add(name="sam", token=SECOND)

    # Act
    store.add(name="alex", token=FIRST)

    # Assert
    assert store.names() == ["alex", "sam"]
    assert store.token_for(name="alex") == FIRST
    assert file_json(store) == {"alex": {"token": FIRST}, "sam": {"token": SECOND}}


@pytest.mark.unit
def test_a_user_can_be_registered_without_a_token(tmp_path: Path) -> None:
    """Show that a user can be registered without a token."""
    # Arrange
    store = make_store(tmp_path)

    # Act
    store.add(name="alex")

    # Assert
    assert store.names() == ["alex"]
    assert store.token_for(name="alex") == ""
    assert file_json(store) == {"alex": {"token": ""}}


@pytest.mark.unit
def test_empty_tokens_are_exempt_from_the_uniqueness_rule(tmp_path: Path) -> None:
    """Show that empty tokens are exempt from the uniqueness rule."""
    # Arrange
    store = make_store(tmp_path)

    store.add(name="alex")

    # Act
    store.add(name="sam")

    # Assert
    assert store.names() == ["alex", "sam"]


@pytest.mark.unit
def test_a_token_already_registered_under_another_name_is_refused(
    tmp_path: Path,
) -> None:
    """Show that a token already registered under another name is refused."""
    # Arrange
    store = make_store(tmp_path)
    store.add(name="alex", token=FIRST)

    # Act / Assert
    with pytest.raises(DuplicateTokenError) as raised:
        store.add(name="sam", token=FIRST)

    assert "alex" in str(raised.value)
    assert store.names() == ["alex"]


@pytest.mark.unit
def test_adding_an_existing_name_is_refused(tmp_path: Path) -> None:
    """Show that adding an existing name is refused."""
    # Arrange
    store = make_store(tmp_path)
    store.add(name="alex", token=FIRST)

    # Act / Assert
    with pytest.raises(UserExistsError):
        store.add(name="alex", token=SECOND)

    assert store.token_for(name="alex") == FIRST


@pytest.mark.unit
def test_replace_changes_only_that_users_token(tmp_path: Path) -> None:
    """Show that replace changes only that users token."""
    # Arrange
    store = make_store(tmp_path)
    store.add(name="alex", token=FIRST)
    store.add(name="sam", token=SECOND)

    # Act
    store.replace(name="alex", token="eeee5555ffff6666")

    # Assert
    assert store.token_for(name="alex") == "eeee5555ffff6666"
    assert store.token_for(name="sam") == SECOND


@pytest.mark.unit
def test_replace_can_give_a_tokenless_user_a_token(tmp_path: Path) -> None:
    """Show that replace can give a tokenless user a token."""
    # Arrange
    store = make_store(tmp_path)
    store.add(name="alex")

    # Act
    store.replace(name="alex", token=FIRST)

    # Assert
    assert store.token_for(name="alex") == FIRST


@pytest.mark.unit
def test_replace_keeping_the_same_token_for_the_same_user_is_allowed(
    tmp_path: Path,
) -> None:
    """Show that replace keeping the same token for the same user is allowed."""
    # Arrange
    store = make_store(tmp_path)
    store.add(name="alex", token=FIRST)

    # Act
    store.replace(name="alex", token=FIRST)

    # Assert
    assert store.token_for(name="alex") == FIRST


@pytest.mark.unit
def test_replace_refuses_a_token_held_by_another_user(tmp_path: Path) -> None:
    """Show that replace refuses a token held by another user."""
    # Arrange
    store = make_store(tmp_path)
    store.add(name="alex", token=FIRST)
    store.add(name="sam", token=SECOND)

    # Act / Assert
    with pytest.raises(DuplicateTokenError):
        store.replace(name="sam", token=FIRST)


@pytest.mark.unit
def test_replace_with_an_empty_token_is_a_programming_error(tmp_path: Path) -> None:
    """Show that replace with an empty token is a programming error."""
    # Arrange
    store = make_store(tmp_path)
    store.add(name="alex", token=FIRST)

    # Act / Assert
    with pytest.raises(ValueError, match="empty"):
        store.replace(name="alex", token="")


@pytest.mark.unit
def test_remove_deletes_only_that_user(tmp_path: Path) -> None:
    """Show that remove deletes only that user."""
    # Arrange
    store = make_store(tmp_path)
    store.add(name="alex", token=FIRST)
    store.add(name="sam", token=SECOND)

    # Act
    store.remove(name="alex")

    # Assert
    assert store.names() == ["sam"]
    assert file_json(store) == {"sam": {"token": SECOND}}


@pytest.mark.unit
@pytest.mark.parametrize("operation", ["replace", "remove", "token_for"])
def test_unknown_names_list_the_known_ones(tmp_path: Path, operation: str) -> None:
    """Show that unknown names list the known ones."""
    # Arrange
    store = make_store(tmp_path)
    store.add(name="alex", token=FIRST)

    operations = {
        "replace": partial(store.replace, name="ghost", token=SECOND),
        "remove": partial(store.remove, name="ghost"),
        "token_for": partial(store.token_for, name="ghost"),
    }

    # Act / Assert
    with pytest.raises(UnknownUserError) as raised:
        operations[operation]()

    assert "ghost" in str(raised.value)
    assert "alex" in str(raised.value)


@pytest.mark.unit
def test_an_invalid_name_touches_nothing(tmp_path: Path) -> None:
    """Show that an invalid name touches nothing."""
    # Arrange
    store = make_store(tmp_path)

    # Act / Assert
    with pytest.raises(InvalidUserNameError):
        store.add(name="Alex", token=FIRST)
    with pytest.raises(InvalidUserNameError):
        store.replace(name="Alex", token=FIRST)

    assert not store.path.parent.exists()


@pytest.mark.unit
@pytest.mark.parametrize(
    "content",
    [
        {"Alex": FIRST},
        {"alex": 7},
        {"alex": None},
        {"alex": ["x"]},
        {"1alex": FIRST},
    ],
)
def test_a_file_with_invalid_keys_or_values_is_damaged(
    tmp_path: Path, content: dict[str, object]
) -> None:
    """Show that a file with invalid keys or values is damaged."""
    # Arrange
    store = make_store(tmp_path)
    store.path.parent.mkdir()
    store.path.write_text(json.dumps(content), encoding="utf-8")
    before = store.path.read_bytes()

    # Act / Assert
    with pytest.raises(DamagedTokenFileError):
        store.names()

    assert store.path.read_bytes() == before


@pytest.mark.unit
def test_tokens_are_registered_with_the_redaction_filter_when_added(
    tmp_path: Path,
) -> None:
    """Show that tokens are registered with the redaction filter when added."""
    # Arrange
    store = make_store(tmp_path)

    # Act / Assert
    store.add(name="alex", token=FIRST)
    store.replace(name="alex", token=SECOND)

    for token in (FIRST, SECOND):
        record = logging.LogRecord(
            "aocd.utils", logging.INFO, __file__, 1, token, (), None
        )
        TOKEN_FILTER.filter(record)
        assert token not in record.getMessage()


@pytest.mark.unit
def test_adding_a_user_without_a_token_registers_nothing_for_redaction(
    tmp_path: Path, mocker: MockerFixture
) -> None:
    """Show that adding a user with an empty token does not touch the filter."""
    # Arrange
    store = make_store(tmp_path)
    register = mocker.spy(TOKEN_FILTER, "register")

    # Act
    store.add(name="alex", token="")

    # Assert
    register.assert_not_called()


@pytest.mark.unit
def test_tokens_are_registered_with_the_redaction_filter_when_read(
    tmp_path: Path,
) -> None:
    """Show that tokens are registered with the redaction filter when read."""
    # Arrange
    writer = make_store(tmp_path)
    writer.add(name="alex", token=FIRST)
    TOKEN_FILTER.clear()

    make_store(tmp_path).names()

    record = logging.LogRecord("aocd.utils", logging.INFO, __file__, 1, FIRST, (), None)

    # Act
    TOKEN_FILTER.filter(record)

    # Assert
    assert FIRST not in record.getMessage()


@pytest.mark.unit
def test_repr_never_shows_a_token(tmp_path: Path) -> None:
    """Show that repr never shows a token."""
    # Arrange
    store = make_store(tmp_path)

    # Act
    store.add(name="alex", token=FIRST)

    # Assert
    assert FIRST not in repr(store)
    assert FIRST not in str(store)
