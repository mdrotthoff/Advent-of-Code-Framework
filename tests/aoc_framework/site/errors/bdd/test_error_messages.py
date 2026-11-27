"""BDD: every error states its cause and its fix, and hides secrets (FR-021)."""

import datetime as dt

import pytest
from pytest_bdd import parsers, scenarios, then, when

from aoc_framework.site.identity import user_agent
from aoc_framework.site.settings import set_request_gap

pytestmark = pytest.mark.bdd

scenarios("features/error_messages.feature")

ANSWER = "48151623-secret"
YEAR = 2016
DAY = 6


def submit(users, value: str, *, year: int = YEAR, day: int = DAY) -> None:
    """Submit an answer as casey (the call is expected to fail)."""
    users["casey"].puzzle(year=year, day=day).submit_answer(
        part="a", value=value, sleep=lambda _seconds: None
    )


def project_without_version(folder) -> None:
    """Build the identification from a project file that has no version."""
    (folder / "pyproject.toml").write_text(
        '[project]\nname = "demo"\n', encoding="utf-8"
    )
    user_agent(contact_email="me@example.org", root=folder)


@when(parsers.parse('the case "{case}" happens'))
def the_case_happens(
    case,
    users,
    fake_advent,
    replies,
    configured_data_dir,
    tmp_path,
    time_machine,
    results,
) -> None:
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
        "the project file has no version": lambda: project_without_version(tmp_path),
    }
    try:
        cases[case]()
    except Exception as error:  # noqa: BLE001  # the scenario inspects the message
        results["error"] = error
    else:
        message = f"the case {case!r} raised nothing"
        raise AssertionError(message)


@then(parsers.parse('the message states the cause "{cause}" and the fix "{fix}"'))
def states_cause_and_fix(results, cause: str, fix: str) -> None:
    text = str(results["error"])
    assert cause in text
    assert fix in text


@then("the message shows no token and no answer")
def shows_no_secret(results, people) -> None:
    text = str(results["error"])
    assert ANSWER not in text
    assert all(person.token not in text for person in people.values())
