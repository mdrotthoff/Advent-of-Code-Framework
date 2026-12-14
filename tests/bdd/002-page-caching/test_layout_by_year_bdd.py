"""BDD: the cache layout puts every file by account and year (US1, FR-001, FR-017)."""

# Standard libraries
from pathlib import Path  # pytest-bdd reads annotations at run time

# Third-party packages
import pytest
from pytest_bdd import given, parsers, scenarios, then, when

# Local application
from aoc_framework.cache.errors import InvalidPuzzleDateError
from aoc_framework.cache.layout import CacheLayout, PuzzlePaths

pytestmark = pytest.mark.bdd

scenarios("layout_by_year.feature")

PRIVATE_ATTRIBUTES = (
    "input",
    "answer_a",
    "answer_b",
    "submit_result",
    "solved_page_1",
    "solved_page_2",
    "initial_page_staging",
)


@pytest.fixture
def data_folder(tmp_path: Path) -> Path:
    """Return the (empty) data folder of the scenario."""
    folder = tmp_path / "aoc-data"
    folder.mkdir()
    return folder


@pytest.fixture
def worked_out() -> list[PuzzlePaths]:
    """Collect the paths worked out during the scenario."""
    return []


@pytest.fixture
def outcome() -> dict[str, object]:
    """Collect the error, if any, that the scenario provoked."""
    return {}


@given(
    parsers.parse('a cache layout for account "{account_id}"'), target_fixture="layout"
)
def a_layout(data_folder: Path, account_id: str) -> CacheLayout:
    """Given a cache layout for account "<account_id>"."""
    return CacheLayout(root=data_folder, account_id=account_id)


@when(parsers.parse("the paths of year {year:d} day {day:d} are worked out"))
def work_out(
    layout: CacheLayout, worked_out: list[PuzzlePaths], year: int, day: int
) -> None:
    """When the paths of year <year> day <day> are worked out."""
    worked_out.append(layout.for_puzzle(year=year, day=day))


@when(parsers.parse("the paths of year {year:d} day {day:d} are requested"))
def request_paths(
    layout: CacheLayout, outcome: dict[str, object], year: int, day: int
) -> None:
    """When the paths of year <year> day <day> are requested."""
    try:
        layout.for_puzzle(year=year, day=day)
    except InvalidPuzzleDateError as error:
        outcome["error"] = error


@then(parsers.parse('it is refused with a message naming the "{field}"'))
def refused(outcome: dict[str, object], field: str) -> None:
    """Then it is refused with a message naming the "<field>"."""
    error = outcome["error"]
    assert isinstance(error, InvalidPuzzleDateError)
    assert f"Invalid {field}" in str(error)


@then("nothing was created in the data folder")
def nothing_created(data_folder: Path) -> None:
    """Then nothing was created in the data folder."""
    assert list(data_folder.iterdir()) == []


@then(parsers.parse('the input path ends with "{tail}"'))
def input_ends_with(worked_out: list[PuzzlePaths], tail: str) -> None:
    """Then the input path ends with "<tail>"."""
    assert worked_out[0].input.as_posix().endswith(tail)


@then("no path is directly inside the account folder")
def nothing_in_account_folder(
    layout: CacheLayout, worked_out: list[PuzzlePaths]
) -> None:
    """Then no path is directly inside the account folder."""
    account_folder = layout.root / layout.account_id
    for name in PRIVATE_ATTRIBUTES:
        assert getattr(worked_out[0], name).parent != account_folder


@then("the answers, the submit record and the solved pages are in the input's folder")
def same_folder(worked_out: list[PuzzlePaths]) -> None:
    """Then the answers, submit record and solved pages share the input's folder."""
    paths = worked_out[0]
    for name in PRIVATE_ATTRIBUTES:
        assert getattr(paths, name).parent == paths.input.parent == paths.year_dir


@then("the two year folders differ")
def year_folders_differ(worked_out: list[PuzzlePaths]) -> None:
    """Then the two year folders differ."""
    assert worked_out[0].year_dir != worked_out[1].year_dir


@then("no path of one year is inside the other's folder")
def no_cross_year(worked_out: list[PuzzlePaths]) -> None:
    """Then no path of one year is inside the other's folder."""
    first, second = worked_out
    for name in PRIVATE_ATTRIBUTES:
        assert not getattr(first, name).is_relative_to(second.year_dir)
        assert not getattr(second, name).is_relative_to(first.year_dir)


@then(parsers.parse('the shared initial page ends with "{tail}"'))
def shared_page_tail(worked_out: list[PuzzlePaths], tail: str) -> None:
    """Then the shared initial page ends with "<tail>"."""
    assert worked_out[0].shared_initial_page.as_posix().endswith(tail)


@then(parsers.parse('the shared examples file ends with "{tail}"'))
def shared_examples_tail(worked_out: list[PuzzlePaths], tail: str) -> None:
    """Then the shared examples file ends with "<tail>"."""
    assert worked_out[0].shared_examples.as_posix().endswith(tail)


@then("the shared paths are not inside the account folder")
def shared_apart(layout: CacheLayout, worked_out: list[PuzzlePaths]) -> None:
    """Then the shared paths are not inside the account folder."""
    account_folder = layout.root / layout.account_id
    for path in (worked_out[0].shared_initial_page, worked_out[0].shared_examples):
        assert not path.is_relative_to(account_folder)
