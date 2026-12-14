"""Unit tests: the solutions and helpers are gone from the repository (feature 014).

Only ``src/aoc_framework`` is tracked below ``src``, and the two removed folders are
named only where the data model of the feature allows it (the history audit, the sdist
and behavior-file checks, the earlier records). The check reads only the files that
git tracks. Every pattern is built by concatenation, so this file never matches itself.
"""

# Standard libraries
import re

# Third-party packages
import pytest

# Local application
# None

SOLUTIONS = "src/" + "aoc"
HELPERS = "src/" + "utils"
PATTERN = re.compile(rf"{SOLUTIONS}(?![\w])|{HELPERS}\b")
# The places that may still name the removed folders (the "Removed-folder allow-list"
# of specs/014-python-standards/data-model.md).
ALLOWED_PREFIXES = ("specs/", "tests/tools/history_audit/")
ALLOWED_FILES = (
    "tools/history_audit.py",
    "tools/history_audit.toml",
    "behavior/tools/history_audit.md",
    "tests/infrastructure/test_build_contents.py",
    "tests/infrastructure/test_coverage_scope.py",
    "tests/infrastructure/test_behavior_files.py",
    "docs/user-acceptance-testing.md",
    "CHANGELOG.md",
)


def is_allowed(*, name: str) -> bool:
    """Tell whether a tracked file may still name a removed folder."""
    return name.startswith(ALLOWED_PREFIXES) or name in ALLOWED_FILES


def offending_files(*, texts: dict[str, str]) -> list[str]:
    """Return the tracked files that name a removed folder without being allowed to."""
    return sorted(
        name
        for name, text in texts.items()
        if not is_allowed(name=name) and PATTERN.search(text)
    )


@pytest.mark.infrastructure
def test_source_holds_only_the_framework_package(
    tracked_text_files: dict[str, str],
) -> None:
    """Show that the only package tracked below ``src`` is ``aoc_framework``."""
    # Act
    packages = {
        name.split("/")[1] for name in tracked_text_files if name.startswith("src/")
    }

    # Assert
    assert packages == {"aoc_framework"}


@pytest.mark.infrastructure
def test_only_the_allowed_files_name_the_removed_folders(
    tracked_text_files: dict[str, str],
) -> None:
    """Show that only the allow-listed files still name the removed folders."""
    # Act / Assert
    assert offending_files(texts=tracked_text_files) == []


@pytest.mark.infrastructure
def test_a_file_that_names_a_removed_folder_is_reported() -> None:
    """Show that a file outside the allow-list naming a removed folder is reported."""
    # Arrange
    texts = {
        "README.md": f"Layout: {SOLUTIONS} and more",
        "docs/other.md": f"see {HELPERS}/parsing.py",
        "tools/history_audit.py": f"posix.full_match({SOLUTIONS!r})",
        "docs/fine.md": "src/aoc_framework is the package",
    }

    # Act
    found = offending_files(texts=texts)

    # Assert
    assert found == ["README.md", "docs/other.md"]
