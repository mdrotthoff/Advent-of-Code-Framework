"""Unit tests: the constitution carries the amendments of features 012 and 013.

They read the tracked ``.specify/memory/constitution.md``. The version is checked as
"at least 4.2.1" so that the next amendment does not break the test. Feature 012 changed
the publishing bullet; feature 013 (version 4.0.0) moved the testing rules to the root
``PYTEST.md`` and added a transitional clause, which its close-out (version 4.0.1)
deleted. Phrases that must not appear are built by
concatenation, so this file never matches itself.
"""

# Standard libraries
import re

# Third-party packages
import pytest

# Local application
# None

CONSTITUTION = ".specify/memory/constitution.md"
MINIMUM_VERSION = (4, 2, 1)
RATIFIED = "**Ratified**: 2026-11-07"
BULLET = (
    "The distribution is built explicitly, locally or by the manual CI job of this "
    "project. It MAY be published, by that job and only after the history audit passes "
    "with no unaccepted finding, to the project's own GitLab package registry. A "
    "second git remote on GitHub MAY receive the code and the tags, by an approved, "
    "hand-run push that is never forced, only after the history audit passes on the "
    "pushed commit; it copies `main` from GitLab and never carries a commit that did "
    "not reach `main` through a merge request. The files that the job published MAY "
    "also be attached, unchanged and with matching hashes, to the GitHub Release of "
    "their tag, by an approved, hand-run upload after the install check; nothing is "
    "built for GitHub and no tag is created there. Publishing a distribution to any "
    "registry other than the project's own GitLab package registry requires its own "
    "amendment."
)
# The closing sentences of 3.0.0 and 3.1.0, built from pieces.
OLD_TEXTS = (
    "publishing it to a registry " + "requires its own amendment or decision",
    "publishing to any other registry or " + "remote requires its own amendment",
)
SYNC_REPORT = "Sync Impact " + "Report"
# The transitional clause of 4.0.0, built from pieces; the close-out deleted it.
TRANSITIONAL = "Transitional " + "clause"
# The removed solutions and helpers (feature 014, version 4.1.0), built from pieces.
REMOVED_PHRASES = (
    "`src/" + "aoc`",
    "`src/" + "utils`",
    "`aoc` " + "\u2013",
    "`utils` " + "\u2013",
)
# The supported versions (feature 014, version 4.2.0): two bullets of Additional
# Constraints, and the old Ruff target, built from pieces.
ADDITIONAL_PHRASES = (
    "MUST support Python 3.13, 3.14 and 3.15",
    "The Ruff target is `py313`",
)
OLD_TARGET = "`py3" + "15`"
HOST_PART = "rotthoff"
BULLET_COUNT = 5
PRINCIPLES = ("I", "II", "III", "IV", "V", "VI", "VII", "VIII", "IX")
# Phrases that the amendment of feature 013 puts into three principles (backticks as in
# the text).
REQUIRED_PHRASES = {
    "I": ("tests/aoc_framework", "tests/bdd", "tests/support", "exactly one package"),
    "II": ("Python 3.13, 3.14 and 3.15", "development default"),
    "VI": (
        "Arrange/Act/Assert",
        "structural labels",
        "import sections",
        "# Standard libraries",
        "# Third-party packages",
        "# Local application",
        "# None",
        "`PYTHON.md`",
        "`LOGGING.md`",
        "approved merge request",
    ),
    "VIII": (
        "PYTEST.md",
        "test_<callable>_<condition>_<expected>",
        "`src/aoc_framework` and `tools/`",
        "`infrastructure`",
    ),
}
VERSION_LINE = re.compile(
    r"^\*\*Version\*\*: (\d+)\.(\d+)\.(\d+) \| \*\*Ratified\*\*: (\S+) \| ",
    re.MULTILINE,
)


def version_of(*, text: str) -> tuple[int, int, int] | None:
    """Return the version of the constitution text, or ``None`` without a line."""
    match = VERSION_LINE.search(text)
    if match is None:
        return None
    return int(match.group(1)), int(match.group(2)), int(match.group(3))


def section(*, text: str, heading: str) -> str:
    """Return the text of the ``## heading`` section, up to the next ``## `` heading."""
    start = text.index(f"## {heading}")
    end = text.find("\n## ", start + 1)
    return text[start:] if end == -1 else text[start:end]


def principle(*, text: str, name: str) -> str:
    """Return the text of principle ``name`` (``I`` to ``IX``), or an empty string."""
    match = re.search(
        rf"^### {name}\. .*?(?=^### |^## |\Z)", text, re.MULTILINE | re.DOTALL
    )
    return "" if match is None else match.group(0)


def bullets(*, text: str) -> list[str]:
    """Return the list items of a section, wrapped lines joined and spaces collapsed."""
    items: list[str] = []
    for line in text.splitlines():
        if line.startswith("- "):
            items.append(line[2:].strip())
        elif items and line.startswith("  ") and line.strip():
            items[-1] += " " + line.strip()
    return [" ".join(item.split()) for item in items]


