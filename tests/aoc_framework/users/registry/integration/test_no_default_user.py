"""Integration tests: no default or ambient user exists (FR-002, SC-003)."""

from __future__ import annotations

# Standard libraries
from typing import TYPE_CHECKING, cast

# Third-party packages
import pytest

# Local application
from aoc_framework.users.errors import InvalidUserNameError, UnknownUserError
from aoc_framework.users.registry import add_user, check_token, get_user

if TYPE_CHECKING:
    from pathlib import Path

    from tests.support.fake_owner import LoopbackAdvent, OwnerFake

AMBIENT_TOKEN = "ambient0ambient0"
USER_TOKEN = "cccc3333cccc3333"


@pytest.fixture
def ambient_session(configured_data_dir: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    """Set ``AOC_SESSION`` and leave an aocd ``token`` file, as a default user would."""
    monkeypatch.setenv("AOC_SESSION", AMBIENT_TOKEN)
    (configured_data_dir / "token").write_text(AMBIENT_TOKEN, encoding="utf-8")
    return configured_data_dir


@pytest.mark.integration
@pytest.mark.parametrize("missing", [None, ""])
@pytest.mark.usefixtures("ambient_session")
def test_omitting_the_user_is_an_error_even_with_an_ambient_session(
    loopback_advent: LoopbackAdvent,
    missing: str | None,
) -> None:
    """Show that omitting the user is an error even with an ambient session."""
    # Arrange
    add_user(name="alex", token=USER_TOKEN)

    # Act / Assert
    with pytest.raises(UnknownUserError) as raised:
        get_user(name=cast("str", missing))

    assert "alex" in str(raised.value)
    assert AMBIENT_TOKEN not in str(raised.value)
    assert loopback_advent.cookies == []


@pytest.mark.integration
@pytest.mark.usefixtures("ambient_session")
def test_misnaming_the_user_is_an_error_and_never_uses_the_ambient_session(
    loopback_advent: LoopbackAdvent,
    fake_owner_of: OwnerFake,
) -> None:
    """Show that misnaming the user is an error and never uses the ambient session."""
    # Arrange
    add_user(name="alex", token=USER_TOKEN)

    # Act / Assert
    with pytest.raises(UnknownUserError):
        get_user(name="alexx", owner_of=fake_owner_of)
    with pytest.raises(InvalidUserNameError):
        get_user(name="Alex", owner_of=fake_owner_of)
    with pytest.raises(UnknownUserError):
        check_token(name="ghost", owner_of=fake_owner_of)

    assert loopback_advent.cookies == []
    assert fake_owner_of.calls == []


@pytest.mark.integration
def test_the_default_user_function_is_never_called_and_cache_is_not_read(
    ambient_session: Path,
    loopback_advent: LoopbackAdvent,
    fake_owner_of: OwnerFake,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Show that the default user function is never called and cache is not read."""
    # Arrange
    calls: list[str] = []

    def spy() -> None:
        calls.append("default_user")

    monkeypatch.setattr("aocd.models.default_user", spy)
    monkeypatch.setattr("aocd.get_data", spy, raising=False)
    add_user(name="alex", token=USER_TOKEN)
    fake_owner_of.owners[USER_TOKEN] = "github.octocat.111"
    loopback_advent.inputs[USER_TOKEN] = "alex-input\n"
    (ambient_session / "111").mkdir()
    (ambient_session / "111" / "2025_01_input.txt").write_text(
        "stale", encoding="utf-8"
    )

    # Act / Assert
    with pytest.raises(UnknownUserError):
        get_user(name=cast("str", None), owner_of=fake_owner_of)
    data = get_user(name="alex", owner_of=fake_owner_of).puzzle(year=2025, day=1)

    assert calls == []
    assert data.user.token == USER_TOKEN
    assert AMBIENT_TOKEN not in loopback_advent.cookies
