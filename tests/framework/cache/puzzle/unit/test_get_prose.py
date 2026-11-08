"""Unit tests: ``_get_prose`` and ``_get_examples`` stay inside the account (FR-008)."""

import logging
from pathlib import Path
from typing import TYPE_CHECKING

import pytest
from aocd.exceptions import AocdError

from framework.cache.errors import PageNotRecognisedError
from framework.cache.pages import clean_initial_page, sanitise_solved_page
from framework.users._aocd import Example

if TYPE_CHECKING:
    from collections.abc import Callable

YEAR = 2016  # a puzzle read with the example parser's default locators
DAY = 6
YEAR_ARGS = {"year": YEAR, "day": DAY}


@pytest.fixture
def puzzle(build_puzzle, account_a):
    """Return account A's puzzle for the test date."""
    return build_puzzle(account_a, **YEAR_ARGS)


@pytest.fixture
def request_page(mocker):
    """Replace the network request by a mock and return it."""
    return mocker.patch("framework.cache.puzzle.CachedPuzzle._request_puzzle_page")


def put(path: Path, text: str) -> None:
    """Write ``text`` at ``path``, creating the folder."""
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def marked_page(*, marker: str) -> str:
    """Return a minimal page for the test date whose only text is ``marker``."""
    return (
        "<!DOCTYPE html><html><head><title>Day 6 - Advent of Code 2016</title></head>"
        f"<body><main><article><p>{marker}</p></article></main></body></html>"
    )


@pytest.mark.unit
def test_the_own_part_two_page_comes_before_every_other_source(
    puzzle, request_page
) -> None:
    put(puzzle.prose2_path, marked_page(marker="TWO"))
    put(puzzle.prose1_path, marked_page(marker="ONE"))
    put(puzzle._paths.shared_initial_page, marked_page(marker="SHARED"))  # noqa: SLF001
    put(puzzle.prose0_path, marked_page(marker="STAGED"))

    text = puzzle._get_prose()  # noqa: SLF001

    assert "TWO" in text
    assert not any(other in text for other in ("ONE", "SHARED", "STAGED"))
    request_page.assert_not_called()


@pytest.mark.unit
def test_a_solved_page_comes_back_without_the_account_s_answers(
    puzzle, request_page, pages, account_a
) -> None:
    solved = pages.solved(account_a, **YEAR_ARGS)
    put(puzzle.prose2_path, solved)

    text = puzzle._get_prose()  # noqa: SLF001

    assert text == sanitise_solved_page(html=solved, **YEAR_ARGS)
    assert "Your puzzle answer was" not in text
    assert account_a.answer_for(part="a", **YEAR_ARGS) not in text
    request_page.assert_not_called()


@pytest.mark.unit
def test_the_own_part_one_page_comes_next_sanitised(
    puzzle, request_page, pages, account_a
) -> None:
    part_one = pages.part_one_solved(account_a, **YEAR_ARGS)
    put(puzzle.prose1_path, part_one)
    put(puzzle._paths.shared_initial_page, marked_page(marker="SHARED"))  # noqa: SLF001

    text = puzzle._get_prose()  # noqa: SLF001

    assert text == sanitise_solved_page(html=part_one, **YEAR_ARGS)
    assert "Your puzzle answer was" not in text
    request_page.assert_not_called()


@pytest.mark.unit
def test_the_shared_initial_page_comes_before_the_staged_one(
    puzzle, request_page, pages, account_a
) -> None:
    shared = clean_initial_page(html=pages.initial(account_a, **YEAR_ARGS), **YEAR_ARGS)
    put(puzzle._paths.shared_initial_page, shared)  # noqa: SLF001
    put(puzzle.prose0_path, "staged, never used here")

    assert puzzle._get_prose() == shared  # noqa: SLF001
    request_page.assert_not_called()


@pytest.mark.unit
def test_the_staged_page_is_cleaned_before_it_is_returned(
    puzzle, request_page, pages, account_a
) -> None:
    raw = pages.initial(account_a, **YEAR_ARGS)
    put(puzzle.prose0_path, raw)

    text = puzzle._get_prose()  # noqa: SLF001

    assert text == clean_initial_page(html=raw, **YEAR_ARGS)
    assert account_a.display_name not in text
    request_page.assert_not_called()


@pytest.mark.unit
def test_with_nothing_cached_the_page_is_requested_once_and_looked_up_again(
    puzzle, request_page, pages, account_a
) -> None:
    raw = pages.initial(account_a, **YEAR_ARGS)
    request_page.side_effect = lambda: put(puzzle.prose0_path, raw)

    text = puzzle._get_prose()  # noqa: SLF001

    assert text == clean_initial_page(html=raw, **YEAR_ARGS)
    request_page.assert_called_once_with()


@pytest.mark.unit
def test_a_request_that_yields_nothing_raises_an_aocd_error(
    puzzle, request_page
) -> None:
    with pytest.raises(AocdError, match="2016/06"):
        puzzle._get_prose()  # noqa: SLF001

    request_page.assert_called_once_with()


