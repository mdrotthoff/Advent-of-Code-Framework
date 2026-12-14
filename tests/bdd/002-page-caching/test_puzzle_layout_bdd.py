"""BDD: a user's puzzle data is organised by account and year (US1)."""

# Standard libraries
import stat
from collections.abc import Callable  # pytest-bdd reads annotations at run time
from pathlib import Path  # pytest-bdd reads annotations at run time

# Third-party packages
import pytest
from pytest_bdd import given, parsers, scenarios, then, when

# Local application
from aoc_framework.cache.errors import InvalidPuzzleDateError
from aoc_framework.cache.puzzle import CachedPuzzle
from aoc_framework.users.models import (
    AocUser,  # pytest-bdd reads annotations at run time
)
from aoc_framework.users.registry import check_token, get_user, replace_token
from tests.support.fake_site import (  # pytest-bdd reads annotations at run time
    FakeAccount,
    FakeAdvent,
)

pytestmark = pytest.mark.bdd

scenarios("puzzle_layout.feature")

YEAR = 2016
DAY = 6

FLAT = {
    "2025_01_input.txt": b"old flat input",
    "2025_01a_answer.txt": b"",
    "2025_01_prose.1.html": b"<p>old page</p>",
}


FEATURE_ONE_FILES = {"accounts.json", "tokens.json", "users.json", ".tokens.lock"}


def folder_of(root: Path, people: dict[str, FakeAccount], name: str) -> Path:
    """Return the account folder of the scenario person ``name``."""
    return root / people[name].account_id


@when(parsers.parse("{name} fetches the input of year {year:d} day {day:d}"))
@given(parsers.parse("{name} fetched the input of year {year:d} day {day:d}"))
def fetch_input(users: dict[str, AocUser], name: str, year: int, day: int) -> None:
    """When/Given <name> fetches the input of year <year> day <day>."""
    users[name].puzzle(year=year, day=day).input_data  # noqa: B018


@when(
    parsers.parse(
        "{name} submits the right answer of part one for {year:d} day {day:d}"
    )
)
def submit_part_one(
    users: dict[str, AocUser],
    people: dict[str, FakeAccount],
    name: str,
    year: int,
    day: int,
) -> None:
    """When <name> submits the right answer of part one for <year> day <day>."""
    puzzle = users[name].puzzle(year=year, day=day)
    puzzle._submit(  # noqa: SLF001
        value=people[name].answer_for(year=year, day=day, part="a"),
        part="a",
        reopen=False,
        quiet=True,
    )


@when(
    parsers.parse(
        "{name} looks up the answers of {year:d} day {day:d} after solving both parts"
    )
)
def look_up_answers(
    users: dict[str, AocUser],
    people: dict[str, FakeAccount],
    fake_advent: FakeAdvent,
    name: str,
    year: int,
    day: int,
) -> None:
    """When <name> looks up the answers of <year> day <day> after solving."""
    fake_advent.set_state(people[name], year=year, day=day, state="solved")
    puzzle = users[name].puzzle(year=year, day=day)
    puzzle.answer_a  # noqa: B018
    puzzle.answer_b  # noqa: B018
    puzzle.prose0_path.unlink(missing_ok=True)  # the staging copy of the first request


@when(
    parsers.parse(
        "{name}'s token is replaced by {other}'s with the account change allowed"
    )
)
def replace_with_other(
    users: dict[str, AocUser],
    people: dict[str, FakeAccount],
    fake_advent: FakeAdvent,
    name: str,
    other: str,
) -> None:
    """When <name>'s token is replaced by <other>'s, account change allowed."""
    replace_token(name=name, token=people[other].token)
    check_token(name=name, owner_of=fake_advent.owner_of, allow_owner_change=True)
    users[name] = get_user(name=name, owner_of=fake_advent.owner_of)


@given(parsers.parse("{name} has old flat files in the account folder"))
def old_flat_files(
    configured_data_dir: Path, people: dict[str, FakeAccount], name: str
) -> None:
    """Given <name> has old flat files in the account folder."""
    folder = folder_of(configured_data_dir, people, name)
    folder.mkdir(parents=True, exist_ok=True)
    for file_name, content in FLAT.items():
        (folder / file_name).write_bytes(content)


