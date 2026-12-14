"""BDD: one account never sees another's answers or inputs (US2, FR-008)."""

# Standard libraries
from collections.abc import (  # pytest-bdd reads annotations at run time
    Callable,
    Iterable,
)
from pathlib import Path

# Third-party packages
import pytest
from aocd import examples as aocd_examples
from aocd.exceptions import AocdError
from aocd.models import Puzzle
from pytest_bdd import given, parsers, scenarios, then, when
from pytest_mock import MockerFixture  # pytest-bdd reads annotations at run time

# Local application
from aoc_framework.users.models import (
    AocUser,  # pytest-bdd reads annotations at run time
)
from tests.support.fake_site import (  # pytest-bdd reads annotations at run time
    FakeAccount,
    FakeAdvent,
)

pytestmark = pytest.mark.bdd

scenarios("account_isolation.feature")

YEAR = 2016
DAY = 6

ROBIN_INPUT = "ROBIN-REAL-INPUT"


@pytest.fixture
def reads() -> list[tuple[str, Path]]:
    """Record ``(scenario step label, path)`` for every file access."""
    return []


@pytest.fixture
def parser_calls() -> list[tuple[object, list[str]]]:
    """Record the arguments the example parser was called with."""
    return []


@given(
    parsers.parse(
        "robin has cached a solved page and an input for {year:d} day {day:d}"
    )
)
def robin_cached(
    users: dict[str, AocUser],
    people: dict[str, FakeAccount],
    fake_advent: FakeAdvent,
    year: int,
    day: int,
) -> None:
    """Given robin has cached a solved page and an input for <year> day <day>."""
    fake_advent.set_state(people["robin"], year=year, day=day, state="solved")
    puzzle = users["robin"].puzzle(year=year, day=day)
    puzzle.input_data  # noqa: B018
    puzzle.answer_a  # noqa: B018


@given("robin's files are also placed where aocd would look for them")
def robin_upstream_style(
    configured_data_dir: Path, people: dict[str, FakeAccount]
) -> None:
    """Given robin's files are also placed where aocd would look for them."""
    folder = configured_data_dir / people["robin"].account_id
    solved = (folder / "2016" / f"{YEAR}_{DAY:02d}_prose.2.html").read_text(
        encoding="utf-8"
    )
    (folder / f"{YEAR}_{DAY:02d}_prose.2.html").write_text(solved, encoding="utf-8")
    (folder / f"{YEAR}_{DAY:02d}_prose.1.html").write_text(solved, encoding="utf-8")
    (folder / f"{YEAR}_{DAY:02d}_input.txt").write_text(ROBIN_INPUT, encoding="utf-8")


@given("all file reads are being recorded", target_fixture="recording")
def record_reads(
    monkeypatch: pytest.MonkeyPatch, reads: list[tuple[str, Path]]
) -> None:
    """Given all file reads are being recorded."""
    for method in ("read_text", "read_bytes", "open", "glob", "iterdir", "rglob"):
        real = getattr(Path, method)

        def spy(
            self: Path,
            *args: object,
            _real: Callable[..., object] = real,
            **kwargs: object,
        ) -> object:
            reads.append(("any", Path(self)))
            return _real(self, *args, **kwargs)

        monkeypatch.setattr(Path, method, spy)


def forget_reads(reads: list[tuple[str, Path]]) -> None:
    """Forget the reads made while the scenario was being set up."""
    reads.clear()


@when(
    parsers.parse("casey reads the puzzle prose of {year:d} day {day:d}"),
    target_fixture="prose",
)
def casey_reads_prose(
    users: dict[str, AocUser], reads: list[tuple[str, Path]], year: int, day: int
) -> str:
    """When casey reads the puzzle prose of <year> day <day>."""
    forget_reads(reads)
    return users["casey"].puzzle(year=year, day=day)._get_prose(force_precheck=True)  # noqa: SLF001


@when(
    parsers.parse(
        "casey asks for the examples of {year:d} day {day:d} "
        "with a parser that wants real inputs"
    )
)
def casey_asks_examples(
    users: dict[str, AocUser],
    reads: list[tuple[str, Path]],
    mocker: MockerFixture,
    parser_calls: list[tuple[object, list[str]]],
    year: int,
    day: int,
) -> None:
    """When casey asks for <year> day <day> examples, with a real-input parser."""

    def record(page: object, real_inputs: Iterable[str]) -> list[object]:
        parser_calls.append((page, list(real_inputs)))
        return []

    parser = mocker.Mock(side_effect=record)
    parser.uses_real_datas = True
    mocker.patch("aoc_framework.cache.puzzle.load_example_parser", return_value=parser)
    forget_reads(reads)
    users["casey"].puzzle(year=year, day=day).examples  # noqa: B018


