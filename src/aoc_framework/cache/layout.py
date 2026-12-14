"""Where every cached file lives (see ``contracts/layout.md``).

Pure functions and values: nothing here reads, creates, or resolves a path. Each
account's private files sit in ``<root>/<account id>/<year>/`` under the names aocd
uses; the only shared files are the cleaned initial page in ``<root>/prose/<year>/``
and the example data in ``<root>/examples/<year>/``. The account id is digits only and
the year and day are validated, so no path can leave the root.
"""

# Standard libraries
from dataclasses import dataclass
from pathlib import Path

# Third-party packages
# None
# Local application
from aoc_framework.cache.errors import InvalidAccountIdError, InvalidPuzzleDateError
from aoc_framework.users.store import ACCOUNT_ID_PATTERN

MIN_YEAR = 2015
FIRST_DAY = 1
LAST_DAY = 25
PROSE_FOLDER = "prose"
EXAMPLES_FOLDER = "examples"


def validate_puzzle_date(year: object, day: object) -> tuple[int, int]:
    """Check a puzzle's year and day, the year first.

    Args:
        year: The candidate year.
        day: The candidate day.

    Returns:
        The year and day as integers.

    Raises:
        InvalidPuzzleDateError: If the year is not an integer of 2015 or later, or the
            day is not an integer from 1 to 25 (a bool is neither).
    """
    # A bool is an int in Python: True and False are below 2015, so the year range
    # already rejects them; the day range does not, so the day checks for a bool.
    if not isinstance(year, int) or year < MIN_YEAR:
        raise InvalidPuzzleDateError(field="year", value=year)
    if (
        isinstance(day, bool)
        or not isinstance(day, int)
        or not FIRST_DAY <= day <= LAST_DAY
    ):
        raise InvalidPuzzleDateError(field="day", value=day)
    return year, day


def _stem(year: int, day: int) -> str:
    """Return the ``<year>_<DD>`` prefix of a puzzle's file names."""
    return f"{year}_{day:02d}"


def shared_initial_page_path(root: Path, year: int, day: int) -> Path:
    """Return where the shared (cleaned) initial page of a puzzle is kept.

    Args:
        root: The ``aoc-data`` folder.
        year: The puzzle year.
        day: The puzzle day.

    Returns:
        ``<root>/prose/<year>/<year>_<DD>_prose.0.html``.
    """
    year, day = validate_puzzle_date(year=year, day=day)
    return root / PROSE_FOLDER / str(year) / f"{_stem(year=year, day=day)}_prose.0.html"


def shared_examples_path(root: Path, year: int, day: int) -> Path:
    """Return where the shared example data of a puzzle is kept.

    Args:
        root: The ``aoc-data`` folder.
        year: The puzzle year.
        day: The puzzle day.

    Returns:
        ``<root>/examples/<year>/<year>_<DD>_examples.json``.
    """
    year, day = validate_puzzle_date(year=year, day=day)
    return (
        root
        / EXAMPLES_FOLDER
        / str(year)
        / f"{_stem(year=year, day=day)}_examples.json"
    )


@dataclass(frozen=True)
class PuzzlePaths:
    """Every path the cache uses for one puzzle of one account.

    Attributes:
        year_dir: The folder of the puzzle year.
        input: The puzzle input.
        answer_a: The remembered answer to part one.
        answer_b: The remembered answer to part two.
        submit_result: The remembered submission results.
        solved_page_1: The page after part one is solved.
        solved_page_2: The page after part two is solved.
        initial_page_staging: Where the initial page is staged before it is shared.
        shared_initial_page: The cleaned initial page shared by all accounts.
        shared_examples: The example data shared by all accounts.
    """

    year_dir: Path
    input: Path
    answer_a: Path
    answer_b: Path
    submit_result: Path
    solved_page_1: Path
    solved_page_2: Path
    initial_page_staging: Path
    shared_initial_page: Path
    shared_examples: Path


@dataclass(frozen=True)
class CacheLayout:
    """The cache layout of one account under one ``aoc-data`` folder.

    Attributes:
        root: The ``aoc-data`` folder (never read or created here).
        account_id: The Advent of Code account id; digits only.
    """

    root: Path
    account_id: str

    # Initialization
    def __post_init__(self) -> None:
        """Reject an account id that is not ASCII digits only.

        Raises:
            InvalidAccountIdError: If the account id could climb out of the root or is
                otherwise not an account id.
        """
        if not ACCOUNT_ID_PATTERN.fullmatch(self.account_id):
            raise InvalidAccountIdError(account_id=self.account_id)

    # Public methods
    def for_puzzle(self, year: int, day: int) -> PuzzlePaths:
        """Return the paths of one puzzle (nothing is created).

        Args:
            year: The puzzle year, 2015 or later.
            day: The puzzle day, 1 to 25.

        Returns:
            The private and shared paths of the puzzle.

        Raises:
            InvalidPuzzleDateError: If the year or day is invalid.
        """
        year, day = validate_puzzle_date(year=year, day=day)
        folder = self.root / self.account_id / str(year)
        stem = _stem(year=year, day=day)
        return PuzzlePaths(
            year_dir=folder,
            input=folder / f"{stem}_input.txt",
            answer_a=folder / f"{stem}a_answer.txt",
            answer_b=folder / f"{stem}b_answer.txt",
            submit_result=folder / f"{stem}_post.json",
            solved_page_1=folder / f"{stem}_prose.1.html",
            solved_page_2=folder / f"{stem}_prose.2.html",
            initial_page_staging=folder / f"{stem}_prose.0.html",
            shared_initial_page=shared_initial_page_path(
                root=self.root, year=year, day=day
            ),
            shared_examples=shared_examples_path(root=self.root, year=year, day=day),
        )
