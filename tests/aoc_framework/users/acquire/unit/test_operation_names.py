"""Unit tests: ``sign_in`` and ``refresh_token`` name themselves in their errors."""

import os
from typing import TYPE_CHECKING

import pytest

from aoc_framework.users.acquire import refresh_token
from aoc_framework.users.errors import NoDisplayError, NotInteractiveError
from aoc_framework.users.registry import add_user

if TYPE_CHECKING:
    from collections.abc import Callable

OLD_TOKEN = "0ld0ld0ld0ld0ld0"
OPERATIONS = ["sign_in", "refresh_token"]


def run(*, operation: str, kit) -> None:
    """Start the named operation with every collaborator faked."""
    if operation == "sign_in":
        kit.sign_in()
        return
    add_user(name="alex", token=OLD_TOKEN)
    refresh_token(
        name="alex",
        driver_factory=kit.factory,
        sleep=kit.sleep,
        owner_of=kit.owner_of,
    )


@pytest.mark.unit
@pytest.mark.parametrize("operation", OPERATIONS)
def test_no_terminal_names_the_operation_and_nothing_starts(
    kit, set_tty: Callable[[bool], None], operation: str
) -> None:
    set_tty(False)

    with pytest.raises(NotInteractiveError) as caught:
        run(operation=operation, kit=kit)

    assert operation in str(caught.value)
    assert caught.value.details == {"operation": operation}
    assert kit.factory.calls == 0


@pytest.mark.unit
@pytest.mark.parametrize("operation", OPERATIONS)
def test_no_display_names_the_operation_and_nothing_starts(
    kit, monkeypatch: pytest.MonkeyPatch, operation: str
) -> None:
    monkeypatch.delenv("DISPLAY", raising=False)
    monkeypatch.delenv("WAYLAND_DISPLAY", raising=False)

    with pytest.raises(NoDisplayError) as caught:
        run(operation=operation, kit=kit)

    assert operation in str(caught.value)
    assert caught.value.details == {"operation": operation}
    assert kit.factory.calls == 0


@pytest.mark.unit
@pytest.mark.parametrize("operation", OPERATIONS)
def test_the_terminal_is_checked_before_the_display(
    kit,
    set_tty: Callable[[bool], None],
    monkeypatch: pytest.MonkeyPatch,
    operation: str,
) -> None:
    set_tty(False)
    monkeypatch.delenv("DISPLAY", raising=False)
    monkeypatch.delenv("WAYLAND_DISPLAY", raising=False)
    assert "DISPLAY" not in os.environ

    with pytest.raises(NotInteractiveError):
        run(operation=operation, kit=kit)
