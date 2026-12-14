"""Answer submission: the results, the checks, the reading of replies, the memory rules.

This module holds the parts of submitting an answer that need no network, no file and no
clock (research R-05): the result types, the checks on the part and the value, the
classification of the site's reply, the parsing of a "too soon" wait, and the rules that
decide from the local result memory whether a request is needed at all. The flow that
uses them is ``CachedPuzzle.submit_answer``.

Nothing here prints or logs, and no message built here contains the submitted value:
aocd's own ``_submit`` logs the answer (research R-07), which is why it is not used.
"""

from __future__ import annotations

# Standard libraries
import re
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from enum import StrEnum
from typing import Final, Literal

# Third-party packages
# None
# Local application
from aoc_framework.site.errors import SubmissionRejectedError
from aoc_framework.users._aocd import NON_ANSWER, AocdError, coerce
from aoc_framework.users.errors import shorten

type Part = Literal["a", "b"]

TOO_SOON: Final = "too_soon"
type Reply = SubmitKind | Literal["too_soon"]

_PARTS: Final[dict[str, Part]] = {"a": "a", "b": "b", "1": "a", "2": "b"}
_SKIPPED_REPLIES: Final = (
    "You gave an answer too recently",
    "You don't seem to be solving the right level",
)
_RIGHT = "That's the right answer"
_FINISHED = "You've finished every puzzle "
_LEVEL = "Did you already complete it"
_WRONG = "That's not the right answer"
_TOO_HIGH = "your answer is too high"
_TOO_LOW = "your answer is too low"
_TOO_RECENT = "You gave an answer too recently"
_WAIT = re.compile(r"You have (?:(\d+)m )?(\d+)s left to wait")
WAIT_MARGIN: Final = 1.0
_ANSWER_FILE_MESSAGE = "The answer for this part is already recorded locally."


class SubmitKind(StrEnum):
    """What a submission came to (FR-008)."""

    CORRECT = "correct"
    WRONG_TOO_HIGH = "wrong_too_high"
    WRONG_TOO_LOW = "wrong_too_low"
    WRONG = "wrong"
    ALREADY_SOLVED = "already_solved"
    KNOWN_RIGHT = "known_right"
    KNOWN_WRONG = "known_wrong"
    NOT_OPEN = "not_open"
    UNRECOGNISED = "unrecognised"


# The kinds the site judged, which are the only ones written to the result memory.
JUDGED: Final = frozenset(
    {
        SubmitKind.CORRECT,
        SubmitKind.WRONG_TOO_HIGH,
        SubmitKind.WRONG_TOO_LOW,
        SubmitKind.WRONG,
        SubmitKind.ALREADY_SOLVED,
    }
)


@dataclass(frozen=True)
class SubmitResult:
    """The outcome of one ``submit_answer`` call.

    Attributes:
        kind: What the submission came to.
        part: The part that was submitted, ``"a"`` or ``"b"``.
        message: The site's reply, or the remembered one.
        previous: What an earlier answer to this part came to, if known.
        second_star: The result of the automatic second star on the final day.
        stars_missing: The number of stars still missing, when known.
    """

    kind: SubmitKind
    part: Part
    message: str
    previous: SubmitKind | None = None
    second_star: SubmitResult | None = None
    stars_missing: int | None = None


def normalise_part(part: object) -> Part:
    """Turn the caller's part into ``"a"`` or ``"b"``.

    Args:
        part: ``a``, ``b``, ``A``, ``B``, ``"1"``, ``"2"``, or the integer 1 or 2.

    Returns:
        ``"a"`` or ``"b"``.

    Raises:
        SubmissionRejectedError: For anything else (a bool included).
    """
    key = None
    if isinstance(part, str):
        key = part.lower()
    elif isinstance(part, int):
        key = str(part)  # a bool becomes "True" or "False", which no part matches
    if key in _PARTS:
        return _PARTS[key]
    reason = f"the part must be 'a' or 'b' (or 1 or 2), not {shorten(text=repr(part))}"
    raise SubmissionRejectedError(reason=reason)


def normalise_value(value: object) -> str:
    """Turn the caller's answer into the text that is posted.

    Args:
        value: The answer; numbers and bytes are converted as aocd does.

    Returns:
        The answer as text. Nothing is logged: aocd's own conversion warning would
        quote the answer, so it is switched off.

    Raises:
        SubmissionRejectedError: For a non-answer (empty, ``None``, ``"None"``) or a
            value that cannot be turned into text (the reason never quotes it).
    """
    if value in NON_ANSWER:
        raise SubmissionRejectedError(reason="that is not an answer (empty or None)")
    try:
        return coerce(value, warn=False)
    except AocdError:
        reason = f"a value of type {type(value).__name__} cannot be turned into text"
        raise SubmissionRejectedError(reason=reason) from None


def refuse_part_one_repeat(part: Part, value: str, part_one_answer: str | None) -> None:
    """Refuse a part-two answer equal to the known part-one answer.

    Args:
        part: The normalised part.
        value: The normalised answer.
        part_one_answer: The part-one answer when it is known, else ``None``.

    Raises:
        SubmissionRejectedError: If part two repeats the part-one answer.
    """
    if part == "b" and part_one_answer is not None and value == part_one_answer:
        reason = "the part-two answer would be the same as the part-one answer"
        raise SubmissionRejectedError(reason=reason)


