"""Guard tests: an aocd upgrade that reopens a cross-account path fails here (R-03)."""

from __future__ import annotations

# Standard libraries
import ast
import importlib.metadata
import inspect
from functools import cached_property
from pathlib import Path
from typing import TYPE_CHECKING, cast

# Third-party packages
import aocd
import pytest
from aocd import examples as aocd_examples
from aocd.models import Puzzle

# Local application
from aoc_framework.cache.puzzle import CachedPuzzle
from aoc_framework.private_files import PrivatePath

if TYPE_CHECKING:
    from collections.abc import Callable

    from pytest_mock import MockerFixture

    from tests.support.fake_site import FakeAccount, FakeAdvent, PageBuilders

VERIFIED_VERSION = "2.2.1"
OVERRIDDEN = {"_get_prose", "_get_examples", "_request_puzzle_page", "input_data"}
GLOB_SITES = {
    ("models", "_get_prose"),
    ("examples", "_get_unique_real_inputs"),
    ("cookies", "get_working_tokens"),
}
YEAR = 2016
DAY = 6


def plain_function(member: object) -> Callable[..., object]:
    """Return the function behind a method or a ``cached_property``."""
    if isinstance(member, cached_property):
        return member.func
    return cast("Callable[..., object]", member)


@pytest.mark.unit
def test_the_installed_aocd_is_the_version_the_design_was_verified_against() -> None:
    """Show that the installed aocd is the version the design was verified against."""
    # Act
    installed = importlib.metadata.version("advent-of-code-data")

    # Assert
    assert installed == VERIFIED_VERSION, (
        f"advent-of-code-data is {installed}, verified against {VERIFIED_VERSION}: "
        "re-verify research R-01 and R-03 (the cross-account lookups) before upgrading"
    )


@pytest.mark.unit
def test_the_methods_this_feature_redefines_are_exactly_the_expected_ones() -> None:
    """Show that the methods this feature redefines are exactly the expected ones."""
    # Act
    redefined = {
        name
        for name, value in vars(CachedPuzzle).items()
        if name in vars(Puzzle)
        and not name.startswith("__")
        and (callable(value) or isinstance(value, cached_property))
    }

    # Assert
    assert redefined == OVERRIDDEN


@pytest.mark.unit
@pytest.mark.parametrize("name", sorted(OVERRIDDEN))
def test_each_override_keeps_the_upstream_signature(name: str) -> None:
    """Show that each override keeps the upstream signature."""
    # Arrange
    ours = inspect.signature(plain_function(getattr(CachedPuzzle, name)))
    upstream = inspect.signature(plain_function(getattr(Puzzle, name)))

    # Act / Assert
    assert [(p.name, p.default) for p in ours.parameters.values()] == [
        (p.name, p.default) for p in upstream.parameters.values()
    ]


@pytest.mark.unit
def test_upstream_prose_lookup_finds_nothing_of_another_account_in_the_layout(
    build_puzzle: Callable[..., CachedPuzzle],
    account_a: FakeAccount,
    account_b: FakeAccount,
    pages: PageBuilders,
    mocker: MockerFixture,
) -> None:
    """Show that the upstream prose lookup finds nothing of another account."""
    # Arrange
    puzzle = build_puzzle(account_a, year=YEAR, day=DAY)
    other = build_puzzle(account_b, year=YEAR, day=DAY)
    other.prose2_path.write_text(pages.solved(account_b, year=YEAR, day=DAY))
    other.prose1_path.write_text(pages.solved(account_b, year=YEAR, day=DAY))
    request = mocker.patch.object(CachedPuzzle, "_request_puzzle_page")

    # Act / Assert
    with pytest.raises(aocd.exceptions.AocdError):
        Puzzle._get_prose(puzzle, force_precheck=True)  # noqa: SLF001

    request.assert_called()  # nothing was found, so upstream had to ask the site


