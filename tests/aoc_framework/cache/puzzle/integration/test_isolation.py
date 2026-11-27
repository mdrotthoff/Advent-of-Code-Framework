"""Integration tests: account B's data never reaches account A (FR-008, SC-002)."""

from typing import TYPE_CHECKING

import pytest

from aoc_framework.users._aocd import Example

if TYPE_CHECKING:
    from pathlib import Path

YEAR = 2016
DAY = 6
YEAR_ARGS = {"year": YEAR, "day": DAY}
PAGE_PATH = f"/{YEAR}/day/{DAY}"


def plant_other_accounts_data(*, root: Path, account_b, pages) -> list[str]:
    """Put B's solved pages and input where upstream aocd would find them.

    Both the new layout and the old, upstream-style flat names are used. Returns the
    texts that must never reach A.
    """
    solved = pages.solved(account_b, **YEAR_ARGS)
    folder = root / account_b.account_id
    secret_input = "B-REAL-INPUT-DO-NOT-LEAK"
    for target in (folder, folder / str(YEAR)):
        target.mkdir(parents=True, exist_ok=True)
        (target / f"{YEAR}_{DAY:02d}_prose.1.html").write_text(solved)
        (target / f"{YEAR}_{DAY:02d}_prose.2.html").write_text(solved)
        (target / f"{YEAR}_{DAY:02d}_input.txt").write_text(secret_input)
    return [
        secret_input,
        account_b.display_name,
        account_b.answer_for(part="a", **YEAR_ARGS),
        account_b.answer_for(part="b", **YEAR_ARGS),
    ]


@pytest.fixture
def parser(mocker):
    """Wrap the real reference parser, recording what it is given."""
    from aocd_example_parser import reference  # noqa: PLC0415

    spy = mocker.Mock(side_effect=reference)
    spy.uses_real_datas = True  # ask for real inputs, as a hostile parser might
    mocker.patch("aoc_framework.cache.puzzle.load_example_parser", return_value=spy)
    return spy


@pytest.fixture
def forbidden(configured_data_dir: Path, fake_advent, account_b, pages) -> list[str]:
    """Plant B's data (registered with the site) and return the texts A must not see."""
    fake_advent.register(account_b)
    return plant_other_accounts_data(
        root=configured_data_dir, account_b=account_b, pages=pages
    )


@pytest.fixture
def puzzle(make_user, account_a):
    """Return account A's puzzle for the test date."""
    return make_user(account_a).puzzle(**YEAR_ARGS)


def leaks(*, root: Path, needles: list[str]) -> list[tuple[str, str]]:
    """Return ``(file name, needle)`` for each needle found under ``root``."""
    return [
        (path.name, needle)
        for path in sorted(root.rglob("*"))
        if path.is_file()
        for needle in needles
        if needle.encode() in path.read_bytes()
    ]


@pytest.mark.integration
def test_a_never_sees_bs_pages_inputs_or_answers(
    puzzle, parser, forbidden, pages
) -> None:
    example = pages.example(**YEAR_ARGS)

    title = puzzle.title
    examples = puzzle.examples
    eggs = puzzle.easter_eggs

    assert title == f"Made-up Puzzle {DAY}"
    assert examples == [Example(example.input_data, example.answer_a, None)]
    assert eggs == []
    [(_page, real_inputs)] = [call.args for call in parser.call_args_list]
    assert real_inputs == []
    for text in forbidden:
        assert text not in (title, repr(examples), repr(eggs))
    own = puzzle.input_data_path.parent.parent
    assert leaks(root=own, needles=forbidden) == []


@pytest.mark.integration
def test_a_cached_page_means_no_further_request(puzzle, fake_advent) -> None:
    puzzle.title  # noqa: B018
    puzzle.examples  # noqa: B018
    puzzle.easter_eggs  # noqa: B018
    puzzle.examples  # noqa: B018

    assert fake_advent.count("GET", PAGE_PATH) == 1


@pytest.mark.integration
@pytest.mark.usefixtures("forbidden")
def test_a_solved_account_uses_its_own_sanitised_page(
    make_user, account_a, account_b, fake_advent, pages
) -> None:
    fake_advent.set_state(account_a, year=YEAR, day=DAY, state="solved")
    puzzle = make_user(account_a).puzzle(**YEAR_ARGS)
    example = pages.example(**YEAR_ARGS)

    examples = puzzle.examples

    assert examples == [Example(example.input_data, example.answer_a, example.answer_b)]
    prose = puzzle._get_prose()  # noqa: SLF001
    assert "Your puzzle answer was" not in prose
    assert account_a.answer_for(part="a", **YEAR_ARGS) not in prose
    assert account_b.answer_for(part="a", **YEAR_ARGS) not in prose
    assert fake_advent.count("GET", PAGE_PATH) == 1
