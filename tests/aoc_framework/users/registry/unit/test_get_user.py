"""Unit tests for naming a user and the dead-token guard (FR-002, FR-004, FR-010)."""

from __future__ import annotations

# Standard libraries
from typing import TYPE_CHECKING, cast

# Third-party packages
import pytest
from aocd.exceptions import DeadTokenError

# Local application
from aoc_framework.users.errors import (
    ExpiredTokenError,
    InvalidUserNameError,
    MissingTokenError,
    UnknownUserError,
)
from aoc_framework.users.models import AocUser
from aoc_framework.users.registry import add_user, get_user, guard_dead_token

if TYPE_CHECKING:
    from pathlib import Path

    from tests.support.fake_owner import OwnerFake

TOKEN = "0123456789abcdef"
OTHER_TOKEN = "fedcba9876543210"
DEAD = DeadTokenError("the auth token ...cdef is dead")


@pytest.mark.unit
@pytest.mark.usefixtures("configured_data_dir")
@pytest.mark.parametrize("missing", [None, ""])
def test_a_missing_name_lists_the_known_users_and_asks_for_one(
    missing: str | None,
) -> None:
    """Show that a missing name lists the known users and asks for one."""
    # Arrange
    add_user(name="alex", token=TOKEN)
    add_user(name="sam", token=OTHER_TOKEN)

    # Act / Assert
    with pytest.raises(UnknownUserError) as raised:
        get_user(name=cast("str", missing))

    message = str(raised.value)
    assert "name is required" in message
    assert "alex" in message
    assert "sam" in message


@pytest.mark.unit
@pytest.mark.usefixtures("configured_data_dir")
def test_the_ambient_session_variable_never_stands_in_for_a_name(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Show that the ambient session variable never stands in for a name."""
    # Arrange
    monkeypatch.setenv("AOC_SESSION", "ambient-session-value")
    add_user(name="alex", token=TOKEN)

    # Act / Assert
    with pytest.raises(UnknownUserError):
        get_user(name=cast("str", None))


@pytest.mark.unit
def test_an_invalid_name_is_rejected_before_any_file_is_touched(
    configured_data_dir: Path,
) -> None:
    """Show that an invalid name is rejected before any file is touched."""
    # Act / Assert
    with pytest.raises(InvalidUserNameError):
        get_user(name="Alex")

    assert list(configured_data_dir.iterdir()) == []


@pytest.mark.unit
@pytest.mark.usefixtures("configured_data_dir")
def test_an_unknown_name_lists_the_known_users() -> None:
    """Show that an unknown name lists the known users."""
    # Arrange
    add_user(name="alex", token=TOKEN)

    # Act / Assert
    with pytest.raises(UnknownUserError) as raised:
        get_user(name="ghost")

    assert "ghost" in str(raised.value)
    assert "alex" in str(raised.value)


@pytest.mark.unit
@pytest.mark.usefixtures("configured_data_dir")
def test_a_user_without_a_token_must_be_refreshed() -> None:
    """Show that a user without a token must be refreshed."""
    # Arrange
    add_user(name="alex")

    # Act / Assert
    with pytest.raises(MissingTokenError) as raised:
        get_user(name="alex")

    assert "refresh_token(name='alex')" in str(raised.value)


@pytest.mark.unit
@pytest.mark.usefixtures("configured_data_dir")
def test_get_user_returns_a_user_that_hides_its_token(fake_owner_of: OwnerFake) -> None:
    """Show that get user returns a user that hides its token."""
    # Arrange
    add_user(name="alex", token=TOKEN)
    fake_owner_of.owners[TOKEN] = "github.octocat.123456"

    # Act
    user = get_user(name="alex", owner_of=fake_owner_of)
    puzzle = user.puzzle(year=2025, day=1)

    # Assert
    assert isinstance(user, AocUser)
    assert TOKEN not in repr(user)
    assert puzzle.user.token == TOKEN
    assert fake_owner_of.calls == [TOKEN]


@pytest.mark.unit
@pytest.mark.usefixtures("configured_data_dir")
def test_each_user_gets_its_own_token(fake_owner_of: OwnerFake) -> None:
    """Show that each user gets its own token."""
    # Arrange
    add_user(name="alex", token=TOKEN)
    add_user(name="sam", token=OTHER_TOKEN)
    fake_owner_of.owners[TOKEN] = "github.octocat.1"
    fake_owner_of.owners[OTHER_TOKEN] = "google.sam.2"

    first = get_user(name="alex", owner_of=fake_owner_of).puzzle(year=2025, day=1)

    # Act
    second = get_user(name="sam", owner_of=fake_owner_of).puzzle(year=2025, day=1)

    # Assert
    assert first.user.token == TOKEN
    assert second.user.token == OTHER_TOKEN
    assert first.input_data_path != second.input_data_path


@pytest.mark.unit
@pytest.mark.usefixtures("configured_data_dir")
def test_guard_dead_token_names_the_user_and_the_refresh_step() -> None:
    """Show that guard dead token names the user and the refresh step."""
    # Arrange
    add_user(name="alex", token=TOKEN)
    user = get_user(name="alex")

    # Act / Assert
    with pytest.raises(ExpiredTokenError) as raised, guard_dead_token(user=user):
        raise DEAD

    assert "alex" in str(raised.value)
    assert "...cdef" in str(raised.value)
    assert TOKEN not in str(raised.value)
    assert "refresh_token(name='alex')" in str(raised.value)


@pytest.mark.unit
@pytest.mark.usefixtures("configured_data_dir")
def test_guard_dead_token_leaves_other_errors_and_success_alone() -> None:
    """Show that guard dead token leaves other errors and success alone."""
    # Arrange
    add_user(name="alex", token=TOKEN)
    user = get_user(name="alex")

    with guard_dead_token(user=user):
        pass

    # Act / Assert
    with pytest.raises(KeyError), guard_dead_token(user=user):
        raise KeyError("unrelated")  # noqa: EM101  # a literal message is fine here
