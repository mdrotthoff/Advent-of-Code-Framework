"""Unit tests: the old import name of the framework is gone (FR-024, SC-010).

The check reads only the files that git tracks. The historical records keep the old name
on purpose and are excluded: the specifications (``specs/``) and the acceptance record.
Every pattern is built by concatenation, so this file never matches itself.
"""

# Standard libraries
import re

# Third-party packages
import pytest

# Local application
# None

OLD = "frame" + "work"
PATTERNS = (
    re.compile(r"\b" + OLD + r"\.(users|site|cache|private_files)\b"),
    re.compile(r"\b(from|import) " + OLD + r"\b"),
    re.compile(r"src/" + OLD + r"\b"),
    re.compile(r"tests/" + OLD + r"\b"),
    re.compile(r"([\"'])" + OLD + r"\1"),
    re.compile(r'/ *"' + OLD + '"'),
)
EXCLUDED_PREFIXES = ("specs/",)
EXCLUDED_FILES = ("docs/user-acceptance-testing.md",)
# The audit data file names the old test folder because the history still holds files
# there (the entry was approved by the owner in feature 007).
ALLOWED_LINES: tuple[str, ...] = ('path = "tests/' + OLD + '/users/**"',)
MINIMUM_SCANNED = 448  # about 90% of the 498 tracked files that are not excluded


def is_excluded(*, name: str) -> bool:
    """Tell whether a tracked file is a historical record."""
    return name.startswith(EXCLUDED_PREFIXES) or name in EXCLUDED_FILES


def offending_lines(*, texts: dict[str, str]) -> list[str]:
    """Return ``file:line: text`` for every line that still uses the old name."""
    found = []
    for name, text in sorted(texts.items()):
        if is_excluded(name=name):
            continue
        for number, line in enumerate(text.splitlines(), start=1):
            if line.strip() in ALLOWED_LINES:
                continue
            if any(pattern.search(line) for pattern in PATTERNS):
                found.append(f"{name}:{number}: {line.strip()}")
    return found


@pytest.mark.infrastructure
def test_no_tracked_file_uses_the_old_import_name(
    tracked_text_files: dict[str, str],
) -> None:
    """Show that no tracked file uses the old import name."""
    # Act
    scanned = [n for n in tracked_text_files if not is_excluded(name=n)]

    # Assert
    assert len(scanned) >= MINIMUM_SCANNED
    assert offending_lines(texts=tracked_text_files) == []


@pytest.mark.infrastructure
@pytest.mark.parametrize(
    "line",
    [
        "from " + OLD + ".users import get_user",
        "import " + OLD,
        "mocker.patch('" + OLD + ".site.policy.install')",
        "see src/" + OLD + "/users",
        "see tests/" + OLD + "/conftest.py",
        'Path("src") / "' + OLD + '"',
        'BDD_ROOT = "' + OLD + '"',
    ],
)
def test_the_scanner_reports_each_form_of_the_old_name(line: str) -> None:
    """Show that the scanner reports each form of the old name."""
    # Act
    found = offending_lines(texts={"mod.py": line + "\n"})

    # Assert
    assert found == [f"mod.py:1: {line}"]


@pytest.mark.infrastructure
def test_the_scanner_ignores_the_new_name_prose_and_the_historical_records() -> None:
    """Show that the scanner ignores the new name prose and the historical records."""
    # Arrange
    texts = {
        "mod.py": "from aoc_"
        + OLD
        + ".users import get_user\nA "
        + OLD
        + " for aocd.\n",
        "specs/001/spec.md": "from " + OLD + ".users import x\n",
        "docs/user-acceptance-testing.md": "import " + OLD + "\n",
    }

    # Act / Assert
    assert offending_lines(texts=texts) == []
