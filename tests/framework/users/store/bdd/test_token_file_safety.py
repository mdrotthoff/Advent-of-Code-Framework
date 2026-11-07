"""BDD: the token file is private, atomic, and safe (US2-1/2/5, FR-004..006)."""

import contextlib
import stat

import pytest
from pytest_bdd import given, parsers, scenarios, then, when

from framework.users import store as store_module
from framework.users.store import LockSettings, TokenStore, exclusive_lock

pytestmark = pytest.mark.bdd

scenarios("features/token_file_safety.feature")


class FakeClock:
    """A clock whose sleep advances time, so the lock wait needs no real waiting."""

    def __init__(self) -> None:
        """Start at time zero."""
        self.now = 0.0

    def __call__(self) -> float:
        return self.now

    def sleep(self, seconds: float) -> None:
        self.now += seconds


@pytest.fixture
def snapshot(context):
    """Remember the token file's bytes so a scenario can prove it did not change."""

    def take(directory) -> None:
        path = directory / "tokens.json"
        context["before"] = path.read_bytes() if path.exists() else None

    return take


@given(parsers.parse('a token file that holds "{content}"'))
def a_token_file_that_holds(configured_data_dir, snapshot, content: str) -> None:
    (configured_data_dir / "tokens.json").write_text(content, encoding="utf-8")
    snapshot(configured_data_dir)


@given("the next replacement of the token file will be interrupted")
def the_next_replacement_will_be_interrupted(
    configured_data_dir, snapshot, monkeypatch
) -> None:
    snapshot(configured_data_dir)

    def interrupt(*_arguments: object) -> None:
        message = "simulated interruption"
        raise OSError(message)

    monkeypatch.setattr(store_module.os, "replace", interrupt)


@given("another process holds the token file lock", target_fixture="held_lock")
def another_process_holds_the_lock(configured_data_dir, snapshot, request):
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
    capture, configured_data_dir, name: str, token: str
) -> None:
    capture(
        lambda: TokenStore(directory=configured_data_dir).add(name=name, token=token)
    )


@when(
    parsers.parse(
        'the owner tries to add the user "{name}" with token "{token}" and a short wait'
    )
)
def the_owner_adds_the_user_with_a_short_timeout(
    capture, configured_data_dir, name: str, token: str
) -> None:
    clock = FakeClock()
    settings = LockSettings(
        timeout=1.0, poll_interval=0.25, clock=clock, sleep=clock.sleep
    )
    store = TokenStore(directory=configured_data_dir, lock=settings)
    capture(lambda: store.add(name=name, token=token))


@then("the token file can be read and written only by its owner")
def the_token_file_is_owner_only(configured_data_dir) -> None:
    mode = stat.S_IMODE((configured_data_dir / "tokens.json").stat().st_mode)
    assert mode == 0o600


@then("the data folder can be entered only by its owner")
def the_data_folder_is_owner_only(configured_data_dir) -> None:
    assert stat.S_IMODE(configured_data_dir.stat().st_mode) == 0o700


@then("the update fails")
def the_update_fails(context) -> None:
    assert isinstance(context.get("error"), OSError)


@then("the token file is exactly as it was")
def the_token_file_is_exactly_as_it_was(context, configured_data_dir) -> None:
    assert (configured_data_dir / "tokens.json").read_bytes() == context["before"]


@then("no temporary file is left behind")
def no_temporary_file_is_left_behind(configured_data_dir) -> None:
    names = sorted(path.name for path in configured_data_dir.iterdir())
    assert names == [".tokens.lock", "tokens.json"]


@then("no token file exists")
def no_token_file_exists(configured_data_dir) -> None:
    assert not (configured_data_dir / "tokens.json").exists()
