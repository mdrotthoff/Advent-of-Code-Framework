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
from framework.private_files import PrivatePath, ensure_private_dir
from framework.users._aocd import Puzzle, User

if TYPE_CHECKING:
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