@when(
    parsers.parse(
        "casey and robin each read the input and prose of {year:d} day {day:d}"
    ),
    target_fixture="reads_by_person",
)
def both_read(
    users: dict[str, AocUser], reads: list[tuple[str, Path]], year: int, day: int
) -> dict[str, list[Path]]:
    """When casey and robin each read the input and prose of <year> day <day>."""
    by_person: dict[str, list[Path]] = {}
    for name in ("casey", "robin"):
        forget_reads(reads)
        puzzle = users[name].puzzle(year=year, day=day)
        puzzle.input_data  # noqa: B018
        puzzle._get_prose(force_precheck=True)  # noqa: SLF001
        puzzle.examples  # noqa: B018
        by_person[name] = [path for _label, path in reads]
    return by_person


@when(
    parsers.parse(
        "aocd's unmodified lookups run for casey's puzzle of {year:d} day {day:d}"
    ),
    target_fixture="upstream",
)
def upstream_lookups(
    users: dict[str, AocUser], mocker: MockerFixture, year: int, day: int
) -> dict[str, object]:
    """When aocd's unmodified lookups run for casey's puzzle of <year> day <day>."""
    puzzle = users["casey"].puzzle(year=year, day=day)
    request = mocker.patch.object(type(puzzle), "_request_puzzle_page")
    found: dict[str, object] = {
        "real_inputs": aocd_examples._get_unique_real_inputs(year, day)  # noqa: SLF001
    }
    try:
        found["prose"] = Puzzle._get_prose(puzzle, force_precheck=True)  # noqa: SLF001
    except AocdError:
        found["prose"] = None
    found["asked_site"] = request.called
    return found


@then("casey's text contains nothing of robin's")
def nothing_of_robin(prose: str, people: dict[str, FakeAccount]) -> None:
    """Then casey's text contains nothing of robin's."""
    robin = people["robin"]
    for secret in (
        robin.display_name,
        robin.answer_for(year=YEAR, day=DAY, part="a"),
        robin.answer_for(year=YEAR, day=DAY, part="b"),
        "Your puzzle answer was",
    ):
        assert secret not in prose


def opened_in(reads: list[tuple[str, Path]], folder: Path) -> list[Path]:
    """Return the recorded paths that are ``folder`` or inside it."""
    return [path for _label, path in reads if folder in (path, *path.parents)]


@then("no file of robin's folder was opened")
def robin_not_opened(
    configured_data_dir: Path,
    people: dict[str, FakeAccount],
    reads: list[tuple[str, Path]],
) -> None:
    """Then no file of robin's folder was opened."""
    assert reads
    assert opened_in(reads, configured_data_dir / people["robin"].account_id) == []


@then("the parser was given no real input")
def parser_got_nothing(parser_calls: list[tuple[object, list[str]]]) -> None:
    """Then the parser was given no real input."""
    assert parser_calls
    assert all(real_inputs == [] for _page, real_inputs in parser_calls)
    assert all(ROBIN_INPUT not in repr(call) for call in parser_calls)


FEATURE_ONE_FILES = {"accounts.json", "tokens.json", "users.json", ".tokens.lock"}


def allowed(
    configured_data_dir: Path,
    people: dict[str, FakeAccount],
    name: str,
    paths: list[Path],
) -> list[Path]:
    """Return the data-folder paths read for ``name`` that are not its own or shared."""
    own = configured_data_dir / people[name].account_id
    folders = [own, configured_data_dir / "prose", configured_data_dir / "examples"]
    return [
        path
        for path in paths
        if configured_data_dir in path.parents
        and path.name not in FEATURE_ONE_FILES
        and not any(folder in (path, *path.parents) for folder in folders)
    ]


@then("every file read for casey is in casey's folder or the shared folders")
def casey_reads(
    configured_data_dir: Path,
    people: dict[str, FakeAccount],
    reads_by_person: dict[str, list[Path]],
) -> None:
    """Then every file read for casey is in casey's folder or the shared folders."""
    assert reads_by_person["casey"]
    assert allowed(configured_data_dir, people, "casey", reads_by_person["casey"]) == []


@then("every file read for robin is in robin's folder or the shared folders")
def robin_reads(
    configured_data_dir: Path,
    people: dict[str, FakeAccount],
    reads_by_person: dict[str, list[Path]],
) -> None:
    """Then every file read for robin is in robin's folder or the shared folders."""
    assert reads_by_person["robin"]
    assert allowed(configured_data_dir, people, "robin", reads_by_person["robin"]) == []


@then("the real inputs found are none")
def no_real_inputs(upstream: dict[str, object]) -> None:
    """Then the real inputs found are none."""
    assert upstream["real_inputs"] == []


@then("the prose lookup found nothing and had to ask the site")
def prose_nothing(upstream: dict[str, object]) -> None:
    """Then the prose lookup found nothing and had to ask the site."""
    assert upstream["prose"] is None
    assert upstream["asked_site"] is True
