"""BDD: sign in with an ordinary Firefox window (US3-9..US3-11, FR-011, FR-021)."""

# Standard libraries
from collections.abc import Callable  # pytest-bdd reads annotations at run time
from pathlib import Path
from typing import Any

# Third-party packages
import pytest
from pytest_bdd import given, parsers, scenarios, then, when

# Local application
from aoc_framework.users.acquire import refresh_token
from aoc_framework.users.plain_browser import PlainFirefoxSession, plain_firefox_factory
from aoc_framework.users.store import TokenStore
from tests.support.fake_owner import (
    OwnerFake,  # pytest-bdd reads annotations at run time
)
from tests.support.plain_browser import (  # pytest-bdd reads annotations at run time
    CookieDb,
    FakeClock,
    FakePopen,
)
from tests.support.users_cli import (
    FakeSleep,  # pytest-bdd reads annotations at run time
)

pytestmark = pytest.mark.bdd

scenarios("plain_browser_login.feature")

AUTOMATION_OPTIONS = ("--marionette", "--remote-debugging-port", "--headless")


@given("an interactive terminal with a display")
def an_interactive_terminal_with_a_display(terminal: None) -> None:
    """Given an interactive terminal with a display."""
    assert terminal is None


@given(
    parsers.parse(
        'the owner signs in to the plain window with token "{token}" '
        'which belongs to "{owner}"'
    )
)
def the_owner_signs_in(
    fake_popen: FakePopen,
    fake_owner_of: OwnerFake,
    cookie_db: type[CookieDb],
    token: str,
    owner: str,
) -> None:
    """Given the owner signs in to the plain window with <token> and <owner>."""
    fake_owner_of.owners[token] = owner
    fake_popen.process.exits_on_terminate = True

    def sign_in(command: list[str]) -> None:
        profile = Path(command[command.index("--profile") + 1])
        cookie_db.write(
            profile=profile, cookies=[("session", token, ".adventofcode.com", 1)]
        )

    fake_popen.on_start = sign_in


@given("the owner closes the plain window before signing in")
def the_owner_closes_the_window(fake_popen: FakePopen) -> None:
    """Given the owner closes the plain window before signing in."""
    fake_popen.process.exits_after_polls = 0


@given(
    parsers.parse('Firefox exits as soon as it is started with the message "{message}"')
)
def firefox_exits_at_start(
    fake_popen: FakePopen, context: dict[str, Any], message: str
) -> None:
    """Given Firefox exits as soon as it is started with the message "<message>"."""
    context["clock_step"] = 0.0  # no time passes: the exit is at the start
    fake_popen.process.exit_status = 1
    fake_popen.process.exits_after_polls = 0

    def log(command: list[str]) -> None:
        profile = Path(command[command.index("--profile") + 1])
        (profile / "firefox-start.log").write_text(message + "\n")

    fake_popen.on_start = log


@given("the plain window ignores the request to close")
def the_window_ignores_the_request(fake_popen: FakePopen) -> None:
    """Given the plain window ignores the request to close."""
    fake_popen.process.exits_on_terminate = False


@when(parsers.parse('the owner refreshes the token for "{name}" with the plain window'))
def the_owner_refreshes(  # steps take many fixtures
    capture: Callable[[Callable[[], object]], None],
    context: dict[str, Any],
    fake_popen: FakePopen,
    fake_sleep: FakeSleep,
    fake_owner_of: OwnerFake,
    monotonic_clock: FakeClock,
    tmp_path: Path,
    request: pytest.FixtureRequest,
    name: str,
) -> None:
    """When the owner refreshes the token for "<name>" with the plain window."""
    capsys = request.getfixturevalue("capsys")
    context["parent"] = tmp_path / "profiles"
    # By default every clock read is 10 s later: an exit is "after a while".
    monotonic_clock.step = context.get("clock_step", 10.0)

    def factory() -> PlainFirefoxSession:  # the session type is test-internal
        return plain_firefox_factory(
            firefox=Path("firefox"),
            profile_parent=context["parent"],
            grace_seconds=3.0,
            popen=fake_popen,  # pyrefly: ignore[bad-argument-type]  # the fake process factory is called like Popen
            sleep=fake_sleep,
            monotonic=monotonic_clock,
        )

    capture(
        lambda: refresh_token(
            name=name,
            driver_factory=factory,
            sleep=fake_sleep,
            owner_of=fake_owner_of,
        )
    )
    # Read the output once here: reading empties the buffer, and several steps use it.
    context["stderr"] = capsys.readouterr().err


def stored(*, directory: Path, name: str) -> str:
    """Return the token the store holds for ``name``."""
    return TokenStore(directory=directory).token_for(name=name)


@then(parsers.parse('the token of "{name}" is now "{token}"'))
def the_token_is_now(
    context: dict[str, Any], configured_data_dir: Path, name: str, token: str
) -> None:
    """Then the token of "<name>" is now "<token>"."""
    assert "error" not in context, context.get("error")
    assert stored(directory=configured_data_dir, name=name) == token


@then(parsers.parse('the token of "{name}" is still "{token}"'))
def the_token_is_still(configured_data_dir: Path, name: str, token: str) -> None:
    """Then the token of "<name>" is still "<token>"."""
    assert stored(directory=configured_data_dir, name=name) == token


@then("the owner was told the window is not automated and any provider works")
def the_owner_was_told(context: dict[str, Any]) -> None:
    """Then the owner was told the window is not automated and any provider works."""
    assert "not automated" in context["stderr"]
    assert "any provider" in context["stderr"]
    assert "closes by itself" in context["stderr"]


@then("the owner was told the window is closing and was not asked to close it")
def the_window_closed_itself(context: dict[str, Any]) -> None:
    """Then the owner was told the window is closing and was not asked to close it."""
    assert "Signed in; closing the window." in context["stderr"]
    assert "Close the Firefox window" not in context["stderr"]


@then("Firefox was started without any automation option")
def firefox_without_automation(fake_popen: FakePopen) -> None:
    """Then Firefox was started without any automation option."""
    (command,) = fake_popen.commands
    assert not set(AUTOMATION_OPTIONS) & set(command)
    assert "--no-remote" in command


@then("the temporary profile is gone")
def the_profile_is_gone(context: dict[str, Any]) -> None:
    """Then the temporary profile is gone."""
    assert list(context["parent"].iterdir()) == []


@then("the owner was told where the kept profile is")
def the_owner_was_told_where(context: dict[str, Any]) -> None:
    """Then the owner was told where the kept profile is."""
    (kept,) = context["parent"].iterdir()
    assert str(kept) in context["stderr"]
    assert oct(kept.stat().st_mode & 0o777) == "0o700"


@then("the token was never printed")
def the_token_was_never_printed(context: dict[str, Any]) -> None:
    """Then the token was never printed."""
    assert "n3wn3wn3wn3wn3wn" not in context["stderr"]
