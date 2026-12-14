"""The shared example store: example inputs and expected answers only (FR-005..007).

One JSON file per puzzle, shared by every account, holds what the example parser
extracted: for each part (``a`` and ``b``) a list of ``{"input_data", "answer"}``
entries. It never holds page text, an account's real input or answer, a name, an id, or
a token, and ``Example.extra`` is not stored (research R-05).

The functions are pure except :func:`read_shared_examples` and
:func:`write_shared_examples`. A file that does not have exactly the expected shape
counts as missing: it is never trusted.
"""

from __future__ import annotations

# Standard libraries
import json
import logging
from typing import TYPE_CHECKING, TypedDict

# Third-party packages
# None
# Local application
from aoc_framework.private_files import ensure_private_tree, write_private_atomic
from aoc_framework.users._aocd import Example

if TYPE_CHECKING:
    from pathlib import Path

logger = logging.getLogger(__name__)

VERSION = 1
PARTS = ("a", "b")


class Entry(TypedDict):
    """One stored example: its input and the expected answer for the part, if any."""

    input_data: str
    answer: str | None


class SharedExamples(TypedDict):
    """The content of a shared example file."""

    version: int
    parts: dict[str, list[Entry]]


def empty_examples() -> SharedExamples:
    """Return a value with no part stored."""
    return {"version": VERSION, "parts": {}}


def _is_entry(value: object) -> bool:
    """Tell whether ``value`` is a well-formed stored entry."""
    return (
        isinstance(value, dict)
        and isinstance(value.get("input_data"), str)
        and "answer" in value
        and (value["answer"] is None or isinstance(value["answer"], str))
    )


def _is_valid(value: object) -> bool:
    """Tell whether ``value`` has exactly the documented shape."""
    if not isinstance(value, dict) or type(value.get("version")) is not int:
        return False
    parts = value.get("parts")
    return (
        value["version"] == VERSION
        and isinstance(parts, dict)
        and all(
            name in PARTS
            and isinstance(entries, list)
            and all(_is_entry(value=entry) for entry in entries)
            for name, entries in parts.items()
        )
    )


def read_shared_examples(path: Path) -> SharedExamples | None:
    """Read a shared example file.

    Args:
        path: The file to read.

    Returns:
        The stored data, or ``None`` when the file is missing or damaged. A damaged
        file is reported with a warning that names the file and quotes no content.
    """
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        return None
    except (OSError, UnicodeDecodeError, json.JSONDecodeError):
        value = None
    if not _is_valid(value=value):
        logger.warning("ignoring the damaged shared example file %s", path.name)
        return None
    return value  # type: ignore[return-value]  # validated by _is_valid above


def from_examples(examples: list[Example]) -> SharedExamples:
    """Split parser output into stored parts.

    An example with an ``answer_a`` goes to part ``a``, one with an ``answer_b`` to part
    ``b`` (both, if both are set), and one with neither is kept under ``a`` with a null
    answer so it is not lost. ``extra`` is dropped.

    Args:
        examples: What the example parser returned.

    Returns:
        The data, with a part present only if some example supplied it.
    """
    data = empty_examples()
    for example in examples:
        if example.answer_a is not None or example.answer_b is None:
            data["parts"].setdefault("a", []).append(
                {"input_data": example.input_data, "answer": example.answer_a}
            )
        if example.answer_b is not None:
            data["parts"].setdefault("b", []).append(
                {"input_data": example.input_data, "answer": example.answer_b}
            )
    return data


def merge_parts(stored: SharedExamples, extracted: SharedExamples) -> SharedExamples:
    """Add the parts that are not stored yet; a stored part is never replaced.

    Args:
        stored: What the file holds now.
        extracted: What a page supplied.

    Returns:
        A new value; the arguments are not changed.
    """
    parts = {name: list(entries) for name, entries in extracted["parts"].items()}
    parts.update({name: list(entries) for name, entries in stored["parts"].items()})
    return {"version": VERSION, "parts": parts}


def replace_parts(stored: SharedExamples, extracted: SharedExamples) -> SharedExamples:
    """Replace exactly the parts that ``extracted`` supplies (for an explicit refresh).

    Args:
        stored: What the file holds now.
        extracted: What a page supplied.

    Returns:
        A new value; the arguments are not changed.
    """
    parts = {name: list(entries) for name, entries in stored["parts"].items()}
    parts.update({name: list(entries) for name, entries in extracted["parts"].items()})
    return {"version": VERSION, "parts": parts}


def to_examples(data: SharedExamples) -> list[Example]:
    """Rebuild aocd ``Example`` tuples, joining entries with the same input.

    Args:
        data: The stored data.

    Returns:
        One ``Example`` per distinct input, in first-seen order, with ``extra=None``.
    """
    joined: dict[str, dict[str, str | None]] = {}
    for part in PARTS:
        for entry in data["parts"].get(part, []):
            joined.setdefault(entry["input_data"], {})[part] = entry["answer"]
    return [
        Example(input_data, answers.get("a"), answers.get("b"), None)
        for input_data, answers in joined.items()
    ]


def write_shared_examples(root: Path, path: Path, data: SharedExamples) -> None:
    """Write the shared file all-or-nothing, owner-only, with stable formatting.

    Args:
        root: The ``aoc-data`` folder; every folder below it down to the file is made
            owner-only.
        path: The file to write.
        data: What to store.
    """
    ensure_private_tree(root=root, path=path.parent)
    text = json.dumps(data, indent=2, sort_keys=True) + "\n"
    write_private_atomic(path=path, text=text)
