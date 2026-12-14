"""BDD: every error states its cause and its fix, and hides secrets (FR-021)."""

# Standard libraries
import datetime as dt
from pathlib import Path  # pytest-bdd reads annotations at run time
from typing import Any

# Third-party packages
import pytest
from pytest_bdd import parsers, scenarios, then, when
from time_machine import TimeMachineFixture  # pytest-bdd reads annotations at run time

# Local application
from aoc_framework import _about
from aoc_framework.site.identity import user_agent
from aoc_framework.site.settings import set_request_gap
from aoc_framework.users.models import (
    AocUser,  # pytest-bdd reads annotations at run time
)
from tests.support.fake_site import (  # pytest-bdd reads annotations at run time
    FakeAccount,
    FakeAdvent,
    ReplyBuilders,
)

pytestmark = pytest.mark.bdd

scenarios("error_messages.feature")

ANSWER = "48151623-secret"
YEAR = 2016
DAY = 6


def submit(
    users: dict[str, AocUser], value: str, *, year: int = YEAR, day: int = DAY
) -> None:
    """Submit an answer as casey (the call is expected to fail)."""
    users["casey"].puzzle(year=year, day=day).submit_answer(  # pyrefly: ignore[missing-attribute]  # puzzle() is typed as aocd's Puzzle; the object is the cached subclass
        part="a", value=value, sleep=lambda _seconds: None
    )


def unusable_version(monkeypatch: pytest.MonkeyPatch) -> None:
    """Build the identification while the package version has unsafe characters."""
    monkeypatch.setattr(_about, "VERSION", "1 (x)")
    user_agent(contact_email="me@example.org")


@when(parsers.parse('the case "{case}" happens'))
def the_case_happens(
    case: str,
    users: dict[str, AocUser],
    fake_advent: FakeAdvent,
    replies: ReplyBuilders,
    configured_data_dir: Path,
    monkeypatch: pytest.MonkeyPatch,
    time_machine: TimeMachineFixture,
    results: dict[str, Any],
) -> None:
    """When the case "<case>" happens."""

    def damaged_file() -> None:
        (configured_data_dir / "config.json").write_text("{broken", encoding="utf-8")
        set_request_gap(seconds=1)

    def locked_puzzle() -> None:
        opening = dt.datetime(2025, 12, 3, 5, 0, tzinfo=dt.UTC)
        time_machine.move_to(opening - dt.timedelta(hours=1), tick=False)
        submit(users, ANSWER, year=2025, day=3)

    def too_soon() -> None:
        fake_advent.script_answers(replies.too_soon(minutes=5))
        submit(users, ANSWER)

    def error_status() -> None:
        fake_advent.script_answers(replies.error(503))
        submit(users, ANSWER)

    cases = {
        "an invalid gap is set": lambda: set_request_gap(seconds=-1),
        "the settings file is damaged and the gap is set": damaged_file,
        "a locked puzzle is submitted to": locked_puzzle,
        "a too soon reply comes beyond the limit": too_soon,
        "an empty answer is submitted": lambda: submit(users, ""),
        "the site answers with an error status": error_status,
        "the package version is unusable": lambda: unusable_version(monkeypatch),
    }
    try:
        cases[case]()
    except Exception as error:  # noqa: BLE001  # the scenario inspects the message
        results["error"] = error
    else:
        message = f"the case {case!r} raised nothing"
        raise AssertionError(message)


@then(parsers.parse('the message states the cause "{cause}" and the fix "{fix}"'))
def states_cause_and_fix(results: dict[str, Any], cause: str, fix: str) -> None:
    """Then the message states the cause "<cause>" and the fix "<fix>"."""
    text = str(results["error"])
    assert cause in text
    assert fix in text


@then("the message shows no token and no answer")
def shows_no_secret(results: dict[str, Any], people: dict[str, FakeAccount]) -> None:
    """Then the message shows no token and no answer."""
    text = str(results["error"])
    assert ANSWER not in text
    assert all(person.token not in text for person in people.values())
