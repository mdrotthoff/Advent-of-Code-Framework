"""A per-account, per-year cached puzzle (FR-001, FR-013, FR-015).

:class:`CachedPuzzle` is an aocd ``Puzzle`` whose per-puzzle files live in the
account's year folder (``aoc-data/<account id>/<year>/``) instead of directly in the
account folder. It changes only *where* aocd looks and writes: the path attributes aocd
sets in its constructor are plain instance attributes (research R-01), so they are
reassigned after construction, to :class:`~aoc_framework.private_files.PrivatePath`
objects so that aocd's own ``write_text`` calls become all-or-nothing and owner-only
(R-06, R-08).

Build one through ``AocUser.puzzle(year=, day=)``, which also records the account and
primes aocd's token memo so no owner lookup request is made.
"""

from __future__ import annotations

# Standard libraries
import datetime as dt
import logging
import time
from collections.abc import (
    Callable,  # noqa: TC003  # a public annotation names it
)
from dataclasses import replace
from datetime import timedelta
from functools import cached_property
from typing import TYPE_CHECKING

# Third-party packages
import urllib3

# Local application
from aoc_framework.cache.errors import CacheDirectoryError, InitialPageUnavailableError
from aoc_framework.cache.examples import (
    PARTS,
    empty_examples,
    from_examples,
    merge_parts,
    read_shared_examples,
    replace_parts,
    to_examples,
    write_shared_examples,
)
from aoc_framework.cache.layout import (
    CacheLayout,  # noqa: TC001  # a public annotation names it
)
from aoc_framework.cache.pages import clean_initial_page, sanitise_solved_page
from aoc_framework.private_files import (
    ensure_private_tree,
    private_path,
    write_private_atomic,
)
from aoc_framework.site.errors import (
    PuzzleNotUnlockedError,
    SubmissionRequestError,
    SubmissionTooSoonError,
)
from aoc_framework.site.settings import current_settings, wait_limit_for
from aoc_framework.site.submission import (
    JUDGED,
    TOO_SOON,
    Part,
    SubmitKind,
    SubmitResult,
    classify_reply,
    decide_from_memory,
    normalise_part,
    normalise_value,
    parse_wait,
    plan_wait,
    refuse_part_one_repeat,
)
from aoc_framework.site.unlock import (
    is_unlocked,
    require_unlocked,
    time_until_unlock,
)
from aoc_framework.users import paths as paths_module
from aoc_framework.users._aocd import (
    AOC_TZ,
    AocdError,
    DeadTokenError,
    Example,
    Page,
    Puzzle,
    User,
    get_soup,
    http,
    load_example_parser,
)
from aoc_framework.users.store import LOCK_FILENAME, LockSettings, exclusive_lock

if TYPE_CHECKING:
    from pathlib import Path


logger = logging.getLogger(__name__)

# Tests replace this to use a fake sleeper instead of really waiting for the lock.
LOCK_SETTINGS = LockSettings()
FINAL_DAY_DONE = "done"
HTTP_OK = 200
FIRST_SHORT_YEAR = 2025
LAST_DAY_STARS = 24
LAST_DAY_STARS_BEFORE_2025 = 50

PRIVATE_FILE_ATTRIBUTES = (
    "input_data_path",
    "answer_a_path",
    "answer_b_path",
    "submit_results_path",
    "prose1_path",
    "prose2_path",
)


