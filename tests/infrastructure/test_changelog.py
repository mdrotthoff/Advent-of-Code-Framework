"""Unit tests: guard V2, the change log and the package version tell the same story.

The guard reads the tracked ``CHANGELOG.md`` and ``src/aoc_framework/_about.py``. It has
its own parser on purpose, so a defect in ``tools/release.py`` cannot hide a bad change
log. Token-like text is built at run time.
"""

# Standard libraries
import re

# Third-party packages
import pytest

# Local application
from tools import session_snapshot

HEADING = re.compile(r"^## \[(\d+\.\d+\.\d+)\] - (\d{4}-\d{2}-\d{2})$")
VERSION_LINE = re.compile(r'^VERSION = "(\d+\.\d+\.\d+)"$', re.MULTILINE)
HISTORY = ("0.1.0", "0.2.0", "0.3.0")


def v2_problems(*, changelog: str, version: str) -> list[str]:
    """Return one message per way the change log disagrees with ``version``."""
    found = []
    entries = []
    for number, line in enumerate(changelog.splitlines(), start=1):
        if not line.startswith("## "):
            continue
        match = HEADING.match(line)
        if match is None:
            found.append(f"CHANGELOG.md:{number}: malformed entry heading {line!r}")
        else:
            entries.append((match.group(1), match.group(2)))
    if not entries:
        return [*found, "CHANGELOG.md: no entries"]
    numbers = [tuple(int(part) for part in name.split(".")) for name, _ in entries]
    if len(set(numbers)) != len(numbers):
        found.append("CHANGELOG.md: a version appears twice")
    if numbers != sorted(numbers, reverse=True):
        found.append("CHANGELOG.md: entries are not newest first")
    dates = [date for _, date in entries]
    if dates != sorted(dates, reverse=True):
        found.append("CHANGELOG.md: dates go backwards")
    if entries[0][0] != version:
        found.append(
            f"V2: CHANGELOG.md top entry {entries[0][0]} is not the version {version}"
        )
    return found


GOOD = (
    "# Changelog\n\n## [0.3.0] - 2026-11-28\n\n### Added\n- x\n\n"
    "## [0.2.0] - 2026-11-26\n\n### Added\n- y\n"
)


@pytest.mark.infrastructure
def test_the_real_change_log_matches_the_package_version(
    tracked_text_files: dict[str, str],
) -> None:
    """Show that the real change log matches the package version."""
    # Arrange
    about = tracked_text_files["src/aoc_framework/_about.py"]
    version = VERSION_LINE.search(about)

    # Act / Assert
    assert version is not None

    assert (
        v2_problems(
            changelog=tracked_text_files["CHANGELOG.md"], version=version.group(1)
        )
        == []
    )


@pytest.mark.infrastructure
def test_the_change_log_records_the_three_releases_so_far(
    tracked_text_files: dict[str, str],
) -> None:
    """Show that the change log records the three releases so far."""
    # Arrange
    text = tracked_text_files["CHANGELOG.md"]
    versions = {m.group(1) for m in map(HEADING.match, text.splitlines()) if m}

    # Act / Assert
    assert set(HISTORY) <= versions


@pytest.mark.infrastructure
def test_the_change_log_holds_no_token_like_text(
    tracked_text_files: dict[str, str],
) -> None:
    """Show that the change log holds no token like text."""
    # Act / Assert
    assert session_snapshot.scan_text(text=tracked_text_files["CHANGELOG.md"]) == []


@pytest.mark.infrastructure
def test_a_consistent_change_log_has_no_problem() -> None:
    """Show that a consistent change log has no problem."""
    # Act / Assert
    assert v2_problems(changelog=GOOD, version="0.3.0") == []


@pytest.mark.infrastructure
@pytest.mark.parametrize(
    ("changelog", "version", "expected"),
    [
        ("# Changelog\n", "0.3.0", "no entries"),
        (GOOD, "0.4.0", "V2: CHANGELOG.md top entry 0.3.0 is not the version 0.4.0"),
        (GOOD.replace("0.2.0", "0.3.0"), "0.3.0", "appears twice"),
        (
            "## [0.2.0] - 2026-11-26\n\n- y\n\n## [0.3.0] - 2026-11-28\n\n- x\n",
            "0.2.0",
            "not newest first",
        ),
        (GOOD.replace("2026-11-26", "2026-12-26"), "0.3.0", "dates go backwards"),
        (GOOD + "\n## [0.1] - soon\n", "0.3.0", "malformed entry heading"),
    ],
)
def test_each_inconsistency_is_reported(
    changelog: str, version: str, expected: str
) -> None:
    """Show that each inconsistency is reported."""
    # Act / Assert
    assert any(
        expected in problem
        for problem in v2_problems(changelog=changelog, version=version)
    )
