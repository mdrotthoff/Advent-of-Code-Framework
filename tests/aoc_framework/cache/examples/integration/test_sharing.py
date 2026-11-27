"""Integration tests: the first account pays, the others reuse (SC-003 to SC-005)."""

import json
import threading
from typing import TYPE_CHECKING

import pytest
from aocd_example_parser import reference

from aoc_framework.cache.examples import read_shared_examples, write_shared_examples
from aoc_framework.users._aocd import Example

if TYPE_CHECKING:
    from pathlib import Path

YEAR = 2016
DAY = 6
YEAR_ARGS = {"year": YEAR, "day": DAY}
PAGE_PATH = f"/{YEAR}/day/{DAY}"


@pytest.fixture
def parser(mocker):
    """Wrap the real reference parser, recording every call."""
    spy = mocker.Mock(side_effect=reference)
    mocker.patch("aoc_framework.cache.puzzle.load_example_parser", return_value=spy)
    return spy


@pytest.fixture
def puzzle_a(make_user, account_a):
    """Return account A's puzzle (its state on the fake site is read lazily)."""
    return make_user(account_a).puzzle(**YEAR_ARGS)


@pytest.fixture
def puzzle_b(make_user, account_b):
    """Return account B's puzzle."""
    return make_user(account_b).puzzle(**YEAR_ARGS)


@pytest.mark.integration
def test_the_first_account_writes_the_file_and_the_second_reuses_it(
    puzzle_a, puzzle_b, fake_advent, parser, pages
) -> None:
    example = pages.example(**YEAR_ARGS)
    first = puzzle_a.examples
    calls_after_first = parser.call_count

    second = puzzle_b.examples

    assert first == second == [Example(example.input_data, example.answer_a, None)]
    assert puzzle_a._paths.shared_examples.is_file()  # noqa: SLF001
    assert parser.call_count == calls_after_first  # B parsed nothing
    assert fake_advent.count("GET", PAGE_PATH) == 1  # B requested no page (SC-003)


@pytest.mark.integration
def test_part_two_is_added_later_and_part_one_stays_as_stored(
    puzzle_a, puzzle_b, fake_advent, account_b, pages
) -> None:
    example = pages.example(**YEAR_ARGS)
    puzzle_a.examples  # noqa: B018
    path = puzzle_a._paths.shared_examples  # noqa: SLF001
    part_one_before = json.loads(path.read_text(encoding="utf-8"))["parts"]["a"]
    fake_advent.set_state(account_b, **YEAR_ARGS, state="part_one_solved")
    puzzle_b.answer_a  # noqa: B018  # aocd fetches and saves B's own solved page

    after = puzzle_b.examples

    stored = json.loads(path.read_text(encoding="utf-8"))["parts"]
    assert stored["a"] == part_one_before
    assert [e["answer"] for e in stored["b"]] == [example.answer_b]
    assert after == [Example(example.input_data, example.answer_a, example.answer_b)]


@pytest.mark.integration
def test_with_both_parts_stored_no_page_is_read_and_no_parser_runs(
    puzzle_a, puzzle_b, fake_advent, account_b, parser
) -> None:
    fake_advent.set_state(account_b, **YEAR_ARGS, state="part_one_solved")
    puzzle_b.answer_a  # noqa: B018  # aocd fetches and saves B's own solved page
    full = puzzle_b.examples
    calls, requests = parser.call_count, fake_advent.count("GET", PAGE_PATH)

    assert puzzle_a.examples == full  # A has never fetched anything itself
    assert puzzle_b.examples == full  # B holds a solved page, yet nothing is missing

    assert parser.call_count == calls
    assert fake_advent.count("GET", PAGE_PATH) == requests


