"""Unit tests: the root ``PYTEST.md`` is the testing standard and the documents name it.

They read the tracked files through ``tracked_text_files`` and check the Transition
status table of ``PYTEST.md`` on made-up text. Mark names are built by concatenation, so
this file never matches the check it makes on ``CLAUDE.md``.
"""

import re

import pytest

STANDARD = "PYTEST.md"
CLAUDE = "CLAUDE.md"
MARKS = tuple(
    "@pytest.mark." + name for name in ("unit", "integration", "bdd")
)  # CLAUDE.md must not repeat the rules the standard holds
# Built by concatenation so that this file never matches its own check.
OLD_FOLDERS = re.compile("tests/" + "repository|tests/" + "infra(?!structure)")
TABLE_HEADING = "## Transition status"
STATES = ("planned", "in progress", "enforced")
BRANCH = re.compile(r"\bB\d{3}\b|\b013-\d{3}\b")
SKILL = "extract-python-behavior"
GOOD_TABLE = (
    "# Standard\n\n## Transition status\n\n"
    "| Rule | Enforced by | State |\n|---|---|---|\n"
    "| Marks | B003 | planned |\n| Style guard | B004 | in progress |\n\n"
    "## Next section\n"
)


def table_problems(*, text: str) -> list[str]:
    """Return one message per fault of the Transition status table, if there is one."""
    if TABLE_HEADING not in text:
        return []
    start = text.index(TABLE_HEADING)
    end = text.find("\n## ", start + 1)
    body = text[start:] if end == -1 else text[start:end]
    rows = [
        [cell.strip() for cell in line.strip().strip("|").split("|")]
        for line in body.splitlines()
        if line.startswith("|")
    ][2:]  # the header and the separator line
    if not rows:
        return ["the table has no rows: delete it"]
    found = []
    for row in rows:
        if len(row) != 3:  # rule, enforced by, state
            found.append(f"row {row[0]!r} does not have three cells")
            continue
        if not BRANCH.search(row[1]):
            found.append(f"row {row[0]!r} names no branch")
        if row[2] not in STATES:
            found.append(f"row {row[0]!r} has the state {row[2]!r}")
    return found


@pytest.mark.infrastructure
def test_the_standard_is_tracked_at_the_root(
    tracked_text_files: dict[str, str],
) -> None:
    """The root ``PYTEST.md`` exists and is not empty."""
    # Arrange
    texts = tracked_text_files

    # Act
    text = texts.get(STANDARD, "")

    # Assert
    assert text.startswith("# ")


@pytest.mark.infrastructure
def test_claude_md_names_the_standard_and_does_not_repeat_its_rules(
    tracked_text_files: dict[str, str],
) -> None:
    """``CLAUDE.md`` points to ``PYTEST.md`` and holds none of the mark rules."""
    # Arrange
    text = tracked_text_files[CLAUDE]

    # Act
    repeated = [mark for mark in MARKS if mark in text]

    # Assert
    assert STANDARD in text
    assert repeated == []


@pytest.mark.infrastructure
def test_claude_md_does_not_name_the_merged_test_folders(
    tracked_text_files: dict[str, str],
) -> None:
    """``CLAUDE.md`` names ``tests/infrastructure``, not the folders it replaced."""
    # Arrange
    text = tracked_text_files[CLAUDE]

    # Act
    old = OLD_FOLDERS.findall(text)

    # Assert
    assert old == []


@pytest.mark.infrastructure
def test_claude_md_records_the_arrange_act_assert_exception(
    tracked_text_files: dict[str, str],
) -> None:
    """The comment rule of ``CLAUDE.md`` has the labelled comments as an exception."""
    # Arrange
    text = tracked_text_files[CLAUDE]

    # Act
    mentioned = "Arrange/Act/Assert" in text

    # Assert
    assert mentioned


@pytest.mark.infrastructure
def test_the_standard_states_the_rule_for_changed_modules(
    tracked_text_files: dict[str, str],
) -> None:
    """Section 8 says to run the behavior skill after the code is complete."""
    # Arrange
    text = tracked_text_files.get(STANDARD, "")
    start = text.find("## 8. Behavior files")
    end = text.find("\n## 9.", start + 1)
    section = text[start:end] if start != -1 else ""

    # Act
    found = [
        phrase
        for phrase in (SKILL, "after the code is complete", "diff")
        if phrase not in section
    ]

    # Assert
    assert found == []


@pytest.mark.infrastructure
def test_the_transition_table_of_the_standard_is_well_formed(
    tracked_text_files: dict[str, str],
) -> None:
    """While the table exists every row names a branch and a state."""
    # Arrange
    text = tracked_text_files.get(STANDARD, "")

    # Act
    found = table_problems(text=text)

    # Assert
    assert found == []


@pytest.mark.infrastructure
def test_table_problems_accepts_a_good_table_and_a_text_without_one() -> None:
    """A complete table, or no table at all, has no problem."""
    # Arrange
    without = "# Standard\n\nText.\n"

    # Act
    good = table_problems(text=GOOD_TABLE)
    none = table_problems(text=without)

    # Assert
    assert good == []
    assert none == []


@pytest.mark.infrastructure
def test_table_problems_reports_an_empty_table() -> None:
    """A table without rows must be deleted."""
    # Arrange
    text = "## Transition status\n\n| Rule | Enforced by | State |\n|---|---|---|\n"

    # Act
    found = table_problems(text=text)

    # Assert
    assert found == ["the table has no rows: delete it"]


@pytest.mark.infrastructure
def test_table_problems_reports_a_row_without_branch_or_with_a_wrong_state() -> None:
    """Every row needs a branch and a known state."""
    # Arrange
    text = GOOD_TABLE.replace("B003", "soon").replace("in progress", "half done")

    # Act
    found = table_problems(text=text)

    # Assert
    assert found == [
        "row 'Marks' names no branch",
        "row 'Style guard' has the state 'half done'",
    ]


@pytest.mark.infrastructure
def test_table_problems_reports_a_row_with_the_wrong_number_of_cells() -> None:
    """A row must have exactly three cells."""
    # Arrange
    text = GOOD_TABLE.replace("| Marks | B003 | planned |", "| Marks | B003 |")

    # Act
    found = table_problems(text=text)

    # Assert
    assert found == ["row 'Marks' does not have three cells"]
