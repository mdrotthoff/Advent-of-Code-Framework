"""BDD: shared pages hold the puzzle text only and are valid HTML (US3, FR-021)."""

import pytest
from pytest_bdd import given, parsers, scenarios, then, when

from aoc_framework.cache.errors import PageNotRecognisedError
from aoc_framework.users._aocd import Puzzle
from aoc_framework.users.registry import add_user, get_user

pytestmark = pytest.mark.bdd

scenarios("features/page_cleaning.feature")

YEAR = 2016
DAY = 6


@pytest.fixture
def state() -> dict[str, object]:
    """Hold what the scenario's steps produced."""
    return {}


@given("the fake site knows casey")
def site_knows(fake_advent, account_a) -> None:
    fake_advent.register(account_a)


@given("casey is a registered user")
def registered(configured_data_dir, fake_advent, account_a, state) -> None:
    add_user(name=account_a.name, token=account_a.token)
    state["user"] = get_user(name=account_a.name, owner_of=fake_advent.owner_of)


def puzzle_of(state):
    """Return casey's puzzle for the test date."""
    return state["user"].puzzle(year=YEAR, day=DAY)


@when(parsers.parse("casey fetches the initial page of {year:d} day {day:d}"))
def fetch_initial(state, year: int, day: int) -> None:
    state["puzzle"] = state["user"].puzzle(year=year, day=day)
    state["puzzle"]._request_puzzle_page()  # noqa: SLF001


@when("casey fetches an initial page that has no title")
def fetch_bad_page(state, mocker) -> None:
    puzzle = puzzle_of(state)

    def stage(self: Puzzle) -> None:
        self.prose0_path.write_text("<html><body>no title</body></html>")

    mocker.patch.object(
        Puzzle, "_request_puzzle_page", autospec=True, side_effect=stage
    )
    with pytest.raises(PageNotRecognisedError):
        puzzle._request_puzzle_page()  # noqa: SLF001
    state["puzzle"] = puzzle


@given(parsers.parse("casey solved both parts of {year:d} day {day:d}"))
def solved(fake_advent, account_a, state, year: int, day: int) -> None:
    fake_advent.set_state(account_a, year=year, day=day, state="solved")
    puzzle = state["user"].puzzle(year=year, day=day)
    puzzle.answer_a  # noqa: B018  # aocd fetches and saves the solved page
    state["puzzle"] = puzzle


@when(parsers.parse("casey's page of {year:d} day {day:d} is read for examples"))
def read_for_examples(state, year: int, day: int) -> None:
    state["text"] = state["puzzle"]._get_prose(force_precheck=True)  # noqa: SLF001


@then(
    parsers.parse("the shared initial page of {year:d} day {day:d} has the puzzle text")
)
def has_puzzle_text(state, pages) -> None:
    text = state["puzzle"]._paths.shared_initial_page.read_text(encoding="utf-8")  # noqa: SLF001
    example = pages.example(year=YEAR, day=DAY)
    assert example.input_data in text
    assert f"<title>Day {DAY} - Advent of Code {YEAR}</title>" in text


@then("it has no header, footer, display name, star count or form")
def has_nothing_else(state, account_a) -> None:
    text = state["puzzle"]._paths.shared_initial_page.read_text(encoding="utf-8")  # noqa: SLF001
    for forbidden in (
        account_a.display_name,
        f"{account_a.stars}*",
        "footer text",
        "<form",
        "<header",
        "<nav",
    ):
        assert forbidden not in text


@then(
    parsers.parse(
        "the shared initial page of {year:d} day {day:d} passes a strict HTML check"
    )
)
def page_valid(state, assert_valid_html) -> None:
    page = state["puzzle"]._paths.shared_initial_page  # noqa: SLF001
    assert_valid_html(page.read_text(encoding="utf-8"))


@then("the text read has no answer paragraph and none of casey's answers")
def no_answers(state, account_a) -> None:
    text = state["text"]
    assert "Your puzzle answer was" not in text
    for part in ("a", "b"):
        assert account_a.answer_for(year=YEAR, day=DAY, part=part) not in text


@then("it is a valid document")
def is_valid(state, assert_valid_html) -> None:
    assert_valid_html(state["text"])


@then("the saved solved page equals the page the site served")
def byte_identical(state, pages, account_a) -> None:
    served = pages.solved(account_a, year=YEAR, day=DAY)
    assert state["puzzle"].prose2_path.read_text(encoding="utf-8") == served


@then(parsers.parse("nothing is shared for {year:d} day {day:d}"))
def nothing_shared(state, year: int, day: int) -> None:
    assert not state["puzzle"]._paths.shared_initial_page.exists()  # noqa: SLF001


@then("the private staging copy is kept")
def staging_kept(state) -> None:
    assert state["puzzle"].prose0_path.is_file()
