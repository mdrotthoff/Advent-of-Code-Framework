"""Errors raised by the site interaction.

See ``specs/003-site-interaction/contracts/python-api.md``.

Every error derives from :class:`SiteError`, which is a
:class:`~aoc_framework.users.errors.UserError`, so the keyword arguments each error was
built with are kept and the errors survive pickling. Messages state the cause and the
fix, and never show a token or a submitted answer: a value that is passed in is
shortened before it is shown.
"""

# Standard libraries
import math
from datetime import timedelta

# Third-party packages
# None
# Local application
from aoc_framework.users.errors import UserError, shorten

SECONDS_PER_MINUTE = 60
SECONDS_PER_HOUR = 3600
SECONDS_PER_DAY = 86400
NUMBER_RULE = (
    "a finite number of seconds that is not negative (a boolean is not accepted)"
)
CONTACT_RULE = (
    "an email address such as name@example.org with no space, parenthesis, quote "
    "or comma, or an empty text for no contact"
)


def format_remaining(remaining: timedelta) -> str:
    """Show a remaining time in its largest units, rounded up to whole seconds.

    Args:
        remaining: The time left.

    Returns:
        Text such as ``45 s``, ``1 min 30 s``, ``2 h 05 min 00 s`` or
        ``3 d 04 h 05 min 06 s``.
    """
    total = max(0, math.ceil(remaining.total_seconds()))
    days, rest = divmod(total, SECONDS_PER_DAY)
    hours, rest = divmod(rest, SECONDS_PER_HOUR)
    minutes, seconds = divmod(rest, SECONDS_PER_MINUTE)
    if days:
        return f"{days} d {hours:02d} h {minutes:02d} min {seconds:02d} s"
    if hours:
        return f"{hours} h {minutes:02d} min {seconds:02d} s"
    if minutes:
        return f"{minutes} min {seconds:02d} s"
    return f"{seconds} s"


class SiteError(UserError):
    """Base class for all site interaction errors."""


class InvalidSettingError(SiteError):
    """A setting was given a value that is not acceptable."""

    # Initialization
    def __init__(self, setting: str, value: object) -> None:
        """Name the setting, show the value shortened, and state the rule.

        Args:
            setting: The setting name (for example ``request_gap``).
            value: The rejected value (shown shortened, never in full).
        """
        rule = CONTACT_RULE if setting == "contact_email" else NUMBER_RULE
        super().__init__(
            f"Invalid value {shorten(text=repr(value))} for the setting {setting}: it "
            f"must be {rule}. Give a valid value, or remove the entry to use the "
            "default.",
            details={"setting": setting, "value": value},
        )
        self.setting = setting
        self.value = value


class SettingsFileDamagedError(SiteError):
    """A settings file is damaged and cannot be changed safely."""

    # Initialization
    def __init__(self, path: str) -> None:
        """Name the file and say it was left alone.

        Args:
            path: The damaged settings file.
        """
        super().__init__(
            f"The settings file {path} is damaged (empty, not valid JSON, or not a "
            "JSON object), so it was not changed. Run repair_settings to repair it "
            "(a backup of the damaged file is kept), or delete the file so that it is "
            "created again with the defaults.",
            details={"path": path},
        )
        self.path = path


class PuzzleNotUnlockedError(SiteError):
    """A puzzle that has not opened yet was requested."""

    # Initialization
    def __init__(self, year: int, day: int, remaining: timedelta) -> None:
        """Name the puzzle and the time left until it opens.

        Args:
            year: The puzzle year.
            day: The puzzle day.
            remaining: The time until the opening moment.
        """
        super().__init__(
            f"Puzzle {year} day {day:02d} has not opened yet; it opens in "
            f"{format_remaining(remaining=remaining)} (midnight New York time). No "
            "request was made; try again after that.",
            details={"year": year, "day": day, "remaining": remaining},
        )
        self.year = year
        self.day = day
        self.remaining = remaining


class SubmissionTooSoonError(SiteError):
    """The site asks for a wait that does not fit in the wait limit."""

    # Initialization
    def __init__(self, remaining: float, limit: float) -> None:
        """Say how long the site asks to wait and what the limit allows.

        Args:
            remaining: The wait the site asks for, in seconds.
            limit: The wait limit of the call, in seconds.
        """
        super().__init__(
            f"The site asks for {remaining:g} seconds before the next answer, which "
            f"does not fit in the wait limit of {limit:g} seconds; no more waiting "
            "was done. Wait that long and submit again, or raise the limit with "
            "set_wait_limit.",
            details={"remaining": remaining, "limit": limit},
        )
        self.remaining = remaining
        self.limit = limit


class SubmissionRejectedError(SiteError):
    """A value was refused before anything was sent to the site."""

    # Initialization
    def __init__(self, reason: str) -> None:
        """State why the value was refused.

        Args:
            reason: Why it was refused (never the value itself).
        """
        super().__init__(
            f"Answer not submitted: {reason}; nothing was sent to the site.",
            details={"reason": reason},
        )
        self.reason = reason


class SubmissionRequestError(SiteError):
    """A submission failed before the site could judge the answer."""

    # Initialization
    def __init__(self, status: int | None, reason: str = "") -> None:
        """Say what went wrong and that nothing was recorded.

        Args:
            status: The HTTP status the site answered with, or ``None`` when the
                connection failed.
            reason: For a failed connection, the kind of failure.
        """
        if status is None:
            cause = f"The submission could not reach the site ({reason or 'no reply'})"
        else:
            cause = f"The site answered the submission with HTTP status {status}"
        super().__init__(
            f"{cause}; the answer was not judged and nothing was recorded. Try again "
            "later.",
            details={"status": status, "reason": reason},
        )
        self.status = status
        self.reason = reason


class ProjectIdentityError(SiteError):
    """The package name or version cannot be used in the identification."""

    # Initialization
    def __init__(self, source: str, reason: str) -> None:
        """Name the place the value came from and the problem.

        Args:
            source: Where the name and version are carried (``aoc_framework._about``).
            reason: What is wrong with the value.
        """
        super().__init__(
            f"The name or version carried by {source} cannot be used in the "
            f"identification sent to the site: {reason}.",
            details={"source": source, "reason": reason},
        )
        self.source = source
        self.reason = reason
