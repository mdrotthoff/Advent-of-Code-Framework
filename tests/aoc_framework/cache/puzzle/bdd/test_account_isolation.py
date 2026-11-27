"""BDD: one account never sees another's answers or inputs (US2, FR-008)."""

from pathlib import Path

import pytest
from aocd import examples as aocd_examples
from aocd.exceptions import AocdError
from aocd.models import Puzzle
from pytest_bdd import given, parsers, scenarios, then, when

pytestmark = pytest.mark.bdd

scenarios("features/account_isolation.feature")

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
def robin_cached(users, people, fake_advent, year: int, day: int) -> None:
    fake_advent.set_state(people["robin"], year=year, day=day, state="solved")
    puzzle = users["robin"].puzzle(year=year, day=day)
    puzzle.input_data  # noqa: B018
    puzzle.answer_a  # noqa: B018


@given("robin's files are also placed where aocd would look for them")
def robin_upstream_style(configured_data_dir: Path, people) -> None:
    folder = configured_data_dir / people["robin"].account_id
    solved = (folder / "2016" / f"{YEAR}_{DAY:02d}_prose.2.html").read_text(
        encoding="utf-8"
    )
    (folder / f"{YEAR}_{DAY:02d}_prose.2.html").write_text(solved, encoding="utf-8")
    (folder / f"{YEAR}_{DAY:02d}_prose.1.html").write_text(solved, encoding="utf-8")
    (folder / f"{YEAR}_{DAY:02d}_input.txt").write_text(ROBIN_INPUT, encoding="utf-8")


@given("all file reads are being recorded", target_fixture="recording")
def record_reads(monkeypatch: pytest.MonkeyPatch, reads) -> None:
    for method in ("read_text", "read_bytes", "open", "glob", "iterdir", "rglob"):
        real = getattr(Path, method)

        def spy(self, *args, _real=real, **kwargs):
            reads.append(("any", Path(self)))
            return _real(self, *args, **kwargs)

        monkeypatch.setattr(Path, method, spy)


def forget_reads(reads) -> None:
    """Forget the reads made while the scenario was being set up."""
    reads.clear()


@when(
    parsers.parse("casey reads the puzzle prose of {year:d} day {day:d}"),
    target_fixture="prose",
)
def casey_reads_prose(users, reads, year: int, day: int) -> str:
    forget_reads(reads)
    return users["casey"].puzzle(year=year, day=day)._get_prose(force_precheck=True)  # noqa: SLF001


@when(
    parsers.parse(
        "casey asks for the examples of {year:d} day {day:d} "
        "with a parser that wants real inputs"
    )
)
def casey_asks_examples(
    users, reads, mocker, parser_calls, year: int, day: int
) -> None:
    def record(page, real_inputs):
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
def both_read(users, reads, year: int, day: int) -> dict[str, list[Path]]:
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
def upstream_lookups(users, mocker, year: int, day: int) -> dict[str, object]:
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
def nothing_of_robin(prose: str, people) -> None:
    robin = people["robin"]
    for secret in (
        robin.display_name,
        robin.answer_for(year=YEAR, day=DAY, part="a"),
        robin.answer_for(year=YEAR, day=DAY, part="b"),
        "Your puzzle answer was",
    ):
        assert secret not in prose


def opened_in(reads, folder: Path) -> list[Path]:
    """Return the recorded paths that are ``folder`` or inside it."""
    return [path for _label, path in reads if folder in (path, *path.parents)]


@then("no file of robin's folder was opened")
def robin_not_opened(configured_data_dir: Path, people, reads) -> None:
    assert reads
    assert opened_in(reads, configured_data_dir / people["robin"].account_id) == []


@then("the parser was given no real input")
def parser_got_nothing(parser_calls) -> None:
    assert parser_calls
    assert all(real_inputs == [] for _page, real_inputs in parser_calls)
    assert all(ROBIN_INPUT not in repr(call) for call in parser_calls)


FEATURE_ONE_FILES = {"accounts.json", "tokens.json", "users.json", ".tokens.lock"}


def allowed(
    configured_data_dir: Path, people, name: str, paths: list[Path]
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
def casey_reads(configured_data_dir: Path, people, reads_by_person) -> None:
    assert reads_by_person["casey"]
    assert allowed(configured_data_dir, people, "casey", reads_by_person["casey"]) == []


@then("every file read for robin is in robin's folder or the shared folders")
def robin_reads(configured_data_dir: Path, people, reads_by_person) -> None:
    assert reads_by_person["robin"]
    assert allowed(configured_data_dir, people, "robin", reads_by_person["robin"]) == []


@then("the real inputs found are none")
def no_real_inputs(upstream) -> None:
    assert upstream["real_inputs"] == []


@then("the prose lookup found nothing and had to ask the site")
def prose_nothing(upstream) -> None:
    assert upstream["prose"] is None
    assert upstream["asked_site"] is True