def problems(*, text: str) -> list[str]:
    """Return one message per way the constitution text misses the amendment."""
    found = []
    version = version_of(text=text)
    if version is None or version < MINIMUM_VERSION:
        found.append("the version is below 4.2.1")
    if RATIFIED not in text:
        found.append("the ratification date changed")
    items = bullets(text=section(text=text, heading="Additional Constraints"))
    if len(items) != BULLET_COUNT:
        found.append(f"Additional Constraints has {len(items)} bullets, not 5")
    found += [
        f"Additional Constraints lacks {phrase!r}"
        for phrase in ADDITIONAL_PHRASES
        if not any(phrase in item for item in items)
    ]
    if OLD_TARGET in text:
        found.append("the old Ruff target is still there")
    if BULLET not in items:
        found.append("the amended publishing bullet is missing or differs")
    joined = " ".join(text.split())
    if any(old in joined for old in OLD_TEXTS):
        found.append("the old publishing sentence is still there")
    found += [
        f"the removed folder text {old!r} is still there"
        for old in REMOVED_PHRASES
        if old in text
    ]
    if TRANSITIONAL in text:
        found.append("the transitional clause is still there")
    if SYNC_REPORT in text:
        found.append("a Sync Impact Report comment is left in the file")
    found += [
        f"Principle {name} is missing"
        for name in PRINCIPLES
        if not re.search(rf"^### {name}\. ", text, re.MULTILINE)
    ]
    found += [
        f"Principle {name} lacks {phrase!r}"
        for name, phrases in REQUIRED_PHRASES.items()
        for phrase in phrases
        if phrase not in principle(text=text, name=name)
    ]
    return found


def phrases(*, name: str) -> str:
    """Return the phrases that principle ``name`` must hold, joined by spaces."""
    return " ".join(REQUIRED_PHRASES.get(name, ()))


def good_text(*, version: str = "4.2.1", bullet: str = BULLET) -> str:
    """Return a made-up constitution that satisfies every assertion."""
    principles = "\n".join(
        f"### {name}. Principle {name}\nText. {phrases(name=name)}\n"
        for name in PRINCIPLES
    )
    wrapped = bullet.replace("manual CI job of", "manual CI job of\n  ", 1)
    others = "\n".join(
        f"- Other bullet {number}." for number in range(BULLET_COUNT - 2)
    )
    others += "\n- " + " ".join(ADDITIONAL_PHRASES) + "."
    return (
        f"## Core Principles\n\n{principles}\n## Additional Constraints\n\n{others}\n"
        f"- {wrapped}\n\n## Development Workflow\n\n- Text.\n\n"
        f"**Version**: {version} | {RATIFIED} | **Last Amended**: 2026-11-28\n"
    )


@pytest.mark.infrastructure
def test_the_constitution_carries_the_current_amendments(
    tracked_text_files: dict[str, str],
) -> None:
    """Show that the constitution carries the current amendments."""
    # Act / Assert
    assert problems(text=tracked_text_files[CONSTITUTION]) == []


@pytest.mark.infrastructure
def test_a_good_text_has_no_problem() -> None:
    """Show that a good text has no problem."""
    # Act / Assert
    assert problems(text=good_text()) == []


@pytest.mark.infrastructure
def test_a_later_version_is_accepted() -> None:
    """Show that a later version is accepted."""
    # Act / Assert
    assert problems(text=good_text(version="4.2.1")) == []


@pytest.mark.infrastructure
def test_the_version_before_the_amendment_is_reported() -> None:
    """Show that the version before the amendment is reported."""
    # Act / Assert
    assert problems(text=good_text(version="4.1.0")) == ["the version is below 4.2.1"]


@pytest.mark.infrastructure
def test_a_missing_version_line_is_reported() -> None:
    """Show that a missing version line is reported."""
    # Arrange
    text = good_text().replace("**Version**", "**Release**")

    # Act / Assert
    assert "the version is below 4.2.1" in problems(text=text)


@pytest.mark.infrastructure
def test_a_changed_ratification_date_is_reported() -> None:
    """Show that a changed ratification date is reported."""
    # Arrange
    text = good_text().replace(RATIFIED, "**Ratified**: 2026-12-01")

    # Act / Assert
    assert "the ratification date changed" in problems(text=text)


@pytest.mark.infrastructure
def test_the_old_bullet_instead_of_the_new_one_is_reported() -> None:
    """Show that the old bullet instead of the new one is reported."""
    # Arrange
    old = "The distribution is built explicitly and locally; " + OLD_TEXTS[0] + "."
    text = good_text(bullet=old)

    # Act
    found = problems(text=text)

    # Assert
    assert "the amended publishing bullet is missing or differs" in found
    assert "the old publishing sentence is still there" in found


@pytest.mark.infrastructure
def test_the_bullet_of_3_1_0_is_reported() -> None:
    """Show that the bullet of 3 1 0 is reported."""
    # Arrange
    old = (
        "The distribution is built explicitly, locally or by the manual CI job of this "
        "project. It MAY be published, by that job and only after the history audit "
        "passes with no unaccepted finding, to the project's own GitLab package "
        "registry; " + OLD_TEXTS[1] + "."
    )

    # Act
    found = problems(text=good_text(bullet=old))

    # Assert
    assert "the amended publishing bullet is missing or differs" in found
    assert "the old publishing sentence is still there" in found


