"""Unit tests for the refresh preconditions: terminal, display, known user (FR-012)."""

from typing import TYPE_CHECKING

import pytest

from aoc_framework.users.acquire import refresh_token
from aoc_framework.users.errors import (
    InvalidUserNameError,
    NoDisplayError,
    NotInteractiveError,
    UnknownUserError,
)
from aoc_framework.users.registry import add_user
from aoc_framework.users.store import TokenStore

if TYPE_CHECKING:
    from pathlib import Path

OLD_TOKEN = "0ld0ld0ld0ld0ld0"
NEW_TOKEN = "n3wn3wn3wn3wn3wn"


def attempt(*, name: str, factory, sleep, owner_of) -> None:
    """Call ``refresh_token`` with every collaborator faked."""
    refresh_token(name=name, driver_factory=factory, sleep=sleep, owner_of=owner_of)


@pytest.fixture
def alex(configured_data_dir: Path) -> Path:
    """Register alex with an old token and return the data folder."""
    add_user(name="alex", token=OLD_TOKEN)
    return configured_data_dir


@pytest.mark.unit
@pytest.mark.usefixtures("terminal")
def test_without_an_interactive_terminal_nothing_starts(
    alex: Path,
    set_tty,
    fake_driver_factory,
    fake_sleep,
    fake_owner_of,
) -> None:
    set_tty(False)
    before = TokenStore(directory=alex).path.read_bytes()

    with pytest.raises(NotInteractiveError):
        attempt(
            name="alex",
            factory=fake_driver_factory,
            sleep=fake_sleep,
            owner_of=fake_owner_of,
        )

    assert fake_driver_factory.calls == 0
    assert fake_owner_of.calls == []
    assert TokenStore(directory=alex).path.read_bytes() == before


@pytest.mark.unit
@pytest.mark.usefixtures("terminal", "alex")
def test_without_a_display_nothing_starts(
    monkeypatch: pytest.MonkeyPatch,
    fake_driver_factory,
    fake_sleep,
    fake_owner_of,
) -> None:
    monkeypatch.delenv("DISPLAY", raising=False)
    monkeypatch.delenv("WAYLAND_DISPLAY", raising=False)

    with pytest.raises(NoDisplayError):
        attempt(
            name="alex",
            factory=fake_driver_factory,
            sleep=fake_sleep,
            owner_of=fake_owner_of,
        )

    assert fake_driver_factory.calls == 0


@pytest.mark.unit
@pytest.mark.usefixtures("terminal", "alex")
def test_a_wayland_display_is_enough(
    monkeypatch: pytest.MonkeyPatch,
    fake_driver_factory,
    fake_sleep,
    fake_owner_of,
) -> None:
    monkeypatch.delenv("DISPLAY", raising=False)
    monkeypatch.setenv("WAYLAND_DISPLAY", "wayland-0")
    fake_driver_factory.sign_in(token=NEW_TOKEN)
    fake_owner_of.owners[NEW_TOKEN] = "github.octocat.111"

    attempt(
        name="alex",
        factory=fake_driver_factory,
        sleep=fake_sleep,
        owner_of=fake_owner_of,
    )

    assert fake_driver_factory.calls == 1


@pytest.mark.unit
@pytest.mark.usefixtures("terminal", "alex")
@pytest.mark.parametrize(
    ("name", "expected"),
    [("ghost", UnknownUserError), ("Alex", InvalidUserNameError)],
)
def test_an_unknown_or_invalid_user_never_starts_a_browser(
    name: str,
    expected: type[Exception],
    fake_driver_factory,
    fake_sleep,
    fake_owner_of,
) -> None:
    with pytest.raises(expected):
        attempt(
            name=name,
            factory=fake_driver_factory,
            sleep=fake_sleep,
            owner_of=fake_owner_of,
        )

    assert fake_driver_factory.calls == 0
    assert fake_owner_of.calls == []
