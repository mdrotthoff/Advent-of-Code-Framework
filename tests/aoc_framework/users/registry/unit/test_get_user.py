"""Unit tests for naming a user and the dead-token guard (FR-002, FR-004, FR-010)."""

from typing import TYPE_CHECKING, cast

import pytest
from aocd.exceptions import DeadTokenError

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

TOKEN = "0123456789abcdef"
OTHER_TOKEN = "fedcba9876543210"
DEAD = DeadTokenError("the auth token ...cdef is dead")


@pytest.mark.unit
@pytest.mark.usefixtures("configured_data_dir")
@pytest.mark.parametrize("missing", [None, ""])
def test_a_missing_name_lists_the_known_users_and_asks_for_one(
    missing: str | None,
) -> None:
    add_user(name="alex", token=TOKEN)
    add_user(name="sam", token=OTHER_TOKEN)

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
    monkeypatch.setenv("AOC_SESSION", "ambient-session-value")
    add_user(name="alex", token=TOKEN)

    with pytest.raises(UnknownUserError):
        get_user(name=cast("str", None))


@pytest.mark.unit
def test_an_invalid_name_is_rejected_before_any_file_is_touched(
    configured_data_dir: Path,
) -> None:
    with pytest.raises(InvalidUserNameError):
        get_user(name="Alex")

    assert list(configured_data_dir.iterdir()) == []


@pytest.mark.unit
@pytest.mark.usefixtures("configured_data_dir")
def test_an_unknown_name_lists_the_known_users() -> None:
    add_user(name="alex", token=TOKEN)

    with pytest.raises(UnknownUserError) as raised:
        get_user(name="ghost")

    assert "ghost" in str(raised.value)
    assert "alex" in str(raised.value)


@pytest.mark.unit
@pytest.mark.usefixtures("configured_data_dir")
def test_a_user_without_a_token_must_be_refreshed() -> None:
    add_user(name="alex")

    with pytest.raises(MissingTokenError) as raised:
        get_user(name="alex")

    assert "refresh_token(name='alex')" in str(raised.value)


@pytest.mark.unit
@pytest.mark.usefixtures("configured_data_dir")
def test_get_user_returns_a_user_that_hides_its_token(fake_owner_of) -> None:
    add_user(name="alex", token=TOKEN)
    fake_owner_of.owners[TOKEN] = "github.octocat.123456"

    user = get_user(name="alex", owner_of=fake_owner_of)
    puzzle = user.puzzle(year=2025, day=1)

    assert isinstance(user, AocUser)
    assert TOKEN not in repr(user)
    assert puzzle.user.token == TOKEN
    assert fake_owner_of.calls == [TOKEN]


@pytest.mark.unit
@pytest.mark.usefixtures("configured_data_dir")
def test_each_user_gets_its_own_token(fake_owner_of) -> None:
    add_user(name="alex", token=TOKEN)
    add_user(name="sam", token=OTHER_TOKEN)
    fake_owner_of.owners[TOKEN] = "github.octocat.1"
    fake_owner_of.owners[OTHER_TOKEN] = "google.sam.2"

    first = get_user(name="alex", owner_of=fake_owner_of).puzzle(year=2025, day=1)
    second = get_user(name="sam", owner_of=fake_owner_of).puzzle(year=2025, day=1)

    assert first.user.token == TOKEN
    assert second.user.token == OTHER_TOKEN
    assert first.input_data_path != second.input_data_path


@pytest.mark.unit
@pytest.mark.usefixtures("configured_data_dir")
def test_guard_dead_token_names_the_user_and_the_refresh_step() -> None:
    add_user(name="alex", token=TOKEN)
    user = get_user(name="alex")

    with pytest.raises(ExpiredTokenError) as raised, guard_dead_token(user=user):
        raise DEAD

    assert "alex" in str(raised.value)
    assert "...cdef" in str(raised.value)
    assert TOKEN not in str(raised.value)
    assert "refresh_token(name='alex')" in str(raised.value)


@pytest.mark.unit
@pytest.mark.usefixtures("configured_data_dir")
def test_guard_dead_token_leaves_other_errors_and_success_alone() -> None:
    add_user(name="alex", token=TOKEN)
    user = get_user(name="alex")

    with guard_dead_token(user=user):
        pass
    with pytest.raises(KeyError), guard_dead_token(user=user):
        raise KeyError("unrelated")  # noqa: EM101
