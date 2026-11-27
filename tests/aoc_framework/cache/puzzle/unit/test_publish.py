"""Unit tests: publishing the cleaned initial page to the shared folder (FR-004)."""

from pathlib import Path

import pytest

from aoc_framework.cache.errors import PageNotRecognisedError
from aoc_framework.cache.pages import clean_initial_page
from aoc_framework.private_files import PrivatePath
from aoc_framework.users._aocd import Puzzle

YEAR = 2016
DAY = 6
YEAR_ARGS = {"year": YEAR, "day": DAY}


@pytest.fixture
def puzzle(make_user, account_a):
    """Return account A's puzzle for the test date, over the fake site."""
    return make_user(account_a).puzzle(**YEAR_ARGS)


def shared_page(puzzle) -> Path:
    """Return the shared initial page path of the puzzle."""
    return puzzle._paths.shared_initial_page  # noqa: SLF001


@pytest.fixture
def stage_bad_page(mocker):
    """Make aocd's request stage a page that cannot be cleaned."""

    def stage(self: Puzzle) -> None:
        self.prose0_path.write_text("<html><body>RAW-SECRET</body></html>")

    return mocker.patch.object(
        Puzzle, "_request_puzzle_page", autospec=True, side_effect=stage
    )


@pytest.mark.unit
def test_a_fetch_publishes_the_cleaned_page_and_leaves_no_staging_file(
    puzzle, pages, account_a, assert_valid_html
) -> None:
    puzzle._request_puzzle_page()  # noqa: SLF001

    published = shared_page(puzzle).read_text(encoding="utf-8")
    assert published == clean_initial_page(
        html=pages.initial(account_a, **YEAR_ARGS), **YEAR_ARGS
    )
    for forbidden in (
        account_a.display_name,
        f"{account_a.stars}*",
        "footer text",
        "<form",
        "<header",
        account_a.answer_for(part="a", **YEAR_ARGS),
    ):
        assert forbidden not in published, forbidden
    assert_valid_html(published)
    assert not puzzle.prose0_path.exists()


@pytest.mark.unit
def test_an_existing_shared_page_is_not_overwritten(puzzle) -> None:
    target = shared_page(puzzle)
    target.parent.mkdir(parents=True)
    target.write_text("existing shared page", encoding="utf-8")

    puzzle._request_puzzle_page()  # noqa: SLF001

    assert target.read_text(encoding="utf-8") == "existing shared page"
    assert not puzzle.prose0_path.exists()


@pytest.mark.unit
def test_a_page_that_cannot_be_cleaned_publishes_nothing_and_keeps_the_staging_file(
    puzzle, stage_bad_page
) -> None:
    with pytest.raises(PageNotRecognisedError):
        puzzle._request_puzzle_page()  # noqa: SLF001

    stage_bad_page.assert_called_once()
    assert not shared_page(puzzle).exists()
    assert puzzle.prose0_path.is_file()


@pytest.mark.unit
def test_a_page_that_cannot_be_cleaned_is_not_used_as_prose(
    puzzle, stage_bad_page
) -> None:
    with pytest.raises(PageNotRecognisedError):
        puzzle._get_prose()  # noqa: SLF001

    assert stage_bad_page.call_count == 1  # the staged copy is never read back


@pytest.mark.unit
def test_a_solved_page_publishes_nothing(puzzle, fake_advent, account_a) -> None:
    fake_advent.set_state(account_a, **YEAR_ARGS, state="solved")

    puzzle._request_puzzle_page()  # noqa: SLF001

    assert not shared_page(puzzle).exists()
    assert not puzzle.prose0_path.exists()
    assert puzzle.prose2_path.is_file()


@pytest.mark.unit
def test_a_stale_staging_file_is_replaced_by_the_fresh_request(
    puzzle, pages, account_a
) -> None:
    puzzle.prose0_path.write_text("stale page of an earlier crash")

    puzzle._request_puzzle_page()  # noqa: SLF001

    assert shared_page(puzzle).read_text(encoding="utf-8") == clean_initial_page(
        html=pages.initial(account_a, **YEAR_ARGS), **YEAR_ARGS
    )
    assert not puzzle.prose0_path.exists()


@pytest.mark.unit
def test_the_raw_page_never_reaches_a_shared_path(
    puzzle, account_a, mocker, configured_data_dir: Path
) -> None:
    written: list[tuple[Path, str]] = []
    real = PrivatePath.write_text

    def spy(self, data, *args, **kwargs):
        written.append((Path(self), data))
        return real(self, data, *args, **kwargs)

    mocker.patch.object(PrivatePath, "write_text", spy)
    from aoc_framework.cache import puzzle as module  # noqa: PLC0415

    real_atomic = module.write_private_atomic

    def atomic_spy(*, path, text, **kwargs):
        written.append((path, text))
        return real_atomic(path=path, text=text, **kwargs)

    mocker.patch.object(module, "write_private_atomic", atomic_spy)

    puzzle._request_puzzle_page()  # noqa: SLF001

    shared = [
        text for path, text in written if configured_data_dir / "prose" in path.parents
    ]
    assert shared
    assert not any(account_a.display_name in text for text in shared)
    staged = [text for path, text in written if path == puzzle.prose0_path]
    assert staged  # the raw page was written, but only to the private staging path
