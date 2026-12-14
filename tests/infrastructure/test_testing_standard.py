"""Unit tests: the root ``PYTEST.md`` is the testing standard and the documents name it.

They read the tracked files through ``tracked_text_files`` and check that the Transition
status table of ``PYTEST.md`` is gone. Mark names are built by concatenation, so
this file never matches the check it makes on ``CLAUDE.md``.
"""

# Standard libraries
import json
import re

# Third-party packages
import pytest

# Local application
# None

STANDARD = "PYTEST.md"
CLAUDE = "CLAUDE.md"
MARKS = tuple(
    "@pytest.mark." + name for name in ("unit", "integration", "bdd")
)  # CLAUDE.md must not repeat the rules the standard holds
# Built by concatenation so that this file never matches its own check.
OLD_FOLDERS = re.compile("tests/" + "repository|tests/" + "infra(?!structure)")
TABLE_HEADING = "## Transition " + "status"
TABLE_ANCHOR = "(#transition-" + "status)"
SKILL = "/pytest extract-behavior"
# Built by concatenation so that this file never names the removed skill.
REMOVED_SKILL = "extract-python" + "-behavior"
SETTINGS = ".claude/settings.json"
# The plugin switches of feature 014 (its contracts/plugin-settings.md).
PLUGIN_SWITCHES = {
    "ecc@ecc": False,
    "gitlab@anthropic-plugin-directory": False,
    "git-pr-workflows@claude-code-workflows": False,
    "feature-dev@anthropic-plugin-directory": False,
    "unit-testing@claude-code-workflows": False,
    "developer-essentials@claude-code-workflows": False,
    "comprehensive-review@claude-code-workflows": False,
    "tui-master@claude-plugin-marketplace": False,
    "python-development@claude-code-workflows": False,
    "modern-python@trailofbits": True,
    "pr-review-toolkit@anthropic-plugin-directory": True,
    "skill-creator@anthropic-plugin-directory": True,
}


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
def test_the_standard_has_no_transition_table_or_link(
    tracked_text_files: dict[str, str],
) -> None:
    """The transition ended with feature 013: no table, no heading, no link."""
    # Arrange
    text = tracked_text_files.get(STANDARD, "")

    # Act
    left = [name for name in (TABLE_HEADING, TABLE_ANCHOR) if name in text]

    # Assert
    assert left == []


@pytest.mark.infrastructure
def test_no_tracked_file_outside_specs_names_the_removed_skill(
    tracked_text_files: dict[str, str],
) -> None:
    """Show that only the specifications still name the removed behavior skill."""
    # Arrange
    texts = tracked_text_files

    # Act
    found = sorted(
        name
        for name, text in texts.items()
        if not name.startswith("specs/") and REMOVED_SKILL in text
    )

    # Assert
    assert found == []


@pytest.mark.infrastructure
def test_the_project_settings_hold_the_plugin_switches(
    tracked_text_files: dict[str, str],
) -> None:
    """Show that the settings switch the unused plugins off and keep three on."""
    # Arrange
    text = tracked_text_files.get(SETTINGS, "{}")

    # Act
    switches = json.loads(text).get("enabledPlugins", {})

    # Assert
    assert switches == PLUGIN_SWITCHES
