"""Unit tests: the root ``PYTHON.md`` and ``LOGGING.md`` are in force.

Covers FR-007, FR-008 and FR-012. Both name guards that exist.

They read the tracked files through ``tracked_text_files``. A standard that points to a
guard, a rule or a file that does not exist is a standard nobody can follow, so every
path the two documents name must resolve, and every rule must name how it is enforced.
Words that must not appear are built by concatenation, so this file never matches
itself.
"""

# Standard libraries
import re

# Third-party packages
import pytest

# Local application
# None

PYTHON = "PYTHON.md"
LOGGING = "LOGGING.md"
STANDARDS = (PYTHON, LOGGING)
CLAUDE = "CLAUDE.md"
TESTING = "PYTEST.md"
# Words of a draft; built by concatenation so that this file never matches them.
DRAFT_WORDS = (
    "(local " + "draft)",
    "not yet in " + "force",
    "planned " + "guard",
    "Appendix " + "A",
    "PYTHON-" + "local",
    "LOGGING-" + "local",
    "PYTHON-" + "implement",
)
# What each standard must name: its guards, by file name.
GUARDS = {
    PYTHON: (
        "tests/infrastructure/test_newer_syntax.py",
        "tests/infrastructure/test_import_sections.py",
        "tests/infrastructure/test_class_layout.py",
        "tests/infrastructure/test_call_sites.py",
    ),
    LOGGING: (
        "tests/infrastructure/test_library_logging.py",
        "tests/aoc_framework/_about/integration/test_package_logging_silent.py",
        "tests/aoc_framework/users/redaction/unit/test_redaction.py",
    ),
}
PATH_TOKEN = re.compile(r"`((?:tests|src|tools|docs|specs)/[A-Za-z0-9_./-]+)`")
ENFORCED = re.compile(r"\*\*Enforced by:\*\*(.*?)(?:\n\n|\Z)", re.DOTALL)
TABLE_ROW = re.compile(r"^\|(.+)\|\s*$", re.MULTILINE)


def referenced_paths(*, text: str) -> list[str]:
    """Return every repository path that ``text`` names in backticks."""
    return [token for token in PATH_TOKEN.findall(text) if "<" not in token]


def resolves(*, path: str, tracked: set[str]) -> bool:
    """Return whether ``path`` is a tracked file or a folder that holds one."""
    prefix = path.rstrip("/") + "/"
    return path in tracked or any(name.startswith(prefix) for name in tracked)


def rules_table(*, text: str) -> list[list[str]]:
    """Return the cells of the rows of the table that has an ``Enforced by`` column."""
    rows = [
        [cell.strip() for cell in match.split("|")] for match in TABLE_ROW.findall(text)
    ]
    heading = [index for index, row in enumerate(rows) if "Enforced by" in row]
    if not heading:
        return []
    return [row for row in rows[heading[0] + 2 :] if len(row) == len(rows[heading[0]])]


@pytest.mark.infrastructure
@pytest.mark.parametrize("name", STANDARDS)
def test_the_standard_is_tracked_at_the_root(
    tracked_text_files: dict[str, str], name: str
) -> None:
    """Each standard exists at the root, starts with a title and is not empty."""
    # Arrange
    text = tracked_text_files.get(name, "")

    # Act
    starts_with_title = text.startswith("# ")

    # Assert
    assert starts_with_title
    assert len(text.splitlines()) > 50


@pytest.mark.infrastructure
@pytest.mark.parametrize("name", STANDARDS)
def test_the_standard_is_in_force_and_no_longer_a_draft(
    tracked_text_files: dict[str, str], name: str
) -> None:
    """No status box, no planned guard and no pointer to the local drafts remains."""
    # Arrange
    text = tracked_text_files.get(name, "")

    # Act
    found = [word for word in DRAFT_WORDS if word in text]

    # Assert
    assert text
    assert found == []


@pytest.mark.infrastructure
@pytest.mark.parametrize("name", STANDARDS)
def test_every_path_the_standard_names_exists(
    tracked_text_files: dict[str, str], name: str
) -> None:
    """Every repository path that a standard names in backticks resolves."""
    # Arrange
    text = tracked_text_files.get(name, "")
    tracked = set(tracked_text_files)

    # Act
    missing = [
        path
        for path in referenced_paths(text=text)
        if not resolves(path=path, tracked=tracked)
    ]

    # Assert
    assert text
    assert missing == []


