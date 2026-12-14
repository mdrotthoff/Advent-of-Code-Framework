"""BDD: two users keep separate data and tokens (US1-1, US1-2, FR-001, FR-003)."""

# Standard libraries
from pathlib import Path  # pytest-bdd reads annotations at run time

# Third-party packages
import pytest
from pytest_bdd import given, parsers, scenarios, then, when

# Local application
from aoc_framework.users._aocd import Puzzle  # pytest-bdd reads annotations at run time
from aoc_framework.users.registry import get_user
from tests.support.fake_owner import (  # pytest-bdd reads annotations at run time
    LoopbackAdvent,
    OwnerFake,
)

pytestmark = pytest.mark.bdd

scenarios("separate_accounts.feature")

TOKENS = {"alex": "aaaa1111aaaa1111", "sam": "bbbb2222bbbb2222"}


@given(
    parsers.parse(
        'Advent of Code knows {name} as account "{owner}" with input "{text}"'
    )
)
def advent_of_code_knows(
    fake_owner_of: OwnerFake,
    loopback_advent: LoopbackAdvent,
    name: str,
    owner: str,
    text: str,
) -> None:
    """Given Advent of Code knows <name> as account "<owner>" with input "<text>"."""
    fake_owner_of.owners[TOKENS[name]] = owner
    loopback_advent.inputs[TOKENS[name]] = f"{text}\n"


@when(
    parsers.parse("both users request the puzzle of {year:d} day {day:d}"),
    target_fixture="puzzles",
)
def both_users_request(
    fake_owner_of: OwnerFake, year: int, day: int
) -> dict[str, Puzzle]:
    """When both users request the puzzle of <year> day <day>."""
    puzzles = {
        name: get_user(name=name, owner_of=fake_owner_of).puzzle(year=year, day=day)
        for name in TOKENS
    }
    for puzzle in puzzles.values():
        puzzle.input_data  # noqa: B018  # fetching is the point
    return puzzles


@then(parsers.parse('{name} receives "{text}" cached in its own folder'))
def receives_and_caches(
    puzzles: dict[str, Puzzle], configured_data_dir: Path, name: str, text: str
) -> None:
    """Then <name> receives "<text>" cached in its own folder."""
    puzzle = puzzles[name]
    assert puzzle.input_data == text
    # <aoc-data>/<account id>/<year>/<file>
    assert puzzle.input_data_path.parent.parent.parent == configured_data_dir
    assert puzzle.input_data_path.read_text(encoding="utf-8") == f"{text}\n"


@then("neither cached copy overwrote the other")
def neither_overwrote_the_other(puzzles: dict[str, Puzzle]) -> None:
    """Then neither cached copy overwrote the other."""
    paths = {puzzle.input_data_path for puzzle in puzzles.values()}
    assert len(paths) == len(puzzles)
    assert puzzles["alex"].input_data != puzzles["sam"].input_data


@then(parsers.parse("the request for {name} carried only its own token"))
def the_request_carried_only_the_token(
    loopback_advent: LoopbackAdvent, name: str
) -> None:
    """Then the request for <name> carried only its own token."""
    assert TOKENS[name] in loopback_advent.cookies
    other = TOKENS["sam" if name == "alex" else "alex"]
    mine = [
        request
        for request in loopback_advent.requests
        if request.cookies.get("session") == TOKENS[name]
    ]
    assert len(mine) == 1
    assert other not in str(mine[0].headers)
