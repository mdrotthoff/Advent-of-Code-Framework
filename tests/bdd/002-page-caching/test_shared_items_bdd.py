"""BDD: example data is shared and holds data only (US3, FR-004..FR-007)."""

# Standard libraries
import json
from pathlib import Path  # pytest-bdd reads annotations at run time
from typing import Any
from unittest.mock import Mock  # pytest-bdd reads annotations at run time

# Third-party packages
import pytest
from pytest_bdd import given, parsers, scenarios, then, when
from pytest_mock import MockerFixture  # pytest-bdd reads annotations at run time

# Local application
from aoc_framework.users._aocd import Example
from aoc_framework.users.registry import add_user, get_user
from tests.support.fake_site import (  # pytest-bdd reads annotations at run time
    FakeAccount,
    FakeAdvent,
    PageBuilders,
)

pytestmark = pytest.mark.bdd

scenarios("shared_items.feature")

YEAR = 2016
DAY = 6
PAGE_PATH = f"/{YEAR}/day/{DAY}"


@pytest.fixture
def people(account_a: FakeAccount, account_b: FakeAccount) -> dict[str, object]:
    """Map the scenario names to the made-up accounts."""
    return {account_a.name: account_a, account_b.name: account_b}


@pytest.fixture
def users() -> dict[str, Any]:
    """Hold the registered users by name."""
    return {}


@pytest.fixture
def got() -> dict[str, list[Example]]:
    """Hold the examples each person received."""
    return {}


@pytest.fixture
def parser(mocker: MockerFixture) -> Mock:
    """Wrap the real reference parser and record its calls."""
    from aocd_example_parser import reference  # noqa: PLC0415

    spy = mocker.Mock(side_effect=reference)
    mocker.patch("aoc_framework.cache.puzzle.load_example_parser", return_value=spy)
    return spy


def shared_file(users: dict[str, Any]) -> Path:
    """Return the shared example file path of the test puzzle."""
    return users["casey"].puzzle(year=YEAR, day=DAY)._paths.shared_examples  # noqa: SLF001


@given(parsers.parse("the fake site knows {first} and {second}"))
def the_site_knows(
    fake_advent: FakeAdvent, people: dict[str, Any], first: str, second: str
) -> None:
    """Given the fake site knows <first> and <second>."""
    fake_advent.register(people[first], people[second])


@given(parsers.parse("{name} is a registered user"))
def registered(
    configured_data_dir: Path,
    fake_advent: FakeAdvent,
    people: dict[str, Any],
    users: dict[str, Any],
    name: str,
) -> None:
    """Given <name> is a registered user."""
    add_user(name=name, token=people[name].token)
    users[name] = get_user(name=name, owner_of=fake_advent.owner_of)


@given(parsers.parse("{name} has asked for the examples of {year:d} day {day:d}"))
@when(parsers.parse("{name} asks for the examples of {year:d} day {day:d}"))
def ask(
    users: dict[str, Any],
    parser: Mock,
    got: dict[str, list[Example]],
    name: str,
    year: int,
    day: int,
) -> None:
    """Given/When <name> has asked for the examples of <year> day <day>."""
    got[name] = users[name].puzzle(year=year, day=day).examples


@given(parsers.parse("{name} solved both parts of {year:d} day {day:d}"))
def solved_both(
    fake_advent: FakeAdvent,
    people: dict[str, Any],
    users: dict[str, Any],
    name: str,
    year: int,
    day: int,
) -> None:
    """Given <name> solved both parts of <year> day <day>."""
    fake_advent.set_state(people[name], year=year, day=day, state="solved")
    users[name].puzzle(year=year, day=day).answer_a  # noqa: B018  # saves the solved page


@given(
    parsers.parse(
        "{name} solved part one of {year:d} day {day:d} and its solved page is saved"
    )
)
def solved_one(
    fake_advent: FakeAdvent,
    people: dict[str, Any],
    users: dict[str, Any],
    name: str,
    year: int,
    day: int,
) -> None:
    """Given <name> solved part one of <year> day <day> and saved its page."""
    fake_advent.set_state(people[name], year=year, day=day, state="part_one_solved")
    users[name].puzzle(year=year, day=day).answer_a  # noqa: B018


@given(parsers.parse("the shared examples file of {year:d} day {day:d} is damaged"))
def damage(users: dict[str, Any], year: int, day: int) -> None:
    """Given the shared examples file of <year> day <day> is damaged."""
    path = shared_file(users)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("{ damaged", encoding="utf-8")


