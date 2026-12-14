"""Unit tests: a lint exception for a run-time import states its reason (FR-006).

A name that a public annotation needs is imported at run time, because the annotation
tests resolve it with ``typing.get_type_hints``; Ruff would move such an import under
``TYPE_CHECKING``, so it carries ``# noqa: TC00x`` and its reason on the same line.
The scan reads ``src/aoc_framework`` and honours
``REPOSITORY_ROOT``.
"""

from __future__ import annotations

# Standard libraries
import re
from typing import TYPE_CHECKING

# Third-party packages
import pytest

# Local application
# None

if TYPE_CHECKING:
    from pathlib import Path

TC_NOQA = re.compile(r"#\s*noqa:\s*[^#]*\bTC00\d\b(?P<rest>.*)$")
REASON = re.compile(r"#\s*\S")
MINIMUM_FILES = 30


def unjustified(*, text: str) -> list[int]:
    """Return the line numbers of a ``TC`` noqa that has no reason after it."""
    found = []
    for number, line in enumerate(text.splitlines(), start=1):
        match = TC_NOQA.search(line)
        if match is not None and REASON.search(match.group("rest")) is None:
            found.append(number)
    return found


@pytest.mark.infrastructure
@pytest.mark.parametrize(
    ("line", "expected"),
    [
        ("from x import y  # noqa: TC003\n", [1]),
        ("from x import y  # noqa: TC003  # needed by a public annotation\n", []),
        ("from x import y  # noqa: F401\n", []),
        ("lazy from x import y\n", []),
    ],
)
def test_a_tc_noqa_without_a_reason_is_found(line: str, expected: list[int]) -> None:
    """Show that a tc noqa without a reason is found."""
    # Act / Assert
    assert unjustified(text=line) == expected


@pytest.mark.infrastructure
def test_every_tc_noqa_in_the_framework_states_its_reason(
    repository_root: Path,
) -> None:
    """Show that every tc noqa in the framework states its reason."""
    # Arrange
    files = sorted((repository_root / "src" / "aoc_framework").rglob("*.py"))

    # Act
    problems = [
        f"{path.relative_to(repository_root).as_posix()}:{number}: no reason"
        for path in files
        for number in unjustified(text=path.read_text(encoding="utf-8"))
    ]

    # Assert
    assert len(files) >= MINIMUM_FILES
    assert problems == []