@pytest.mark.unit
@pytest.mark.parametrize("force_precheck", [True, False])
def test_force_precheck_changes_nothing(
    puzzle, request_page, pages, account_a, force_precheck: bool
) -> None:
    put(puzzle.prose1_path, pages.part_one_solved(account_a, **YEAR_ARGS))

    with_flag = puzzle._get_prose(force_precheck=force_precheck)  # noqa: SLF001

    assert with_flag == puzzle._get_prose()  # noqa: SLF001
    request_page.assert_not_called()


@pytest.mark.unit
@pytest.mark.parametrize("attribute", ["prose2_path", "prose1_path", "prose0_path"])
def test_an_unreadable_page_raises_page_not_recognised(
    puzzle, request_page, attribute: str
) -> None:
    put(getattr(puzzle, attribute), "<html><body>no title here</body></html>")

    with pytest.raises(PageNotRecognisedError):
        puzzle._get_prose()  # noqa: SLF001

    request_page.assert_not_called()


@pytest.mark.unit
def test_nothing_outside_the_account_and_shared_folders_is_opened(
    puzzle, request_page, pages, account_a, account_b
) -> None:
    root = puzzle.input_data_path.parent.parent.parent
    other = root / account_b.account_id
    for name in ("2016_06_prose.1.html", "2016_06_prose.2.html", "2016_06_input.txt"):
        put(other / name, pages.solved(account_b, **YEAR_ARGS))
        put(other / "2016" / name, pages.solved(account_b, **YEAR_ARGS))
    put(puzzle.prose1_path, pages.part_one_solved(account_a, **YEAR_ARGS))
    touched: list[Path] = []
    with pytest.MonkeyPatch.context() as patch:
        for method in ("read_text", "read_bytes", "open", "glob", "iterdir", "rglob"):
            patch.setattr(Path, method, recording(method=method, touched=touched))

        puzzle._get_prose(force_precheck=True)  # noqa: SLF001
        puzzle._get_examples()  # noqa: SLF001

    assert touched
    assert not [path for path in touched if other in (path, *path.parents)]
    request_page.assert_not_called()


def recording(*, method: str, touched: list[Path]) -> Callable[..., object]:
    """Return a replacement for ``Path.<method>`` that records its path."""
    real = getattr(Path, method)

    def spy(self: Path, *args: object, **kwargs: object) -> object:
        touched.append(Path(self))
        return real(self, *args, **kwargs)

    return spy


@pytest.fixture
def parser(mocker):
    """Replace the example parser loader and return the parser mock."""
    fake = mocker.Mock(return_value=[Example("in", "a", "b")])
    fake.uses_real_datas = True
    mocker.patch("framework.cache.puzzle.load_example_parser", return_value=fake)
    return fake


@pytest.mark.unit
def test_examples_come_from_the_page_and_no_real_input_reaches_the_parser(
    puzzle, request_page, parser, pages, account_a
) -> None:
    put(
        puzzle._paths.shared_initial_page,  # noqa: SLF001
        clean_initial_page(html=pages.initial(account_a, **YEAR_ARGS), **YEAR_ARGS),
    )

    assert puzzle._get_examples() == [Example("in", "a", "b")]  # noqa: SLF001

    [(_page, real_inputs)] = [call.args for call in parser.call_args_list]
    assert real_inputs == []
    request_page.assert_not_called()


@pytest.mark.unit
def test_the_default_parser_finds_the_made_up_example(
    puzzle, request_page, pages, account_a
) -> None:
    put(puzzle.prose1_path, pages.part_one_solved(account_a, **YEAR_ARGS))
    example = pages.example(**YEAR_ARGS)

    assert puzzle._get_examples() == [  # noqa: SLF001
        Example(example.input_data, example.answer_a, example.answer_b)
    ]
    request_page.assert_not_called()


def warnings_of(caplog: pytest.LogCaptureFixture) -> list[str]:
    """Return the messages of the warnings logged so far."""
    return [r.getMessage() for r in caplog.records if r.levelno >= logging.WARNING]


@pytest.mark.unit
@pytest.mark.usefixtures("request_page")
def test_a_parser_failure_gives_an_empty_list_and_a_warning_without_page_text(
    puzzle, parser, pages, account_a, caplog: pytest.LogCaptureFixture
) -> None:
    put(puzzle.prose1_path, pages.part_one_solved(account_a, **YEAR_ARGS))
    parser.side_effect = ValueError("SECRET-PAGE-TEXT")

    with caplog.at_level(logging.WARNING):
        assert puzzle._get_examples() == []  # noqa: SLF001

    assert warnings_of(caplog)
    assert not any("SECRET-PAGE-TEXT" in message for message in warnings_of(caplog))


@pytest.mark.unit
@pytest.mark.usefixtures("request_page")
def test_an_unreadable_page_gives_an_empty_list_and_a_warning_without_page_text(
    puzzle, caplog: pytest.LogCaptureFixture
) -> None:
    put(puzzle.prose1_path, "<html><body>SECRET-PAGE-TEXT</body></html>")

    with caplog.at_level(logging.WARNING):
        assert puzzle._get_examples() == []  # noqa: SLF001

    assert warnings_of(caplog)
    assert not any("SECRET-PAGE-TEXT" in message for message in warnings_of(caplog))
