"""Unit tests: publishing the cleaned initial page to the shared folder (FR-004)."""

from __future__ import annotations

# Standard libraries
from pathlib import Path
from typing import TYPE_CHECKING

# Third-party packages
import pytest

# Local application
from aoc_framework.cache import puzzle as puzzle_module
from aoc_framework.cache.errors import PageNotRecognisedError
from aoc_framework.cache.pages import clean_initial_page
from aoc_framework.private_files import PrivatePath
from aoc_framework.users._aocd import Puzzle

if TYPE_CHECKING:
    from collections.abc import Callable
    from unittest.mock import MagicMock

    from pytest_mock import MockerFixture

    from aoc_framework.cache import CachedPuzzle
    from aoc_framework.users.models import AocUser
    from tests.support.fake_site import FakeAccount, FakeAdvent, PageBuilders

YEAR = 2016
DAY = 6
YEAR_ARGS = {"year": YEAR, "day": DAY}


@pytest.fixture
def puzzle(make_user: Callable[..., AocUser], account_a: FakeAccount) -> CachedPuzzle:
    """Return account A's puzzle for the test date, over the fake site."""
    return make_user(account_a).puzzle(**YEAR_ARGS)  # pyrefly: ignore[bad-return]  # puzzle() is typed as aocd's Puzzle; the object is the cached subclass


def shared_page(puzzle: CachedPuzzle) -> Path:
    """Return the shared initial page path of the puzzle."""
    return puzzle._paths.shared_initial_page


@pytest.fixture
def stage_bad_page(mocker: MockerFixture) -> MagicMock:
    """Make aocd's request stage a page that cannot be cleaned."""

    def stage(self: Puzzle) -> None:
        self.prose0_path.write_text("<html><body>RAW-SECRET</body></html>")

    return mocker.patch.object(
        Puzzle, "_request_puzzle_page", autospec=True, side_effect=stage
    )


@pytest.mark.unit
def test_a_fetch_publishes_the_cleaned_page_and_leaves_no_staging_file(
    puzzle: CachedPuzzle,
    pages: PageBuilders,
    account_a: FakeAccount,
    assert_valid_html: Callable[[str], None],
) -> None:
    """Show that a fetch publishes the cleaned page and leaves no staging file."""
    # Act
    puzzle._request_puzzle_page()

    # Assert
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
def test_an_existing_shared_page_is_not_overwritten(puzzle: CachedPuzzle) -> None:
    """Show that an existing shared page is not overwritten."""
    # Arrange
    target = shared_page(puzzle)
    target.parent.mkdir(parents=True)
    target.write_text("existing shared page", encoding="utf-8")

    # Act
    puzzle._request_puzzle_page()

    # Assert
    assert target.read_text(encoding="utf-8") == "existing shared page"
    assert not puzzle.prose0_path.exists()


@pytest.mark.unit
def test_a_page_that_cannot_be_cleaned_publishes_nothing_and_keeps_the_staging_file(
    puzzle: CachedPuzzle, stage_bad_page: MagicMock
) -> None:
    """Show that an uncleanable page publishes nothing and keeps the staging file."""
    # Act / Assert
    with pytest.raises(PageNotRecognisedError):
        puzzle._request_puzzle_page()

    stage_bad_page.assert_called_once()
    assert not shared_page(puzzle).exists()
    assert puzzle.prose0_path.is_file()


@pytest.mark.unit
def test_a_page_that_cannot_be_cleaned_is_not_used_as_prose(
    puzzle: CachedPuzzle, stage_bad_page: MagicMock
) -> None:
    """Show that a page that cannot be cleaned is not used as prose."""
    # Act / Assert
    with pytest.raises(PageNotRecognisedError):
        puzzle._get_prose()

    assert stage_bad_page.call_count == 1  # the staged copy is never read back


@pytest.mark.unit
def test_a_solved_page_publishes_nothing(
    puzzle: CachedPuzzle, fake_advent: FakeAdvent, account_a: FakeAccount
) -> None:
    """Show that a solved page publishes nothing."""
    # Arrange
    fake_advent.set_state(account_a, **YEAR_ARGS, state="solved")

    # Act
    puzzle._request_puzzle_page()

    # Assert
    assert not shared_page(puzzle).exists()
    assert not puzzle.prose0_path.exists()
    assert puzzle.prose2_path.is_file()


@pytest.mark.unit
def test_a_stale_staging_file_is_replaced_by_the_fresh_request(
    puzzle: CachedPuzzle, pages: PageBuilders, account_a: FakeAccount
) -> None:
    """Show that a stale staging file is replaced by the fresh request."""
    # Arrange
    puzzle.prose0_path.write_text("stale page of an earlier crash")

    # Act
    puzzle._request_puzzle_page()

    # Assert
    assert shared_page(puzzle).read_text(encoding="utf-8") == clean_initial_page(
        html=pages.initial(account_a, **YEAR_ARGS), **YEAR_ARGS
    )
    assert not puzzle.prose0_path.exists()


@pytest.mark.unit
def test_the_raw_page_never_reaches_a_shared_path(
    puzzle: CachedPuzzle,
    account_a: FakeAccount,
    mocker: MockerFixture,
    configured_data_dir: Path,
) -> None:
    """Show that the raw page never reaches a shared path."""
    # Arrange
    written: list[tuple[Path, str]] = []
    real = PrivatePath.write_text

    def spy(self: PrivatePath, data: str, *args: object, **kwargs: object) -> int:
        written.append((Path(self), data))
        return real(self, data, *args, **kwargs)  # pyrefly: ignore[bad-argument-type]  # the spy passes its arguments through untyped

    mocker.patch.object(PrivatePath, "write_text", spy)
    from aoc_framework.cache import puzzle as module  # noqa: PLC0415  # imported when the test runs

    real_atomic = module.write_private_atomic

    def atomic_spy(*, path: Path, text: str, **kwargs: object) -> int:
        written.append((path, text))
        return real_atomic(path=path, text=text, **kwargs)  # pyrefly: ignore[bad-argument-type]  # the spy passes its keyword arguments through untyped

    mocker.patch.object(module, "write_private_atomic", atomic_spy)

    # Act
    puzzle._request_puzzle_page()

    # Assert
    shared = [
        text for path, text in written if configured_data_dir / "prose" in path.parents
    ]
    assert shared
    assert not any(account_a.display_name in text for text in shared)
    staged = [text for path, text in written if path == puzzle.prose0_path]
    assert staged  # the raw page was written, but only to the private staging path


@pytest.mark.unit
def test_a_failed_shared_write_raises_and_keeps_the_staging_file(
    puzzle: CachedPuzzle, mocker: MockerFixture
) -> None:
    """Show that a failed write of the shared page reaches the caller."""
    # Arrange
    mocker.patch.object(
        puzzle_module, "write_private_atomic", side_effect=OSError("disk full")
    )

    # Act / Assert
    with pytest.raises(OSError, match="disk full"):
        puzzle._request_puzzle_page()

    assert not shared_page(puzzle).exists()
    assert puzzle.prose0_path.is_file()
