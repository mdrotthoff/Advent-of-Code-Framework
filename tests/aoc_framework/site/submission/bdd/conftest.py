"""Shared steps for the submission scenarios (answers and too-soon waits)."""

import json
import logging
import re
import time
import webbrowser

import pytest
from pytest_bdd import given, parsers, then, when

from aoc_framework.site.settings import clear_wait_limit, set_wait_limit

TOO_SOON = re.compile(r"too soon (\d+)s")
ERROR = re.compile(r"error (\d+)")


@pytest.fixture
def sleeps() -> list[float]:
    """Record every wait the submission asks for (nothing really sleeps)."""
    return []


@pytest.fixture
def browser(monkeypatch: pytest.MonkeyPatch) -> list[str]:
    """Replace the web browser by a recorder, so none can really open."""
    opened: list[str] = []
    monkeypatch.setattr(webbrowser, "open", lambda url, *_a, **_k: opened.append(url))
    return opened


def canned(*, replies, name: str):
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
def the_site_replies(fake_advent, replies, names: str) -> None:
    fake_advent.script_answers(
        *(canned(replies=replies, name=n.strip()) for n in names.split(","))
    )


@given("the web browser and the printed output are watched")
def watch_browser_and_output(browser, capsys) -> None:
    """Start recording before anything happens, so an early call cannot be missed."""


@given(parsers.parse("log records are kept at debug level"))
def keep_debug_logs(caplog: pytest.LogCaptureFixture) -> None:
    caplog.set_level(logging.DEBUG)


@given(
    parsers.parse("casey already solved part a of {year:d} day {day:d} with {value}")
)
def casey_solved_part_a(users, year: int, day: int, value: str) -> None:
    users["casey"].puzzle(year=year, day=day).answer_a_path.write_text(value)


@given(parsers.parse("casey holds {stars:d} stars in {year:d}"))
def casey_holds_stars(fake_advent, people, stars: int, year: int) -> None:
    fake_advent.set_stars(people["casey"], year=year, stars=stars)


@given(parsers.parse("the default wait limit is {seconds:d} seconds"))
def default_wait_limit(configured_data_dir, write_config, seconds: int) -> None:
    write_config(configured_data_dir, default_wait_limit=seconds)


@given(parsers.parse("{name}'s wait limit is set to {seconds:d} seconds"))
@when(parsers.parse("{name}'s wait limit is set to {seconds:d} seconds"))
def set_the_wait_limit(users, name: str, seconds: int) -> None:
    users[name].puzzle(year=2016, day=6)  # records the account first
    set_wait_limit(name=name, seconds=seconds)


@when(parsers.parse("{name}'s wait limit is cleared"))
def clear_the_wait_limit(users, name: str) -> None:
    users[name].puzzle(year=2016, day=6)
    clear_wait_limit(name=name)


@when(parsers.parse("{name} submits {value} for part {part} of {year:d} day {day:d}"))
@given(
    parsers.parse("{name} submitted {value} for part {part} of {year:d} day {day:d}")
)
def submit(
    users,
    fake_advent,
    results,
    sleeps,
    name: str,
    value: str,
    part: str,
    year: int,
    day: int,
) -> None:
    puzzle = users[name].puzzle(year=year, day=day)
    results["before"] = len(fake_advent.requests)
    results["posts_before"] = len(fake_advent.posted)
    answer = "" if value == "nothing" else value
    started = time.monotonic()
    try:
        results["result"] = puzzle.submit_answer(
            part=part, value=answer, sleep=sleeps.append
        )
        results["error"] = None
    except Exception as error:  # noqa: BLE001  # the scenario inspects the error
        results["error"] = error
        results["result"] = None
    results["real_seconds"] = time.monotonic() - started
    results["puzzle"] = puzzle


@then(parsers.parse("the result is {kind}"))
def the_result_is(results, kind: str) -> None:
    assert results["error"] is None, results["error"]
    assert results["result"].kind.value.replace("_", " ") == kind


@then(parsers.parse("the error is {name}"))
def the_error_is(results, name: str) -> None:
    assert type(results["error"]).__name__ == name


@then(parsers.parse("the memory of {year:d} day {day:d} holds {count:d} record"))
@then(parsers.parse("the memory of {year:d} day {day:d} holds {count:d} records"))
def memory_holds(users, year: int, day: int, count: int) -> None:
    path = users["casey"].puzzle(year=year, day=day).submit_results_path
    records = json.loads(path.read_text(encoding="utf-8")) if path.exists() else []
    assert len(records) == count