@pytest.mark.infrastructure
@pytest.mark.parametrize("name", STANDARDS)
def test_the_standard_names_each_of_its_guards(
    tracked_text_files: dict[str, str], name: str
) -> None:
    """Each standard names the guard files that enforce it, by path."""
    # Arrange
    text = tracked_text_files.get(name, "")

    # Act
    missing = [guard for guard in GUARDS[name] if guard not in text]

    # Assert
    assert text
    assert missing == []


@pytest.mark.infrastructure
@pytest.mark.parametrize("name", STANDARDS)
def test_every_enforced_by_line_says_how(
    tracked_text_files: dict[str, str], name: str
) -> None:
    """An ``Enforced by`` line is not empty and names a file, a rule or a tool."""
    # Arrange
    text = tracked_text_files.get(name, "")

    # Act
    lines = ENFORCED.findall(text)
    empty = [line for line in lines if "`" not in line]

    # Assert
    assert lines
    assert empty == []


@pytest.mark.infrastructure
def test_every_rule_of_the_python_table_has_a_reason_and_an_enforcer(
    tracked_text_files: dict[str, str],
) -> None:
    """Each row of the rules table has a rule, a reason and an ``Enforced by`` cell."""
    # Arrange
    text = tracked_text_files.get(PYTHON, "")

    # Act
    rows = rules_table(text=text)
    incomplete = [row for row in rows if not all(row[1:4])]

    # Assert
    assert len(rows) >= 5
    assert incomplete == []


@pytest.mark.infrastructure
def test_the_python_standard_states_the_per_version_command(
    tracked_text_files: dict[str, str],
) -> None:
    """``PYTHON.md`` holds the documented command that checks each version."""
    # Arrange
    text = tracked_text_files.get(PYTHON, "")
    required = (
        "--install-dir python",
        "sys.version_info",
        "pyrefly check --python-interpreter-path",
        "COVERAGE_FILE=coverage/py",
        "--cov-report=xml:coverage/py",
        "py313",
        "pre-commit",
    )

    # Act
    missing = [phrase for phrase in required if phrase not in text]

    # Assert
    assert missing == []


@pytest.mark.infrastructure
def test_the_logging_standard_names_its_exceptions_and_levels(
    tracked_text_files: dict[str, str],
) -> None:
    """``LOGGING.md`` names the sign-in prompt, the redaction module and the levels."""
    # Arrange
    text = tracked_text_files.get(LOGGING, "")
    required = (
        "sys.stderr",
        "redaction.py",
        "NullHandler",
        "audit-baseline.md",
        "warnings.warn",
        "How to turn the logs on",
        "Tests",
    )

    # Act
    missing = [phrase for phrase in required if phrase not in text]

    # Assert
    assert missing == []


@pytest.mark.infrastructure
def test_claude_md_links_both_standards_and_repeats_none_of_their_rules(
    tracked_text_files: dict[str, str],
) -> None:
    """``CLAUDE.md`` links ``PYTHON.md`` and ``LOGGING.md`` and keeps no rule table."""
    # Arrange
    text = tracked_text_files.get(CLAUDE, "")

    # Act
    links = [f"[{name}]({name})" for name in STANDARDS if f"[{name}]({name})" in text]

    # Assert
    assert links == [f"[{name}]({name})" for name in STANDARDS]
    assert "Enforced by" not in text


@pytest.mark.infrastructure
def test_the_other_documents_point_to_the_standards(
    tracked_text_files: dict[str, str],
) -> None:
    """The testing standard, the readme and the documents list name both standards."""
    # Arrange
    start = tracked_text_files.get(TESTING, "").find("## 9. Mocking and logging")
    end = tracked_text_files.get(TESTING, "").find("\n## 10.", start + 1)
    logging_section = tracked_text_files.get(TESTING, "")[start:end]

    # Act
    missing = [
        where
        for where, text in (
            ("PYTEST.md section 9", logging_section),
            ("README.md", tracked_text_files.get("README.md", "")),
            ("docs/README.md", tracked_text_files.get("docs/README.md", "")),
        )
        if LOGGING not in text
        or (where != "PYTEST.md section 9" and PYTHON not in text)
    ]

    # Assert
    assert start != -1
    assert missing == []