@pytest.mark.integration
def test_a_later_differing_extraction_changes_nothing(
    puzzle_a, puzzle_b, fake_advent, account_b, mocker
) -> None:
    puzzle_a.examples  # noqa: B018
    path = puzzle_a._paths.shared_examples  # noqa: SLF001
    part_one_before = json.loads(path.read_text(encoding="utf-8"))["parts"]["a"]
    fake_advent.set_state(account_b, **YEAR_ARGS, state="part_one_solved")
    different = mocker.Mock(return_value=[Example("OTHER", "9", None)])
    mocker.patch(
        "aoc_framework.cache.puzzle.load_example_parser", return_value=different
    )
    puzzle_b.answer_a  # noqa: B018  # aocd fetches and saves B's own solved page

    result = puzzle_b.examples

    stored = json.loads(path.read_text(encoding="utf-8"))["parts"]
    assert stored["a"] == part_one_before
    assert Example("OTHER", "9", None) not in result


@pytest.mark.integration
def test_an_account_without_its_own_solved_page_never_reparses_for_part_two(
    puzzle_a, puzzle_b, fake_advent, parser
) -> None:
    puzzle_a.examples  # noqa: B018
    calls = parser.call_count

    puzzle_b.examples  # noqa: B018
    puzzle_b.examples  # noqa: B018

    assert parser.call_count == calls
    assert fake_advent.count("GET", PAGE_PATH) == 1


@pytest.mark.integration
def test_a_damaged_shared_file_is_rebuilt(puzzle_a, pages) -> None:
    path = puzzle_a._paths.shared_examples  # noqa: SLF001
    path.parent.mkdir(parents=True)
    path.write_text("{ damaged")
    example = pages.example(**YEAR_ARGS)

    result = puzzle_a.examples

    assert result == [Example(example.input_data, example.answer_a, None)]
    assert read_shared_examples(path=path) is not None


@pytest.mark.integration
def test_no_example_data_writes_nothing(puzzle_a, mocker) -> None:
    mocker.patch(
        "aoc_framework.cache.puzzle.load_example_parser", return_value=lambda *_: []
    )

    assert puzzle_a.examples == []

    assert not puzzle_a._layout.root.joinpath("examples").exists()  # noqa: SLF001


@pytest.mark.integration
def test_two_threads_writing_one_file_leave_one_valid_file(
    configured_data_dir: Path,
) -> None:
    path = configured_data_dir / "examples" / "2016" / "2016_06_examples.json"
    values = [
        {"version": 1, "parts": {"a": [{"input_data": f"writer {n}", "answer": "1"}]}}
        for n in range(2)
    ]
    barrier = threading.Barrier(2)

    def write(value) -> None:
        barrier.wait()
        for _ in range(20):
            write_shared_examples(root=configured_data_dir, path=path, data=value)

    threads = [threading.Thread(target=write, args=(v,)) for v in values]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()

    assert read_shared_examples(path=path) in values
    assert [p.name for p in path.parent.iterdir()] == [path.name]


@pytest.fixture
def both_accounts(account_a, account_b):
    """Return the two made-up accounts together."""
    return (account_a, account_b)


@pytest.mark.integration
def test_nothing_account_specific_reaches_the_shared_folders(
    puzzle_a, puzzle_b, fake_advent, both_accounts, assert_valid_html
) -> None:
    fake_advent.set_state(both_accounts[1], **YEAR_ARGS, state="solved")
    puzzle_a.examples  # noqa: B018
    puzzle_b.input_data  # noqa: B018
    puzzle_b.examples  # noqa: B018
    forbidden = []
    for account in both_accounts:
        forbidden += [
            account.display_name,
            account.account_id,
            account.token,
            account.input_for(**YEAR_ARGS),
            account.answer_for(part="a", **YEAR_ARGS),
            account.answer_for(part="b", **YEAR_ARGS),
        ]
    root = puzzle_a._layout.root  # noqa: SLF001

    shared_files = [
        path
        for folder in ("prose", "examples")
        for path in (root / folder).rglob("*")
        if path.is_file()
    ]

    assert shared_files
    for path in shared_files:
        content = path.read_text(encoding="utf-8")
        assert not [text for text in forbidden if text in content], path.name
        if path.suffix == ".html":
            assert_valid_html(content)