@when(
    parsers.parse("{name} asks for the puzzle of year {year:d} day {day:d}"),
    target_fixture="outcome",
)
def ask_for_puzzle(
    users: dict[str, AocUser], name: str, year: int, day: int
) -> dict[str, object]:
    """When <name> asks for the puzzle of year <year> day <day>."""
    try:
        users[name].puzzle(year=year, day=day)
    except InvalidPuzzleDateError as error:
        return {"error": error}
    return {}


@then(parsers.parse("the files of {name} are:"))
def files_of(
    configured_data_dir: Path,
    people: dict[str, FakeAccount],
    listing: Callable[[Path], list[str]],
    name: str,
    datatable: list[list[str]],
) -> None:
    """Then the files of <name> are:."""
    expected = sorted(row[0] for row in datatable)
    assert listing(folder_of(configured_data_dir, people, name)) == expected


@then(parsers.parse('the file "{relative}" of {name} is readable by its owner only'))
def file_is_private(
    configured_data_dir: Path, people: dict[str, FakeAccount], name: str, relative: str
) -> None:
    """Then the file "<relative>" of <name> is readable by its owner only."""
    path = folder_of(configured_data_dir, people, name) / relative
    assert stat.S_IMODE(path.stat().st_mode) == 0o600


@then(parsers.parse("every folder of {name} is readable by its owner only"))
def every_folder_private(
    configured_data_dir: Path, people: dict[str, FakeAccount], name: str
) -> None:
    """Then every folder of <name> is readable by its owner only."""
    folder = folder_of(configured_data_dir, people, name)
    modes = {
        path.relative_to(configured_data_dir).as_posix(): stat.S_IMODE(
            path.stat().st_mode
        )
        for path in [folder, *folder.rglob("*")]
        if path.is_dir()
    }
    assert len(modes) >= 2  # the account folder and the year folder
    assert set(modes.values()) == {0o700}, modes


@then(parsers.parse("every file of {name} is readable by its owner only"))
def every_file_private(
    configured_data_dir: Path, people: dict[str, FakeAccount], name: str
) -> None:
    """Then every file of <name> is readable by its owner only."""
    folder = folder_of(configured_data_dir, people, name)
    modes = {
        path.name: stat.S_IMODE(path.stat().st_mode)
        for path in folder.rglob("*")
        if path.is_file()
    }
    assert modes
    assert set(modes.values()) == {0o600}, modes


@then(parsers.parse("the files of {name} are unchanged"))
def files_unchanged(
    configured_data_dir: Path,
    people: dict[str, FakeAccount],
    listing: Callable[[Path], list[str]],
    name: str,
) -> None:
    """Then the files of <name> are unchanged."""
    folder = folder_of(configured_data_dir, people, name)
    assert listing(folder) == ["2025/2025_01_input.txt"]


@then(parsers.parse("the old flat files of {name} are unchanged"))
def flat_unchanged(
    configured_data_dir: Path, people: dict[str, FakeAccount], name: str
) -> None:
    """Then the old flat files of <name> are unchanged."""
    folder = folder_of(configured_data_dir, people, name)
    for file_name, content in FLAT.items():
        assert (folder / file_name).read_bytes() == content


@then(parsers.parse("the input of {name} is stored in the year folder"))
def input_in_year_folder(
    configured_data_dir: Path, people: dict[str, FakeAccount], name: str
) -> None:
    """Then the input of <name> is stored in the year folder."""
    folder = folder_of(configured_data_dir, people, name)
    assert (folder / "2025" / "2025_01_input.txt").is_file()


@then(parsers.parse("the account of {name} is recorded"))
def account_recorded(
    users: dict[str, AocUser], people: dict[str, FakeAccount], name: str
) -> None:
    """Then the account of <name> is recorded."""
    assert users[name].account.account_id == people[name].account_id  # pyrefly: ignore[missing-attribute]  # the account is set once the user is verified
    assert isinstance(users[name].puzzle(year=YEAR, day=DAY), CachedPuzzle)


@then(parsers.parse('it is refused naming the "{field}"'))
def refused(outcome: dict[str, object], field: str) -> None:
    """Then it is refused naming the "<field>"."""
    assert f"Invalid {field}" in str(outcome["error"])


@then("nothing was created in the data folder")
def nothing_created(configured_data_dir: Path, people: dict[str, FakeAccount]) -> None:
    """Then nothing was created in the data folder."""
    created = [
        p
        for p in configured_data_dir.rglob("*")
        if p.is_file()
        and p.name not in {"accounts.json", "tokens.json", "users.json", ".tokens.lock"}
    ]
    assert created == []
