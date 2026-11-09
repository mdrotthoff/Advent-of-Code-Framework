"""Errors raised by the page cache (see ``contracts/python-api.md``).

Every error derives from :class:`CacheError`, which is a
:class:`~framework.users.errors.UserError`, so the keyword arguments each error was
built with are kept and the errors survive pickling. Messages state the cause and the
fix, quote no page text, and never show a token: an account id (which a caller could
mix up with a token) is shortened before it is shown.
"""

from typing import TYPE_CHECKING

from framework.users.errors import UserError

if TYPE_CHECKING:
    from pathlib import Path

MAX_SHOWN = 24
YEAR_RULE = "a year is an integer of 2015 or later (a bool is not accepted)"
DAY_RULE = "a day is an integer from 1 to 25 (a bool is not accepted)"


def _shorten(text: str) -> str:
    """Cut ``text`` to a few characters so a long value is never shown in full."""
    return text if len(text) <= MAX_SHOWN else text[:MAX_SHOWN] + "..."


class CacheError(UserError):
    """Base class for all page-cache errors."""


class InvalidPuzzleDateError(CacheError):
    """A year or day is outside the range Advent of Code uses."""

    def __init__(self, *, field: str, value: object) -> None:
        """Name the field, the rejected value, and the rule.

        Args:
            field: ``"year"`` or ``"day"``.
            value: The rejected value (shown shortened).
        """
        rule = YEAR_RULE if field == "year" else DAY_RULE
        super().__init__(
            f"Invalid {field} {_shorten(repr(value))}: {rule}. "
            f"Pass an integer {field} in that range.",
            details={"field": field, "value": value},
        )


class InvalidAccountIdError(CacheError):
    """An account id is not made of ASCII digits only."""

    def __init__(self, *, account_id: str) -> None:
        """Show the (shortened) id and the rule.

        Args:
            account_id: The rejected id.
        """
        super().__init__(
            f"Invalid account id {_shorten(account_id)!r}: an account id is digits "
            "only. Use the account id that list_users shows for the user.",
            details={"account_id": account_id},
        )


class CacheDirectoryError(CacheError):
    """A cache folder could not be created."""

    def __init__(self, *, folder: str | Path, reason: str) -> None:
        """Name the folder and the operating-system reason.

        Args:
            folder: The folder that could not be created.
            reason: The operating system's explanation.
        """
        folder = str(folder)
        super().__init__(
            f"Cannot create the cache folder {folder}: {reason}; nothing was changed. "
            "Check that its parent folder is writable and that the disk has space, "
            "then try again.",
            details={"folder": folder, "reason": reason},
        )


class PageNotRecognisedError(CacheError):
    """A puzzle page has no readable title or puzzle text."""

    def __init__(self, *, year: int, day: int) -> None:
        """Name the puzzle; the page text is never quoted.

        Args:
            year: The puzzle year.
            day: The puzzle day.
        """
        super().__init__(
            f"The puzzle page for {year} day {day:02d} could not be read (no title or "
            "puzzle text found); nothing was cached from it. If the site changed its "
            "markup, the page cleaning in framework.cache.pages needs an update.",
            details={"year": year, "day": day},
        )


class InitialPageUnavailableError(CacheError):
    """The initial page cannot be refreshed: the account already solved part one."""

    def __init__(self, *, year: int, day: int) -> None:
        """Name the puzzle and say the shared page was left alone.

        Args:
            year: The puzzle year.
            day: The puzzle day.
        """
        super().__init__(
            f"Cannot refresh the initial page of {year} day {day:02d}: this account "
            "has already solved part one, so the site shows the solved page. The "
            "shared page was not changed; refresh it with an account that has not "
            "solved part one.",
            details={"year": year, "day": day},
        )
