"""A per-account, per-year cached puzzle (FR-001, FR-013, FR-015).

:class:`CachedPuzzle` is an aocd ``Puzzle`` whose per-puzzle files live in the
account's year folder (``aoc-data/<account id>/<year>/``) instead of directly in the
account folder. It changes only *where* aocd looks and writes: the path attributes aocd
sets in its constructor are plain instance attributes (research R-01), so they are
reassigned after construction, to :class:`~framework.private_files.PrivatePath`
objects so that aocd's own ``write_text`` calls become all-or-nothing and owner-only
(R-06, R-08).

Build one through ``AocUser.puzzle(year=, day=)``, which also records the account and
primes aocd's token memo so no owner lookup request is made.
"""

import logging
from typing import TYPE_CHECKING

from framework.cache.errors import CacheDirectoryError
from framework.cache.pages import clean_initial_page, sanitise_solved_page
from framework.private_files import PrivatePath, ensure_private_dir
from framework.users._aocd import (
    AocdError,
    Example,
    Page,
    Puzzle,
    User,
    load_example_parser,
)

if TYPE_CHECKING:
    from collections.abc import Callable
    from pathlib import Path

    from framework.cache.layout import CacheLayout

log = logging.getLogger(__name__)

PRIVATE_FILE_ATTRIBUTES = (
    "input_data_path",
    "answer_a_path",
    "answer_b_path",
    "submit_results_path",
    "prose1_path",
    "prose2_path",
)


def _is_damaged(*, path: Path) -> bool:
    """Tell whether ``path`` is empty or not valid UTF-8 text."""
    try:
        data = path.read_bytes()
    except OSError:
        return False
    if not data:
        return True
    try:
        data.decode("utf-8")
    except UnicodeDecodeError:
        return True
    return False


class CachedPuzzle(Puzzle):
    """An aocd puzzle that caches its private files by account and year."""

    def __init__(self, *, year: int, day: int, user: User, layout: CacheLayout) -> None:
        """Validate the date, create the year folder and point aocd at the layout.

        Args:
            year: The puzzle year (2015 or later).
            day: The puzzle day (1 to 25).
            user: The aocd user; its token memo must already name the account.
            layout: The cache layout of this user's account.

        Raises:
            InvalidPuzzleDateError: If ``year`` or ``day`` is not a valid puzzle date.
            CacheDirectoryError: If the year folder cannot be created.
        """
        # for_puzzle validates the date, so an invalid one fails before any I/O.
        paths = layout.for_puzzle(year=year, day=day)
        self._paths = paths
        super().__init__(year, day, user=user)
        try:
            ensure_private_dir(path=paths.year_dir)
        except OSError as error:
            raise CacheDirectoryError(
                folder=paths.year_dir, reason=error.strerror or type(error).__name__
            ) from error
        self.input_data_path = PrivatePath(paths.input)
        self.answer_a_path = PrivatePath(paths.answer_a)
        self.answer_b_path = PrivatePath(paths.answer_b)
        self.submit_results_path = PrivatePath(paths.submit_result)
        self.prose0_path = PrivatePath(paths.initial_page_staging)
        self.prose1_path = PrivatePath(paths.solved_page_1)
        self.prose2_path = PrivatePath(paths.solved_page_2)
        self._discard_damaged_files()

    def _discard_damaged_files(self) -> None:
        """Remove this puzzle's private files that are empty or not UTF-8 text.

        aocd then treats them as missing and fetches them again. Only the file name is
        logged, never its contents.
        """
        for attribute in PRIVATE_FILE_ATTRIBUTES:
            path: Path = getattr(self, attribute)
            if path.is_file() and _is_damaged(path=path):
                log.warning("removing the damaged cache file %s", path.name)
                path.unlink()

    def _first_page(self) -> str | None:
        """Return the best page this account may use, or ``None`` if there is none.

        Only this account's own year folder and the shared folder are read; another
        account's folder is never opened. Pages of the account's own solved states are
        sanitised (their answer paragraphs removed), the shared initial page is already
        clean, and a page still staged from a request is cleaned before it is returned.
        """
        year, day = self.year, self.day
        sanitise: Callable[..., str] = sanitise_solved_page
        for path, convert in (
            (self.prose2_path, sanitise),
            (self.prose1_path, sanitise),
            (self._paths.shared_initial_page, None),
            (self.prose0_path, clean_initial_page),
        ):
            if path.is_file():
                log.debug("_get_prose cache hit %s", path.name)
                text = path.read_text(encoding="utf-8")
                return (
                    text if convert is None else convert(html=text, year=year, day=day)
                )
        return None

    def _get_prose(self, force_precheck: bool = False) -> str:  # noqa: ARG002, FBT001, FBT002
        """Return the puzzle prose without ever reading another account's files.

        aocd's version searches every account's folder for solved pages and, with
        ``force_precheck``, asks the site whenever nothing is found; here the lookup
        order is this account's part-two page, its part-one page, the shared initial
        page, then a staged copy, and the site is asked only when none exists.

        Args:
            force_precheck: Accepted for compatibility with aocd and ignored.

        Returns:
            The puzzle page, with no account-specific content.

        Raises:
            PageNotRecognisedError: If a cached page cannot be read as this puzzle.
            AocdError: If no page could be found even after asking the site.
        """
        page = self._first_page()
        if page is None:
            log.debug("_get_prose cache miss year=%d day=%02d", self.year, self.day)
            self._request_puzzle_page()
            page = self._first_page()
        if page is None:
            msg = f"Could not get prose for {self.year}/{self.day:02d}"
            raise AocdError(msg)
        return page

    def _get_examples(self, parser_name: str = "reference") -> list[Example]:
        """Extract the examples from the puzzle prose, giving the parser no real input.

        aocd would hand every account's real input to a parser that asks for them; this
        replacement passes an empty list. Like aocd, any failure gives an empty list and
        a warning, here naming only the kind of error, never page text.

        Args:
            parser_name: The example parser plugin to use.

        Returns:
            The examples found, possibly none.
        """
        try:
            page = Page.from_raw(self._get_prose(force_precheck=True))
            return list(load_example_parser(name=parser_name)(page, []))
        except Exception as error:  # noqa: BLE001  # a parser may fail in any way
            log.warning(
                "unable to find example data for %d/%02d (%s)",
                self.year,
                self.day,
                type(error).__name__,
            )
            return []