@pytest.mark.unit
def test_upstream_real_input_lookup_finds_nothing_in_the_layout(
    build_puzzle: Callable[..., CachedPuzzle], account_b: FakeAccount
) -> None:
    """Show that upstream real input lookup finds nothing in the layout."""
    # Arrange
    other = build_puzzle(account_b, year=YEAR, day=DAY)
    other.input_data_path.write_text("real input of b")

    # Act / Assert
    assert aocd_examples._get_unique_real_inputs(YEAR, DAY) == []  # noqa: SLF001


@pytest.mark.unit
def test_aocds_write_sites_all_go_through_private_path_write_text(
    build_puzzle: Callable[..., CachedPuzzle],
    account_a: FakeAccount,
    fake_advent: FakeAdvent,
    mocker: MockerFixture,
) -> None:
    """Show that every write site of aocd goes through `PrivatePath.write_text`."""
    # Arrange
    fake_advent.register(account_a)
    fake_advent.set_state(account_a, year=YEAR, day=DAY, state="solved")
    puzzle = build_puzzle(account_a, year=YEAR, day=DAY)
    written: list[Path] = []
    real = PrivatePath.write_text

    def spy(self: PrivatePath, data: str, *args: object, **kwargs: object) -> int:
        written.append(Path(self))
        return real(self, data, *args, **kwargs)  # pyrefly: ignore[bad-argument-type]

    mocker.patch.object(PrivatePath, "write_text", spy)

    # Act
    Puzzle._request_puzzle_page(puzzle)  # noqa: SLF001
    puzzle._save_submit_result("1", "a", "message", "now")  # noqa: SLF001

    # Assert
    assert {path.name for path in written} == {
        "2016_06_prose.2.html",
        "2016_06a_answer.txt",
        "2016_06b_answer.txt",
        "2016_06_post.json",
    }


def glob_sites(*, package: Path) -> set[tuple[str, str]]:
    """Return ``(module, function)`` for every ``.glob(`` call in the aocd source."""
    found: set[tuple[str, str]] = set()
    for source in package.glob("*.py"):
        tree = ast.parse(source.read_text(encoding="utf-8"))
        for function in ast.walk(tree):
            if not isinstance(function, ast.FunctionDef | ast.AsyncFunctionDef):
                continue
            for node in ast.walk(function):
                if (
                    isinstance(node, ast.Call)
                    and isinstance(node.func, ast.Attribute)
                    and node.func.attr in {"glob", "rglob"}
                ):
                    found.add((source.stem, function.name))
    return found


@pytest.mark.unit
def test_aocd_has_no_new_filesystem_search_that_could_cross_accounts() -> None:
    """Show that aocd has no new filesystem search that could cross accounts."""
    # Arrange
    package = Path(inspect.getfile(aocd)).parent

    # Act / Assert
    assert glob_sites(package=package) == GLOB_SITES


@pytest.mark.unit
def test_a_built_puzzle_has_the_submit_address_and_the_result_memory(
    build_puzzle: Callable[..., CachedPuzzle], account_a: FakeAccount
) -> None:
    """Show that a built puzzle has the submit address and the result memory."""
    # Act
    puzzle = build_puzzle(account_a, year=2016, day=6)

    # Assert
    assert puzzle.submit_url.endswith("/2016/day/6/answer")
    assert puzzle.submit_results == []
    assert puzzle._is_final_day is False  # noqa: SLF001


@pytest.mark.unit
def test_submit_answer_never_goes_through_aocds_submit(
    build_puzzle: Callable[..., CachedPuzzle],
    account_a: FakeAccount,
    mocker: MockerFixture,
) -> None:
    """Show that `submit_answer` never goes through the submit of aocd."""
    from aocd.models import Puzzle  # noqa: PLC0415

    # Arrange
    puzzle = build_puzzle(account_a, year=2016, day=6)
    spy = mocker.patch.object(Puzzle, "_submit")
    puzzle.answer_a_path.write_text("5", encoding="utf-8")

    # Act
    puzzle.submit_answer(part="a", value="5")

    # Assert
    spy.assert_not_called()
