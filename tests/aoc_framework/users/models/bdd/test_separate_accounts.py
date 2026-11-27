"""BDD: two users keep separate data and tokens (US1-1, US1-2, FR-001, FR-003)."""

import pytest
from pytest_bdd import given, parsers, scenarios, then, when

from aoc_framework.users.registry import get_user

pytestmark = pytest.mark.bdd

scenarios("features/separate_accounts.feature")

TOKENS = {"alex": "aaaa1111aaaa1111", "sam": "bbbb2222bbbb2222"}


@given(
    parsers.parse(
        'Advent of Code knows {name} as account "{owner}" with input "{text}"'
    )
)
def advent_of_code_knows(fake_owner_of, loopback_advent, name, owner, text) -> None:
    fake_owner_of.owners[TOKENS[name]] = owner
    loopback_advent.inputs[TOKENS[name]] = f"{text}\n"


@when(
    parsers.parse("both users request the puzzle of {year:d} day {day:d}"),
    target_fixture="puzzles",
)
def both_users_request(fake_owner_of, year: int, day: int):
    puzzles = {
        name: get_user(name=name, owner_of=fake_owner_of).puzzle(year=year, day=day)
        for name in TOKENS
    }
    for puzzle in puzzles.values():
        puzzle.input_data  # noqa: B018  # fetching is the point
    return puzzles


@then(parsers.parse('{name} receives "{text}" cached in its own folder'))
def receives_and_caches(puzzles, configured_data_dir, name, text) -> None:
    puzzle = puzzles[name]
    assert puzzle.input_data == text
    # <aoc-data>/<account id>/<year>/<file>
    assert puzzle.input_data_path.parent.parent.parent == configured_data_dir
    assert puzzle.input_data_path.read_text(encoding="utf-8") == f"{text}\n"


@then("neither cached copy overwrote the other")
def neither_overwrote_the_other(puzzles) -> None:
    paths = {puzzle.input_data_path for puzzle in puzzles.values()}
    assert len(paths) == len(puzzles)
    assert puzzles["alex"].input_data != puzzles["sam"].input_data


@then(parsers.parse("the request for {name} carried only its own token"))
def the_request_carried_only_the_token(loopback_advent, name) -> None:
    assert TOKENS[name] in loopback_advent.cookies
    other = TOKENS["sam" if name == "alex" else "alex"]
    mine = [
        request
        for request in loopback_advent.requests
        if request.cookies.get("session") == TOKENS[name]
    ]
    assert len(mine) == 1
    assert other not in str(mine[0].headers)