@given("a parser that finds different examples is in use")
def different_parser(mocker: MockerFixture) -> None:
    """Given a parser that finds different examples is in use."""
    different = mocker.Mock(return_value=[Example("DIFFERENT", "9", None)])
    mocker.patch(
        "aoc_framework.cache.puzzle.load_example_parser", return_value=different
    )


@then(parsers.parse("the site saw one request for the page of {year:d} day {day:d}"))
def one_request(fake_advent: FakeAdvent, year: int, day: int) -> None:
    """Then the site saw one request for the page of <year> day <day>."""
    assert fake_advent.count("GET", f"/{year}/day/{day}") == 1


@then("robin and casey received the same examples")
def same_examples(got: dict[str, list[Example]]) -> None:
    """Then robin and casey received the same examples."""
    assert got["robin"] == got["casey"]
    assert got["robin"]


@then("the example parser was not run for robin")
def parser_idle(parser: Mock, got: dict[str, list[Example]]) -> None:
    """Then the example parser was not run for robin."""
    runs_for_casey = 1
    assert parser.call_count == runs_for_casey
    assert got["robin"] == got["casey"]


@then(parsers.parse("the shared examples file of {year:d} day {day:d} exists"))
def file_exists(users: dict[str, Any], year: int, day: int) -> None:
    """Then the shared examples file of <year> day <day> exists."""
    assert shared_file(users).is_file()


@then("the shared examples file holds only inputs and expected answers")
def data_only(users: dict[str, Any], pages: PageBuilders) -> None:
    """Then the shared examples file holds only inputs and expected answers."""
    data = json.loads(shared_file(users).read_text(encoding="utf-8"))
    assert set(data) == {"version", "parts"}
    for entries in data["parts"].values():
        for entry in entries:
            assert set(entry) == {"input_data", "answer"}


@then("nothing of casey's or robin's is in any shared file")
def nothing_account_specific(configured_data_dir: Path, people: dict[str, Any]) -> None:
    """Then nothing of casey's or robin's is in any shared file."""
    forbidden = []
    for account in people.values():
        forbidden += [
            account.display_name,
            account.account_id,
            account.token,
            account.input_for(year=YEAR, day=DAY),
            account.answer_for(year=YEAR, day=DAY, part="a"),
            account.answer_for(year=YEAR, day=DAY, part="b"),
        ]
    shared = [
        p
        for folder in ("prose", "examples")
        for p in (configured_data_dir / folder).rglob("*")
        if p.is_file()
    ]
    assert shared
    for path in shared:
        content = path.read_text(encoding="utf-8")
        assert [text for text in forbidden if text in content] == [], path.name


@then("the shared examples file has part one unchanged and part two added")
def part_two_added(users: dict[str, Any], pages: PageBuilders) -> None:
    """Then the shared examples file has part one unchanged and part two added."""
    example = pages.example(year=YEAR, day=DAY)
    parts = json.loads(shared_file(users).read_text(encoding="utf-8"))["parts"]
    assert parts["a"] == [
        {"input_data": example.input_data, "answer": example.answer_a}
    ]
    assert parts["b"] == [
        {"input_data": example.input_data, "answer": example.answer_b}
    ]


@then(parsers.parse("the shared examples file of {year:d} day {day:d} is valid again"))
def valid_again(users: dict[str, Any], year: int, day: int) -> None:
    """Then the shared examples file of <year> day <day> is valid again."""
    assert json.loads(shared_file(users).read_text(encoding="utf-8"))["version"] == 1


@then("casey received the made-up example")
def made_up_example(got: dict[str, list[Example]], pages: PageBuilders) -> None:
    """Then casey received the made-up example."""
    example = pages.example(year=YEAR, day=DAY)
    assert got["casey"] == [Example(example.input_data, example.answer_a, None)]


@then("part one in the shared examples file is unchanged")
def part_one_unchanged(users: dict[str, Any], pages: PageBuilders) -> None:
    """Then part one in the shared examples file is unchanged."""
    example = pages.example(year=YEAR, day=DAY)
    parts = json.loads(shared_file(users).read_text(encoding="utf-8"))["parts"]
    assert parts["a"] == [
        {"input_data": example.input_data, "answer": example.answer_a}
    ]
