"""BDD: removing a user's data, explicit refresh, and no expiry (US4)."""

import json
from pathlib import Path  # noqa: TC003  # pytest-bdd reads annotations at run time

import pytest
import time_machine
from pytest_bdd import given, parsers, scenarios, then, when

from aoc_framework.users.registry import remove_user

pytestmark = pytest.mark.bdd

scenarios("features/cleanup_and_refresh.feature")

YEAR = 2016
DAY = 6

PUZZLES = ((YEAR, DAY), (2025, 1))


def snapshot(root: Path, prefix: str | None = None) -> dict[str, tuple[bytes, int]]:
    """Return files under ``root`` (optionally under a prefix) with bytes and mtime."""
    return {
        path.relative_to(root).as_posix(): (path.read_bytes(), path.stat().st_mtime_ns)
        for path in sorted(root.rglob("*"))
        if path.is_file()
        and (prefix is None or path.relative_to(root).as_posix().startswith(prefix))
    }


@pytest.fixture
def before() -> dict[str, dict[str, tuple[bytes, int]]]:
    """Hold named snapshots taken during the scenario."""
    return {}


@given("casey and robin have each cached 2016 day 6 and 2025 day 1")
def both_cached(users) -> None:
    for name in ("casey", "robin"):
        for year, day in PUZZLES:
            puzzle = users[name].puzzle(year=year, day=day)
            puzzle.input_data  # noqa: B018
            puzzle.examples  # noqa: B018


@given(
    parsers.parse('the shared initial page of {year:d} day {day:d} is marked "{mark}"')
)
def mark_shared_page(users, year: int, day: int, mark: str) -> None:
    path = users["casey"].puzzle(year=year, day=day)._paths.shared_initial_page  # noqa: SLF001
    path.write_text(mark, encoding="utf-8")


@given(
    parsers.parse(
        "the shared examples of {year:d} day {day:d} hold an out-of-date part one"
    )
)
def stale_examples(users, year: int, day: int) -> None:
    path = users["casey"].puzzle(year=year, day=day)._paths.shared_examples  # noqa: SLF001
    path.write_text(
        json.dumps(
            {"version": 1, "parts": {"a": [{"input_data": "STALE", "answer": "0"}]}}
        ),
        encoding="utf-8",
    )


@when(parsers.parse("{name} is removed together with its data"))
def remove_with_data(configured_data_dir: Path, people, before, name: str) -> None:
    root = configured_data_dir
    before["robin"] = snapshot(root, people["robin"].account_id)
    before["shared"] = snapshot(root, "prose") | snapshot(root, "examples")
    remove_user(name=name, purge_data=True)


@when(parsers.parse("{name} is removed without its data"))
def remove_without_data(configured_data_dir: Path, people, before, name: str) -> None:
    before["casey"] = snapshot(configured_data_dir, people[name].account_id)
    remove_user(name=name, purge_data=False)


@when(
    parsers.parse("the initial page of {year:d} day {day:d} is refreshed through casey")
)
def refresh_page(
    configured_data_dir: Path, users, people, before, year: int, day: int
) -> None:
    before["others"] = {
        name: value
        for name, value in snapshot(configured_data_dir).items()
        if "_prose.0.html" not in name
        and name.endswith(("_examples.json", "_input.txt"))
    }
    users["casey"].puzzle(year=year, day=day).refresh_initial_page()


@when(parsers.parse("the examples of {year:d} day {day:d} are refreshed through casey"))
def refresh_examples(
    configured_data_dir: Path, users, before, year: int, day: int
) -> None:
    before["pages"] = snapshot(configured_data_dir, "prose")
    users["casey"].puzzle(year=year, day=day).refresh_examples()


@when(
    "ten years pass and both users use their cached puzzles",
    target_fixture="requests_before",
)
def years_pass(configured_data_dir: Path, users, fake_advent, before) -> int:
    before["all"] = snapshot(configured_data_dir)
    requests = len(fake_advent.requests)
    with time_machine.travel("2036-12-25", tick=False):
        for name in ("casey", "robin"):
            for year, day in PUZZLES:
                puzzle = users[name].puzzle(year=year, day=day)
                puzzle.input_data  # noqa: B018
                puzzle.examples  # noqa: B018
                puzzle.title  # noqa: B018
    return requests


@then("casey's folder is gone")
def casey_gone(configured_data_dir: Path, people) -> None:
    assert not (configured_data_dir / people["casey"].account_id).exists()


@then("robin's files and the shared items are unchanged")
def others_unchanged(configured_data_dir: Path, people, before) -> None:
    root = configured_data_dir
    assert snapshot(root, people["robin"].account_id) == before["robin"]
    assert snapshot(root, "prose") | snapshot(root, "examples") == before["shared"]


@then("casey's files are unchanged")
def casey_unchanged(configured_data_dir: Path, people, before) -> None:
    assert snapshot(configured_data_dir, people["casey"].account_id) == before["casey"]
    assert before["casey"]


@then(
    parsers.parse(
        'the shared initial page of {year:d} day {day:d} is valid without "{mark}"'
    )
)
def page_replaced(
    configured_data_dir: Path, users, assert_valid_html, year: int, day: int, mark: str
) -> None:
    path = users["casey"].puzzle(year=year, day=day)._paths.shared_initial_page  # noqa: SLF001
    text = path.read_text(encoding="utf-8")
    assert mark not in text
    assert_valid_html(text)


@then("the shared examples and the other pages are unchanged")
def only_page_changed(configured_data_dir: Path, before) -> None:
    now = {
        name: value
        for name, value in snapshot(configured_data_dir).items()
        if name.endswith(("_examples.json", "_input.txt"))
    }
    assert {n: v for n, v in now.items() if n in before["others"]} == before["others"]


@then(
    parsers.parse(
        "the shared examples of {year:d} day {day:d} are rebuilt from the page"
    )
)
def examples_rebuilt(users, year: int, day: int) -> None:
    path = users["casey"].puzzle(year=year, day=day)._paths.shared_examples  # noqa: SLF001
    stored = json.loads(path.read_text(encoding="utf-8"))["parts"]["a"]
    assert all(entry["input_data"] != "STALE" for entry in stored)
    assert stored


@then("the shared initial pages are unchanged")
def pages_unchanged(configured_data_dir: Path, before) -> None:
    assert snapshot(configured_data_dir, "prose") == before["pages"]


@then("no request reached the site")
def no_request(fake_advent, requests_before: int) -> None:
    assert len(fake_advent.requests) == requests_before


@then("no cached file changed")
def nothing_changed(configured_data_dir: Path, before, listing) -> None:
    assert snapshot(configured_data_dir) == before["all"]
    assert listing(configured_data_dir)
