"""Shared steps of the submission scenarios (answers and too-soon waits)."""

# Standard libraries
import json
import logging
import re
import time
from collections.abc import Callable
from pathlib import Path
from typing import Any

# Third-party packages
import pytest
from pytest_bdd import given, parsers, then, when

# Local application
from aoc_framework.site.settings import clear_wait_limit, set_wait_limit
from aoc_framework.users.models import AocUser
from tests.support.fake_site import (
    FakeAccount,
    FakeAdvent,
    ReplyBuilders,
    SiteReply,
)

TOO_SOON = re.compile(r"too soon (\d+)s")


ERROR = re.compile(r"error (\d+)")


def canned(*, replies: ReplyBuilders, name: str) -> SiteReply:
    """Turn a reply name of the scenarios into the fake site's canned reply."""
    simple = {
        "right": replies.right,
        "too high": lambda: replies.wrong(hint="high"),
        "too low": lambda: replies.wrong(hint="low"),
        "wrong": replies.wrong,
        "already complete": replies.level,
        "unrecognised": replies.unrecognised,
    }
    if name in simple:
        return simple[name]()
    if match := TOO_SOON.fullmatch(name):
        seconds = int(match[1])
        return replies.too_soon(minutes=seconds // 60, seconds=seconds % 60)
    if match := ERROR.fullmatch(name):
        return replies.error(int(match[1]))
    if name == "log-in page":
        return type(replies.right())(200, "[Log In]")
    message = f"unknown canned reply {name!r}"
    raise AssertionError(message)


@given(parsers.parse("the site replies {names}"))
def the_site_replies(
    fake_advent: FakeAdvent, replies: ReplyBuilders, names: str
) -> None:
    """Script the replies of the answer page, in order."""
    fake_advent.script_answers(
        *(canned(replies=replies, name=n.strip()) for n in names.split(","))
    )


@given("the web browser and the printed output are watched")
def watch_browser_and_output(
    browser: list[str], capsys: pytest.CaptureFixture[str]
) -> None:
    """Start recording before anything happens, so an early call cannot be missed."""


@given(parsers.parse("log records are kept at debug level"))
def keep_debug_logs(caplog: pytest.LogCaptureFixture) -> None:
    """Capture log records from debug level up."""
    caplog.set_level(logging.DEBUG)


@given(
    parsers.parse("casey already solved part a of {year:d} day {day:d} with {value}")
)
def casey_solved_part_a(
    users: dict[str, AocUser], year: int, day: int, value: str
) -> None:
    """Write casey's cached answer of part a."""
    users["casey"].puzzle(year=year, day=day).answer_a_path.write_text(value)


@given(parsers.parse("casey holds {stars:d} stars in {year:d}"))
def casey_holds_stars(
    fake_advent: FakeAdvent, people: dict[str, FakeAccount], stars: int, year: int
) -> None:
    """Give casey the stars of a year on the fake site."""
    fake_advent.set_stars(people["casey"], year=year, stars=stars)


@given(parsers.parse("the default wait limit is {seconds:d} seconds"))
def default_wait_limit(
    configured_data_dir: Path, write_config: Callable[..., Path], seconds: int
) -> None:
    """Write the default wait limit into the settings file."""
    write_config(configured_data_dir, default_wait_limit=seconds)


@given(parsers.parse("{name}'s wait limit is set to {seconds:d} seconds"))
@when(parsers.parse("{name}'s wait limit is set to {seconds:d} seconds"))
def set_the_wait_limit(users: dict[str, AocUser], name: str, seconds: int) -> None:
    """Store a per-account wait limit."""
    users[name].puzzle(year=2016, day=6)  # records the account first
    set_wait_limit(name=name, seconds=seconds)


@when(parsers.parse("{name}'s wait limit is cleared"))
def clear_the_wait_limit(users: dict[str, AocUser], name: str) -> None:
    """Remove a per-account wait limit."""
    users[name].puzzle(year=2016, day=6)
    clear_wait_limit(name=name)


@when(parsers.parse("{name} submits {value} for part {part} of {year:d} day {day:d}"))
@given(
    parsers.parse("{name} submitted {value} for part {part} of {year:d} day {day:d}")
)
def submit(
    users: dict[str, AocUser],
    fake_advent: FakeAdvent,
    results: dict[str, Any],
    sleeps: list[float],
    name: str,
    value: str,
    part: str,
    year: int,
    day: int,
) -> None:
    """Submit an answer and record what happened for the Then steps."""
    puzzle = users[name].puzzle(year=year, day=day)
    results["before"] = len(fake_advent.requests)
    results["posts_before"] = len(fake_advent.posted)
    answer = "" if value == "nothing" else value
    started = time.monotonic()
    try:
        results["result"] = puzzle.submit_answer(  # pyrefly: ignore[missing-attribute]  # puzzle() is typed as aocd's Puzzle; the object is the cached subclass
            part=part, value=answer, sleep=sleeps.append
        )
        results["error"] = None
    except Exception as error:  # noqa: BLE001  # the scenario inspects the error
        results["error"] = error
        results["result"] = None
    results["real_seconds"] = time.monotonic() - started
    results["puzzle"] = puzzle


@then(parsers.parse("the result is {kind}"))
def the_result_is(results: dict[str, Any], kind: str) -> None:
    """Check the kind of the submission result."""
    assert results["error"] is None, results["error"]
    assert results["result"].kind.value.replace("_", " ") == kind


@then(parsers.parse("the error is {name}"))
def the_error_is(results: dict[str, Any], name: str) -> None:
    """Check the class name of the recorded error."""
    assert type(results["error"]).__name__ == name


@then(parsers.parse("the memory of {year:d} day {day:d} holds {count:d} record"))
@then(parsers.parse("the memory of {year:d} day {day:d} holds {count:d} records"))
def memory_holds(users: dict[str, AocUser], year: int, day: int, count: int) -> None:
    """Check how many submission records the cache holds for a day."""
    path = users["casey"].puzzle(year=year, day=day).submit_results_path
    records = json.loads(path.read_text(encoding="utf-8")) if path.exists() else []
    assert len(records) == count
