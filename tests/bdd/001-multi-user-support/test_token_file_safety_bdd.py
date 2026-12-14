"""BDD: the token file is private, atomic, and safe (US2-1/2/5, FR-004..006)."""

# Standard libraries
import contextlib
import os
import stat
from collections.abc import Callable  # pytest-bdd reads annotations at run time
from pathlib import Path  # pytest-bdd reads annotations at run time
from typing import Any

# Third-party packages
import pytest
from pytest_bdd import given, parsers, scenarios, then, when

# Local application
from aoc_framework.users.store import LockSettings, TokenStore, exclusive_lock

pytestmark = pytest.mark.bdd

scenarios("token_file_safety.feature")


class FakeClock:
    """A clock whose sleep advances time, so the lock wait needs no real waiting."""

    def __init__(self) -> None:
        """Start at time zero."""
        self.now = 0.0

    def __call__(self) -> float:
        """Return the current time."""
        return self.now

    def sleep(self, seconds: float) -> None:
        """Advance the clock by ``seconds`` without waiting."""
        self.now += seconds


@pytest.fixture
def snapshot(context: dict[str, Any]) -> Callable[[Path], None]:
    """Remember the token file's bytes so a scenario can prove it did not change."""

    def take(directory: Path) -> None:
        path = directory / "accounts.json"
        context["before"] = path.read_bytes() if path.exists() else None

    return take


@given(parsers.parse('a token file that holds "{content}"'))
def a_token_file_that_holds(
    configured_data_dir: Path, snapshot: Callable[[Path], None], content: str
) -> None:
    """Given a token file that holds "<content>"."""
    (configured_data_dir / "accounts.json").write_text(content, encoding="utf-8")
    snapshot(configured_data_dir)


@given("the next replacement of the token file will be interrupted")
def the_next_replacement_will_be_interrupted(
    configured_data_dir: Path,
    snapshot: Callable[[Path], None],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Given the next replacement of the token file will be interrupted."""
    snapshot(configured_data_dir)

    def interrupt(*_arguments: object) -> None:
        message = "simulated interruption"
        raise OSError(message)

    monkeypatch.setattr(os, "replace", interrupt)


@given("another process holds the token file lock", target_fixture="held_lock")
def another_process_holds_the_lock(
    configured_data_dir: Path,
    snapshot: Callable[[Path], None],
    request: pytest.FixtureRequest,
) -> contextlib.ExitStack:
    """Given another process holds the token file lock."""
    snapshot(configured_data_dir)
    stack = contextlib.ExitStack()
    request.addfinalizer(stack.close)
    stack.enter_context(
        exclusive_lock(
            path=configured_data_dir / ".tokens.lock", settings=LockSettings()
        )
    )
    return stack


@when(
    parsers.parse(
        'the owner adds the user "{name}" with token "{token}"',
    )
)
@when(
    parsers.parse(
        'the owner tries to add the user "{name}" with token "{token}"',
    )
)
def the_owner_adds_the_user(
    capture: Callable[[Callable[[], object]], None],
    configured_data_dir: Path,
    name: str,
    token: str,
) -> None:
    """When/When the owner adds the user "<name>" with token "<token>"."""
    capture(
        lambda: TokenStore(directory=configured_data_dir).add(name=name, token=token)
    )


@when(
    parsers.parse(
        'the owner tries to add the user "{name}" with token "{token}" and a short wait'
    )
)
def the_owner_adds_the_user_with_a_short_timeout(
    capture: Callable[[Callable[[], object]], None],
    configured_data_dir: Path,
    name: str,
    token: str,
) -> None:
    """When the owner adds the user <name> with <token> and a short wait."""
    clock = FakeClock()
    settings = LockSettings(
        timeout=1.0, poll_interval=0.25, clock=clock, sleep=clock.sleep
    )
    store = TokenStore(directory=configured_data_dir, lock=settings)
    capture(lambda: store.add(name=name, token=token))


@then("the token file can be read and written only by its owner")
def the_token_file_is_owner_only(configured_data_dir: Path) -> None:
    """Then the token file can be read and written only by its owner."""
    mode = stat.S_IMODE((configured_data_dir / "accounts.json").stat().st_mode)
    assert mode == 0o600


@then("the data folder can be entered only by its owner")
def the_data_folder_is_owner_only(configured_data_dir: Path) -> None:
    """Then the data folder can be entered only by its owner."""
    assert stat.S_IMODE(configured_data_dir.stat().st_mode) == 0o700


@then("the update fails")
def the_update_fails(context: dict[str, Any]) -> None:
    """Then the update fails."""
    assert isinstance(context.get("error"), OSError)


@then("the token file is exactly as it was")
def the_token_file_is_exactly_as_it_was(
    context: dict[str, Any], configured_data_dir: Path
) -> None:
    """Then the token file is exactly as it was."""
    assert (configured_data_dir / "accounts.json").read_bytes() == context["before"]


@then("no temporary file is left behind")
def no_temporary_file_is_left_behind(configured_data_dir: Path) -> None:
    """Then no temporary file is left behind."""
    names = sorted(path.name for path in configured_data_dir.iterdir())
    assert names == [".tokens.lock", "accounts.json"]


@then("no token file exists")
def no_token_file_exists(configured_data_dir: Path) -> None:
    """Then no token file exists."""
    assert not (configured_data_dir / "accounts.json").exists()
