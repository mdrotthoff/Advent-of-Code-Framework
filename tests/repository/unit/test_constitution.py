"""Unit tests: the constitution carries the amendments of feature 012 (version 3.3.0).

They read the tracked ``.specify/memory/constitution.md``. The version is checked as
"at least 3.3.0" so that the next amendment does not break the test; that only the
publishing bullet and the version line differ from 3.2.0 is checked once by hand when
the amendment is made. Phrases that must not appear
are built by concatenation, so this file never matches itself.
"""

import re

import pytest

CONSTITUTION = ".specify/memory/constitution.md"
MINIMUM_VERSION = (3, 3, 0)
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
HOST_PART = "rotthoff"
BULLET_COUNT = 5
PRINCIPLES = ("I", "II", "III", "IV", "V", "VI", "VII", "VIII", "IX")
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
        found.append("the version is below 3.3.0")
    if RATIFIED not in text:
        found.append("the ratification date changed")
    items = bullets(text=section(text=text, heading="Additional Constraints"))
    if len(items) != BULLET_COUNT:
        found.append(f"Additional Constraints has {len(items)} bullets, not 5")
    if BULLET not in items:
        found.append("the amended publishing bullet is missing or differs")
    joined = " ".join(text.split())
    if any(old in joined for old in OLD_TEXTS):
        found.append("the old publishing sentence is still there")
    if SYNC_REPORT in text:
        found.append("a Sync Impact Report comment is left in the file")
    found += [
        f"Principle {name} is missing"
        for name in PRINCIPLES
        if not re.search(rf"^### {name}\. ", text, re.MULTILINE)
    ]
    return found


def good_text(*, version: str = "3.3.0", bullet: str = BULLET) -> str:
    """Return a made-up constitution that satisfies every assertion."""
    principles = "\n".join(
        f"### {name}. Principle {name}\nText.\n" for name in PRINCIPLES
    )
    wrapped = bullet.replace("manual CI job of", "manual CI job of\n  ", 1)
    others = "\n".join(
        f"- Other bullet {number}." for number in range(BULLET_COUNT - 1)
    )
    return (
        f"## Core Principles\n\n{principles}\n## Additional Constraints\n\n{others}\n"
        f"- {wrapped}\n\n## Development Workflow\n\n- Text.\n\n"
        f"**Version**: {version} | {RATIFIED} | **Last Amended**: 2026-11-28\n"
    )


@pytest.mark.unit
def test_the_constitution_carries_the_amendment_of_feature_012(
    tracked_text_files: dict[str, str],
) -> None:
    assert problems(text=tracked_text_files[CONSTITUTION]) == []


@pytest.mark.unit
def test_a_good_text_has_no_problem() -> None:
    assert problems(text=good_text()) == []


@pytest.mark.unit
def test_a_later_version_is_accepted() -> None:
    assert problems(text=good_text(version="4.0.2")) == []


@pytest.mark.unit
def test_the_version_before_the_amendment_is_reported() -> None:
    assert problems(text=good_text(version="3.2.0")) == ["the version is below 3.3.0"]


@pytest.mark.unit
def test_a_missing_version_line_is_reported() -> None:
    text = good_text().replace("**Version**", "**Release**")

    assert "the version is below 3.3.0" in problems(text=text)


@pytest.mark.unit
def test_a_changed_ratification_date_is_reported() -> None:
    text = good_text().replace(RATIFIED, "**Ratified**: 2026-12-01")

    assert "the ratification date changed" in problems(text=text)


@pytest.mark.unit
def test_the_old_bullet_instead_of_the_new_one_is_reported() -> None:
    old = "The distribution is built explicitly and locally; " + OLD_TEXTS[0] + "."
    text = good_text(bullet=old)

    found = problems(text=text)

    assert "the amended publishing bullet is missing or differs" in found
    assert "the old publishing sentence is still there" in found


@pytest.mark.unit
def test_the_bullet_of_3_1_0_is_reported() -> None:
    old = (
        "The distribution is built explicitly, locally or by the manual CI job of this "
        "project. It MAY be published, by that job and only after the history audit "
        "passes with no unaccepted finding, to the project's own GitLab package "
        "registry; " + OLD_TEXTS[1] + "."
    )

    found = problems(text=good_text(bullet=old))

    assert "the amended publishing bullet is missing or differs" in found
    assert "the old publishing sentence is still there" in found


@pytest.mark.unit
def test_the_bullet_of_3_2_0_without_the_release_files_is_reported() -> None:
    start = BULLET.index("The files that the job published")
    end = BULLET.index("Publishing a distribution")
    old = BULLET[:start] + BULLET[end:]

    found = problems(text=good_text(bullet=old))

    assert found == ["the amended publishing bullet is missing or differs"]


@pytest.mark.unit
def test_an_extra_or_missing_bullet_is_reported() -> None:
    extra = good_text().replace(
        "## Development Workflow", "- Another.\n\n## Development Workflow"
    )
    fewer = good_text().replace("- Other bullet 0.\n", "")

    assert any("6 bullets" in item for item in problems(text=extra))
    assert any("4 bullets" in item for item in problems(text=fewer))


@pytest.mark.unit
def test_a_host_in_the_publishing_bullet_is_reported() -> None:
    text = good_text().replace(
        "package registry. A", "package registry on gitlab." + HOST_PART + ".home. A", 1
    )

    found = problems(text=text)

    assert "the amended publishing bullet is missing or differs" in found


@pytest.mark.unit
def test_a_sync_impact_report_is_reported() -> None:
    text = "<!-- " + SYNC_REPORT + " -->\n" + good_text()

    assert "a Sync Impact Report comment is left in the file" in problems(text=text)


@pytest.mark.unit
def test_a_missing_principle_heading_is_reported() -> None:
    text = good_text().replace("### IX. Principle IX", "### X. Principle X")

    assert "Principle IX is missing" in problems(text=text)


@pytest.mark.unit
def test_bullets_join_wrapped_lines_and_collapse_white_space() -> None:
    text = "## S\n\n- first  line\n  continues here\n- second\n\n## T\n- not mine\n"

    assert bullets(text=section(text=text, heading="S")) == [
        "first line continues here",
        "second",
    ]