def _wrong_kind(message: str) -> SubmitKind:
    """Return the kind of a "not the right answer" reply, by its hint."""
    if _TOO_HIGH in message:
        return SubmitKind.WRONG_TOO_HIGH
    if _TOO_LOW in message:
        return SubmitKind.WRONG_TOO_LOW
    return SubmitKind.WRONG


def classify_reply(message: str, part: Part, part_one_known: bool) -> Reply:
    """Read the site's reply, in the order aocd tests it.

    The site uses one wording for both "already complete" and "not open yet", so that
    reply is resolved from what is known locally: it is ``ALREADY_SOLVED`` for part
    ``a``, and for part ``b`` only when the part-one answer is known.

    Args:
        message: The text of the reply's article.
        part: The part that was submitted.
        part_one_known: Whether the part-one answer is known locally.

    Returns:
        The kind, or ``TOO_SOON`` for a wait (which is not a result).
    """
    if _RIGHT in message or _FINISHED in message:
        return SubmitKind.CORRECT
    if _LEVEL in message:
        solved = part == "a" or part_one_known
        return SubmitKind.ALREADY_SOLVED if solved else SubmitKind.NOT_OPEN
    if _WRONG in message:
        return _wrong_kind(message=message)
    if _TOO_RECENT in message:
        return TOO_SOON
    return SubmitKind.UNRECOGNISED


def parse_wait(message: str) -> int | None:
    """Read the number of seconds a "too soon" reply asks the caller to wait.

    Args:
        message: The text of the reply.

    Returns:
        The seconds, or ``None`` unless the text holds exactly one wait.
    """
    found = _WAIT.findall(message)
    if len(found) != 1:
        return None
    minutes, seconds = found[0]
    return int(seconds) + 60 * int(minutes or 0)


def plan_wait(wait: int, waited: float, limit: float) -> float | None:
    """Decide whether a call may wait out a "too soon" reply.

    One second of margin is added to the wait the site asks for, and the whole of it
    counts against the limit.

    Args:
        wait: The seconds the site asks for.
        waited: The seconds this call has already waited.
        limit: The most this call may wait in all.

    Returns:
        The seconds to sleep, or ``None`` when waiting would pass the limit (a total
        exactly equal to the limit is allowed).
    """
    pause = wait + WAIT_MARGIN
    return pause if waited + pause <= limit else None


def _as_int(text: str) -> int | None:
    """Return ``text`` as an integer, or ``None`` when it is not one."""
    try:
        return int(text)
    except ValueError:
        return None


def _usable(entry: object, part: Part) -> tuple[str, str] | None:
    """Return ``(value, message)`` of a memory record for ``part``, else ``None``."""
    if not isinstance(entry, Mapping) or entry.get("part") != part:
        return None
    value, message = entry.get("value"), entry.get("message")
    if not isinstance(value, str) or not isinstance(message, str):
        return None
    if message.startswith(_SKIPPED_REPLIES):
        return None
    return value, message


def _wrong_by_hint(message: str, earlier: str, value: str) -> SubmitKind | None:
    """Return the earlier outcome when its hint makes ``value`` certainly wrong."""
    if _TOO_HIGH not in message and _TOO_LOW not in message:
        return None
    bound = _as_int(text=earlier)
    if bound is None:  # a stored value upstream could not have compared either
        return None
    number = _as_int(text=value)
    if _TOO_HIGH in message:
        wrong = number is None or number > bound
        return SubmitKind.WRONG_TOO_HIGH if wrong else None
    wrong = number is None or number < bound
    return SubmitKind.WRONG_TOO_LOW if wrong else None


def decide_from_memory(
    part: Part,
    value: str,
    results: Sequence[object],
    known_answer: str | None,
) -> SubmitResult | None:
    """Decide from what is stored locally whether the site need not be asked.

    The rules are those of aocd's ``_submit`` (without its printing): an answer file
    for the part decides first; then each earlier record of the part, in order.

    Args:
        part: The normalised part.
        value: The normalised answer.
        results: The records of the result memory (``post.json``); damaged records
            are skipped.
        known_answer: The part's recorded correct answer, or ``None``.

    Returns:
        ``KNOWN_RIGHT`` or ``KNOWN_WRONG`` (with the earlier outcome in ``previous``),
        or ``None`` when the site has to be asked.
    """
    if known_answer is not None:
        kind = (
            SubmitKind.KNOWN_RIGHT if value == known_answer else SubmitKind.KNOWN_WRONG
        )
        return SubmitResult(
            kind=kind,
            part=part,
            message=_ANSWER_FILE_MESSAGE,
            previous=SubmitKind.CORRECT,
        )
    for entry in results:
        usable = _usable(entry=entry, part=part)
        if usable is None:
            continue
        earlier, message = usable
        is_right = _RIGHT in message
        previous = SubmitKind.CORRECT if is_right else None
        if is_right and value != earlier:
            return SubmitResult(
                kind=SubmitKind.KNOWN_WRONG,
                part=part,
                message=message,
                previous=previous,
            )
        hinted = _wrong_by_hint(message=message, earlier=earlier, value=value)
        if hinted is not None:
            return SubmitResult(
                kind=SubmitKind.KNOWN_WRONG, part=part, message=message, previous=hinted
            )
        if earlier == value:
            kind = SubmitKind.KNOWN_RIGHT if is_right else SubmitKind.KNOWN_WRONG
            if previous is None:
                reply = classify_reply(message=message, part=part, part_one_known=True)
                previous = SubmitKind.UNRECOGNISED if reply == TOO_SOON else reply
            return SubmitResult(
                kind=kind, part=part, message=message, previous=previous
            )
    return None