def _is_damaged(path: Path) -> bool:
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

    # Initialization
    def __init__(
        self,
        year: int,
        day: int,
        user: User,
        layout: CacheLayout,
        name: str | None = None,
    ) -> None:
        """Validate the date, create the folders and point aocd at the layout.

        The account folder and the year folder are made owner-only; an existing one
        that is looser is tightened (the data folder itself is left as it is).

        Args:
            year: The puzzle year (2015 or later).
            day: The puzzle day (1 to 25).
            user: The aocd user; its token memo must already name the account.
            layout: The cache layout of this user's account.
            name: The user's local name, used to find the account's wait limit.

        Raises:
            InvalidPuzzleDateError: If ``year`` or ``day`` is not a valid puzzle date.
            CacheDirectoryError: If the account or year folder cannot be created.
        """
        # Establish the data folder first, so aocd's own default folder is never used.
        paths_module.data_dir()
        # for_puzzle validates the date, so an invalid one fails before any I/O.
        paths = layout.for_puzzle(year=year, day=day)
        self._paths = paths
        self._layout = layout
        self._name = name
        super().__init__(year, day, user=user)
        try:
            ensure_private_tree(root=layout.root, path=paths.year_dir)
        except OSError as error:
            raise CacheDirectoryError(
                folder=paths.year_dir, reason=error.strerror or type(error).__name__
            ) from error
        self.input_data_path = private_path(path=paths.input)
        self.answer_a_path = private_path(path=paths.answer_a)
        self.answer_b_path = private_path(path=paths.answer_b)
        self.submit_results_path = private_path(path=paths.submit_result)
        self.prose0_path = private_path(path=paths.initial_page_staging)
        self.prose1_path = private_path(path=paths.solved_page_1)
        self.prose2_path = private_path(path=paths.solved_page_2)
        self._discard_damaged_files()

    # Public methods
    def is_unlocked(self) -> bool:
        """Tell whether this puzzle has opened.

        Returns:
            ``True`` from the opening instant on.
        """
        return is_unlocked(year=self.year, day=self.day)

    def refresh_examples(self, parser_name: str = "reference") -> list[Example]:
        """Fetch the account's current page and replace the example parts it supplies.

        One authenticated request is made first, so a part solved on the website is
        saved as the account's solved page and its examples are picked up. Parts the
        page does not supply stay as stored. A failed request raises and leaves the
        stored data as it was; a parser that fails or finds nothing also leaves it.

        Args:
            parser_name: The example parser plugin to use.

        Returns:
            The examples now stored, possibly none.

        Raises:
            PuzzleNotUnlockedError: If the puzzle has not opened (no request is made).
            PageNotRecognisedError: If the fetched initial page cannot be cleaned.
            AocdError: If the page could not be fetched (aocd's own error).
        """
        self._request_puzzle_page()
        path = self._paths.shared_examples
        stored = read_shared_examples(path=path) or empty_examples()
        extracted = from_examples(
            examples=self._extract_examples(parser_name=parser_name)
        )
        replaced = replace_parts(stored=stored, extracted=extracted)
        if replaced != stored:
            write_shared_examples(root=self._layout.root, path=path, data=replaced)
        return to_examples(data=replaced)

    def refresh_initial_page(self) -> None:
        """Fetch the initial page again and replace the shared copy with it.

        The old shared page is replaced only after the new one was fetched and cleaned.

        Raises:
            PuzzleNotUnlockedError: If the puzzle has not opened (no request is made).
            InitialPageUnavailableError: If this account has already solved part one,
                so the site shows a solved page; the shared page is left as it was.
            PageNotRecognisedError: If the fetched page cannot be cleaned.
            AocdError: If the page could not be fetched (aocd's own error).
        """
        self._require_unlocked()
        self.prose0_path.unlink(missing_ok=True)
        super()._request_puzzle_page()
        if not self._publish_initial_page(replace=True):
            raise InitialPageUnavailableError(year=self.year, day=self.day)

    def submit_answer(
        self,
        part: object,
        value: object,
        sleep: Callable[[float], None] | None = None,
    ) -> SubmitResult:
        """Submit an answer and return what came of it, without printing anything.

        The order is: refuse a non-answer, a bad part, or a part-two repeat of part
        one; refuse a puzzle that has not opened; decide from the local memory when it
        can (no request); post through the gate; classify the reply; record judged
        replies; save a correct answer; on the last day of a year, after a correct part
        one, finish the second star when exactly one is missing. No web browser is
        opened and neither the answer nor the token is logged.

        Args:
            part: ``"a"``, ``"b"``, ``1`` or ``2`` (``A`` and ``B`` also work).
            value: The answer; numbers are turned into text.
            sleep: The waiting function for a too-soon reply (``time.sleep`` by
                default, looked up when it is used).

        Returns:
            The typed result.

        Raises:
            SubmissionRejectedError: For a non-answer, a bad part, or a part-two answer
                equal to the part-one answer.
            PuzzleNotUnlockedError: If the puzzle has not opened.
            SubmissionTooSoonError: If the site asks for a wait that, with the waits
                already done in this call, would pass the account's wait limit.
            SubmissionRequestError: If the request failed or the site answered with an
                error status.
            DeadTokenError: If the token is dead.
        """
        which = normalise_part(part=part)
        text = normalise_value(value=value)
        part_one = self._recorded_answer(part="a")
        refuse_part_one_repeat(part=which, value=text, part_one_answer=part_one)
        self._require_unlocked()
        known = self._recorded_answer(part=which)
        decision = decide_from_memory(
            part=which, value=text, results=self.submit_results, known_answer=known
        )
        if decision is not None:
            return decision
        result = self._judge(
            part=which,
            value=text,
            part_one_known=part_one is not None,
            sleeper=sleep or time.sleep,
        )
        logger.info(
            "submitted %d/%02d part %s: %s",
            self.year,
            self.day,
            which,
            result.kind.value,
        )
        if result.kind is SubmitKind.CORRECT and which == "a" and self._is_final_day:
            return self._with_last_day_stars(result=result, sleep=sleep)
        return result

    def time_until_unlock(self) -> timedelta:
        """Return how long is left until this puzzle opens (zero once it has).

        Returns:
            The time left until midnight New York time of the puzzle's December day.
        """
        return time_until_unlock(year=self.year, day=self.day)

    # Properties
    @cached_property
    def input_data(self) -> str:
        """This puzzle's input, from the cache or, if absent, from the site.

        The site is only asked once the puzzle has opened; a cached input is returned
        whatever the clock says.

        Returns:
            The input text.

        Raises:
            PuzzleNotUnlockedError: If the input is not cached and the puzzle has not
                opened yet (no request is made).
        """
        if not self.input_data_path.exists():
            self._require_unlocked()
        return Puzzle.input_data.func(self)

    @property
    def user_name(self) -> str | None:
        """The user's local name, or ``None`` when the puzzle was built without one."""
        return self._name

    # Private methods
    def _discard_damaged_files(self) -> None:
        """Remove this puzzle's private files that are empty or not UTF-8 text.

        aocd then treats them as missing and fetches them again. Only the file name is
        logged, never its contents.
        """
        for attribute in PRIVATE_FILE_ATTRIBUTES:
            path: Path = getattr(self, attribute)
            if path.is_file() and _is_damaged(path=path):
                logger.warning("removing the damaged cache file %s", path.name)
                path.unlink()

    def _extract_examples(self, parser_name: str) -> list[Example]:
        """Run the example parser on the puzzle prose, giving it no real input.

        Any failure gives an empty list and a warning naming only the kind of error,
        except that a puzzle which has not opened raises (the caller should learn the
        time left, not receive an empty list).

        Raises:
            PuzzleNotUnlockedError: If the page is not cached and the puzzle has not
                opened yet (no request is made).
        """
        try:
            page = Page.from_raw(self._get_prose(force_precheck=True))
            return list(load_example_parser(name=parser_name)(page, []))
        except PuzzleNotUnlockedError:
            raise
        except Exception as error:  # noqa: BLE001  # a parser may fail in any way
            logger.warning(
                "unable to find example data for %d/%02d (%s)",
                self.year,
                self.day,
                type(error).__name__,
            )
            return []

    def _first_page(self) -> str | None:
        """Return the best page this account may use, or ``None`` if there is none.

        Only this account's own year folder and the shared folder are read; another
        account's folder is never opened. Pages of the account's own solved states are
        sanitised (their answer paragraphs removed) and the shared initial page is
        already clean. The private staging file is never read: a page that could not be
        cleaned cannot be used.
        """
        year, day = self.year, self.day
        sanitise: Callable[..., str] = sanitise_solved_page
        for path, convert in (
            (self.prose2_path, sanitise),
            (self.prose1_path, sanitise),
            (self._paths.shared_initial_page, None),
        ):
            if path.is_file():
                logger.debug("_get_prose cache hit %s", path.name)
                text = path.read_text(encoding="utf-8")
                return (
                    text if convert is None else convert(html=text, year=year, day=day)
                )
        return None

    def _get_examples(self, parser_name: str = "reference") -> list[Example]:
        """Return the shared example data, extracting only the parts not stored yet.

        The shared file is read first; when both parts are stored no page is read and no
        parser runs. Otherwise the parser runs once on the sanitised page with no real
        input, parts not stored yet are added, and the file is rewritten only if that
        changed it. A stored part is never replaced here (see ``refresh_examples``).
        With part one stored, the parser runs again only for an account that holds a
        solved page of its own.

        Args:
            parser_name: The example parser plugin to use.

        Returns:
            The examples, possibly none.
        """
        path = self._paths.shared_examples
        stored = read_shared_examples(path=path) or empty_examples()
        if all(part in stored["parts"] for part in PARTS):
            return to_examples(data=stored)
        # Part one is stored and part two is not: only a page that has part two can
        # add it, and that is the account's own solved page. Without one there is
        # nothing to learn, so neither the parser nor the site is touched.
        if "a" in stored["parts"] and not (
            self.prose1_path.is_file() or self.prose2_path.is_file()
        ):
            return to_examples(data=stored)
        extracted = from_examples(
            examples=self._extract_examples(parser_name=parser_name)
        )
        merged = merge_parts(stored=stored, extracted=extracted)
        if merged != stored:
            write_shared_examples(root=self._layout.root, path=path, data=merged)
        return to_examples(data=merged)

    def _get_prose(
        self,
        force_precheck: bool = False,  # noqa: ARG002  # aocd's signature, ignored
    ) -> str:
        """Return the puzzle prose without ever reading another account's files.

        aocd's version searches every account's folder for solved pages and, with
        ``force_precheck``, asks the site whenever nothing is found; here the lookup
        order is this account's part-two page, its part-one page, then the shared
        initial page, and the site is asked only when none exists.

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
            logger.debug("_get_prose cache miss year=%d day=%02d", self.year, self.day)
            self._request_puzzle_page()
            page = self._first_page()
        if page is None:
            msg = f"Could not get prose for {self.year}/{self.day:02d}"
            raise AocdError(msg)
        return page

    def _judge(
        self,
        part: Part,
        value: str,
        part_one_known: bool,
        sleeper: Callable[[float], None],
    ) -> SubmitResult:
        """Post an answer, wait out "too soon" replies within the limit, and judge.

        Raises:
            SubmissionTooSoonError: If a "too soon" wait is beyond the limit.
        """
        waited = 0.0
        limit: float | None = None
        while True:
            message = self._post_answer(part=part, value=value)
            reply = classify_reply(
                message=message, part=part, part_one_known=part_one_known
            )
            wait = parse_wait(message=message) if reply == TOO_SOON else None
            if reply != TOO_SOON or wait is None:
                break
            if limit is None:  # the settings are read only when a wait is needed
                limit = self._wait_limit()
            pause = plan_wait(wait=wait, waited=waited, limit=limit)
            if pause is None:
                raise SubmissionTooSoonError(remaining=float(wait), limit=limit)
            logger.info(
                "waiting %g seconds before submitting %d/%02d part %s again",
                pause,
                self.year,
                self.day,
                part,
            )
            sleeper(pause)
            waited += pause
        kind = SubmitKind.UNRECOGNISED if reply == TOO_SOON else SubmitKind(value=reply)
        if kind in JUDGED:
            self._record_judgement(part=part, value=value, message=message, kind=kind)
        return SubmitResult(kind=kind, part=part, message=message)

    def _post_answer(self, part: Part, value: str) -> str:
        """Post an answer through the gate and return the text of the reply.

        Raises:
            SubmissionRequestError: If the connection failed or the site answered with
                an error status (nothing is recorded).
            DeadTokenError: If the site shows its log-in page (the token is dead).
        """
        fields = {"level": "1" if part == "a" else "2", "answer": value}
        try:
            response = http.post(self.submit_url, token=self.user.token, fields=fields)
        except urllib3.exceptions.HTTPError as error:
            raise SubmissionRequestError(
                status=None, reason=type(error).__name__
            ) from None
        if response.status != HTTP_OK:
            raise SubmissionRequestError(status=response.status)
        soup = get_soup(response.data)  # cached by aocd: read it, never change it
        if soup(string="[Log In]"):
            message = f"the auth token ...{self.user.token[-4:]} is dead"
            raise DeadTokenError(message)
        article = soup.article
        return article.text if article is not None else ""

    def _publish_initial_page(self, replace: bool) -> bool:
        """Clean the staged initial page, share it, and delete the staging file.

        Args:
            replace: Replace an existing shared page (explicit refresh) instead of
                keeping it.

        Returns:
            Whether a staged page was found; ``False`` means the fetched page was not
            in the initial state and nothing was published.

        Raises:
            PageNotRecognisedError: If the staged page cannot be cleaned. Nothing is
                published and the staging file is left in place.
        """
        if not self.prose0_path.is_file():
            return False
        cleaned = clean_initial_page(
            html=self.prose0_path.read_text(encoding="utf-8"),
            year=self.year,
            day=self.day,
        )
        shared = self._paths.shared_initial_page
        if replace or not shared.exists():
            ensure_private_tree(root=self._layout.root, path=shared.parent)
            write_private_atomic(path=shared, text=cleaned)
        self.prose0_path.unlink()
        return True

    def _record_judgement(
        self, part: Part, value: str, message: str, kind: SubmitKind
    ) -> None:
        """Record a judged reply and, if it was right, the answer, under one lock.

        The memory is read, extended, and written all at once, and the answer file is
        written through the private atomic writer; aocd's own saver is not used for the
        answer because it logs it.
        """
        when = dt.datetime.now(tz=AOC_TZ).isoformat(sep=" ")
        lock = self._layout.root / LOCK_FILENAME
        with exclusive_lock(path=lock, settings=LOCK_SETTINGS):
            self._save_submit_result(value=value, part=part, message=message, when=when)
            # as aocd: the last part of the last day has no answer to keep
            keeps_answer = not (self._is_final_day and part == "b")
            if kind is SubmitKind.CORRECT and keeps_answer:
                path = self.answer_a_path if part == "a" else self.answer_b_path
                path.write_text(value.strip(), encoding="utf-8")

    def _recorded_answer(self, part: Part) -> str | None:
        """Return the part's recorded correct answer (from its file only), if any."""
        path = self.answer_a_path if part == "a" else self.answer_b_path
        return path.read_text(encoding="utf-8").strip() if path.is_file() else None

    def _request_puzzle_page(self) -> None:
        """Fetch the page as aocd does, then publish the cleaned initial page.

        aocd writes the raw initial page to the private staging file. It is cleaned and
        written to the shared folder only if no shared copy exists, and the staging file
        is then deleted, so the raw page (with the account's display name) never exists
        outside the account's own folder for longer than the request. A page that cannot
        be cleaned publishes nothing and leaves the staging file in place. A solved page
        is not staged, so nothing is published for it.

        Raises:
            PuzzleNotUnlockedError: If the puzzle has not opened (no request is made).
            PageNotRecognisedError: If the fetched initial page cannot be cleaned.
        """
        self._require_unlocked()
        self.prose0_path.unlink(missing_ok=True)  # a leftover of an earlier crash
        super()._request_puzzle_page()
        self._publish_initial_page(replace=False)

    def _require_unlocked(self) -> None:
        """Fail, before any request, if this puzzle has not opened yet.

        Raises:
            PuzzleNotUnlockedError: If the puzzle has not opened; it names the puzzle
                and the time left.
        """
        require_unlocked(year=self.year, day=self.day)

    def _wait_limit(self) -> float:
        """Return the most this puzzle's account lets one call wait (FR-012)."""
        if self._name is None:
            return current_settings().default_wait_limit
        return wait_limit_for(name=self._name)

    def _with_last_day_stars(
        self, result: SubmitResult, sleep: Callable[[float], None] | None
    ) -> SubmitResult:
        """After a correct part one on the last day, finish or report the stars."""
        max_stars = (
            LAST_DAY_STARS_BEFORE_2025
            if self.year < FIRST_SHORT_YEAR
            else LAST_DAY_STARS
        )
        stats = self.user.get_stats(self.year)  # through the gate like any request
        stars = sum(len(parts) for parts in stats.values())
        if stars == max_stars - 1:
            second = self.submit_answer(part="b", value=FINAL_DAY_DONE, sleep=sleep)
            return replace(result, second_star=second)
        missing = max_stars - 1 - stars
        return replace(result, stars_missing=missing) if missing > 0 else result