@pytest.mark.infrastructure
def test_the_bullet_of_3_2_0_without_the_release_files_is_reported() -> None:
    """Show that the bullet of 3 2 0 without the release files is reported."""
    # Arrange
    start = BULLET.index("The files that the job published")
    end = BULLET.index("Publishing a distribution")
    old = BULLET[:start] + BULLET[end:]

    # Act
    found = problems(text=good_text(bullet=old))

    # Assert
    assert found == ["the amended publishing bullet is missing or differs"]


@pytest.mark.infrastructure
def test_an_extra_or_missing_bullet_is_reported() -> None:
    """Show that an extra or missing bullet is reported."""
    # Arrange
    extra = good_text().replace(
        "## Development Workflow", "- Another.\n\n## Development Workflow"
    )
    fewer = good_text().replace("- Other bullet 0.\n", "")

    # Act / Assert
    assert any("6 bullets" in item for item in problems(text=extra))
    assert any("4 bullets" in item for item in problems(text=fewer))


@pytest.mark.infrastructure
def test_a_host_in_the_publishing_bullet_is_reported() -> None:
    """Show that a host in the publishing bullet is reported."""
    # Arrange
    text = good_text().replace(
        "package registry. A", "package registry on gitlab." + HOST_PART + ".home. A", 1
    )

    # Act
    found = problems(text=text)

    # Assert
    assert "the amended publishing bullet is missing or differs" in found


@pytest.mark.infrastructure
def test_a_sync_impact_report_is_reported() -> None:
    """Show that a sync impact report is reported."""
    # Arrange
    text = "<!-- " + SYNC_REPORT + " -->\n" + good_text()

    # Act / Assert
    assert "a Sync Impact Report comment is left in the file" in problems(text=text)


@pytest.mark.infrastructure
def test_a_transitional_clause_is_reported() -> None:
    """Show that a transitional clause left in the file is reported."""
    # Arrange
    text = good_text() + "- " + TRANSITIONAL + " (until a feature closes).\n"

    # Act / Assert
    assert "the transitional clause is still there" in problems(text=text)


@pytest.mark.infrastructure
def test_a_missing_principle_heading_is_reported() -> None:
    """Show that a missing principle heading is reported."""
    # Arrange
    text = good_text().replace("### IX. Principle IX", "### X. Principle X")

    # Act / Assert
    assert "Principle IX is missing" in problems(text=text)


@pytest.mark.infrastructure
def test_bullets_join_wrapped_lines_and_collapse_white_space() -> None:
    """Show that bullets join wrapped lines and collapse white space."""
    # Arrange
    text = "## S\n\n- first  line\n  continues here\n- second\n\n## T\n- not mine\n"

    # Act / Assert
    assert bullets(text=section(text=text, heading="S")) == [
        "first line continues here",
        "second",
    ]


@pytest.mark.infrastructure
@pytest.mark.parametrize(
    ("name", "phrase"),
    [(name, phrase) for name, items in REQUIRED_PHRASES.items() for phrase in items],
)
def test_problems_a_missing_required_phrase_is_reported(name: str, phrase: str) -> None:
    """Each phrase of the testing amendment is required in its principle."""
    # Arrange
    text = good_text().replace(phrase, "removed", 1)

    # Act
    found = problems(text=text)

    # Assert
    assert f"Principle {name} lacks {phrase!r}" in found


@pytest.mark.infrastructure
def test_principle_returns_one_principle_or_nothing() -> None:
    """The text of one principle stops at the next heading; a missing one is empty."""
    # Arrange
    text = "### I. One\nfirst\n### II. Two\nsecond\n## Next\n"

    # Act
    first = principle(text=text, name="I")
    missing = principle(text=text, name="III")

    # Assert
    assert first == "### I. One\nfirst\n"
    assert missing == ""


@pytest.mark.infrastructure
def test_text_that_still_names_the_removed_folders_is_reported() -> None:
    """Show that text that still names the removed folders is reported."""
    # Arrange
    text = good_text() + "Shared logic goes in " + REMOVED_PHRASES[1] + "."

    # Act / Assert
    assert problems(text=text) == [
        f"the removed folder text {REMOVED_PHRASES[1]!r} is still there"
    ]


@pytest.mark.infrastructure
def test_the_old_ruff_target_is_reported() -> None:
    """Show that the old Ruff target is reported."""
    # Arrange
    text = good_text() + f"The Ruff target is {OLD_TARGET}."

    # Act / Assert
    assert problems(text=text) == ["the old Ruff target is still there"]


@pytest.mark.infrastructure
def test_a_missing_supported_versions_bullet_is_reported() -> None:
    """Show that a missing supported versions bullet is reported."""
    # Arrange
    text = good_text().replace(ADDITIONAL_PHRASES[0], "MUST support Python")

    # Act
    found = problems(text=text)

    # Assert
    assert found == [f"Additional Constraints lacks {ADDITIONAL_PHRASES[0]!r}"]
