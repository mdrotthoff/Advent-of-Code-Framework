"""Unit tests: version arithmetic, the summary, the entry, the checks and the arguments.

Every string that matches a scan pattern is built at run time, never written as a
literal, so this file never matches itself.
"""

# Standard libraries
import datetime as dt
from pathlib import Path

# Third-party packages
import pytest
import time_machine

# Local application
from tools import release

COOKIE = "session=" + "ab" * 10
GOOD_SUMMARY = "### Added\n- one\n- two\n\n### Fixed\n- three\n"


# ------------------------------------------------------------------ version arithmetic


@pytest.mark.unit
@pytest.mark.parametrize(
    ("current", "bump", "expected"),
    [
        ("0.3.0", "minor", "0.4.0"),
        ("0.3.4", "minor", "0.4.0"),
        ("0.3.4", "patch", "0.3.5"),
        ("0.3.4", "major", "1.0.0"),
        ("1.2.3", "major", "2.0.0"),
        ("1.2.3", "minor", "1.3.0"),
        ("0.9.9", "minor", "0.10.0"),
    ],
)
def test_each_bump_kind_resets_the_lower_numbers(
    current: str, bump: str, expected: str
) -> None:
    """Show that each bump kind resets the lower numbers."""
    # Act / Assert
    assert release.next_version(current=current, bump=bump) == expected


@pytest.mark.unit
@pytest.mark.parametrize(
    "current", ["0.3", "v0.3.0", "0.3.0rc1", "", "01.2.3", "1.2.3.4"]
)
def test_a_current_version_that_is_not_three_numbers_is_refused(current: str) -> None:
    """Show that a current version that is not three numbers is refused."""
    # Act / Assert
    with pytest.raises(release.ReleaseError, match="version"):
        release.next_version(current=current, bump="minor")


@pytest.mark.unit
def test_an_unknown_bump_kind_is_refused() -> None:
    """Show that an unknown bump kind is refused."""
    # Act / Assert
    with pytest.raises(release.ReleaseError, match="bump"):
        release.next_version(current="0.3.0", bump="huge")


# ----------------------------------------------------------------------- the summary


@pytest.mark.unit
def test_a_good_summary_is_accepted_and_returned_without_outer_blank_lines() -> None:
    """Show that a good summary is accepted and returned without outer blank lines."""
    # Act / Assert
    assert (
        release.read_summary(text="\n" + GOOD_SUMMARY + "\n\n") == GOOD_SUMMARY.strip()
    )


@pytest.mark.unit
def test_a_bullet_may_continue_on_an_indented_line() -> None:
    """Show that a bullet may continue on an indented line."""
    # Arrange
    text = "### Changed\n- a long entry\n  that goes on\n"

    # Act / Assert
    assert release.read_summary(text=text) == text.strip()


@pytest.mark.unit
@pytest.mark.parametrize(
    ("text", "reason"),
    [
        ("", "empty"),
        ("   \n\n", "empty"),
        ("- a bullet without a heading\n", "heading"),
        ("### Misc\n- x\n", "heading"),
        ("## Added\n- x\n", "heading"),
        ("### Added\n", "bullet"),
        ("### Added\n### Fixed\n- x\n", "bullet"),
        ("### Added\nA paragraph, not a bullet.\n", "bullet"),
        ("### Added\n- \n", "bullet"),
    ],
)
def test_a_summary_that_breaks_the_layout_is_refused(text: str, reason: str) -> None:
    """Show that a summary that breaks the layout is refused."""
    # Act / Assert
    with pytest.raises(release.ReleaseError, match=reason):
        release.read_summary(text=text)


@pytest.mark.unit
def test_a_summary_with_token_like_text_is_refused_naming_the_pattern_only() -> None:
    """Show that a summary with token like text is refused naming the pattern only."""
    # Act / Assert
    with pytest.raises(release.ReleaseError) as caught:
        release.read_summary(text="### Added\n- " + COOKIE + "\n")

    assert "session cookie" in str(caught.value)
    assert COOKIE not in str(caught.value)


# ------------------------------------------------------------------------- the entry


@pytest.mark.unit
def test_the_entry_has_a_dated_heading_a_blank_line_and_the_body() -> None:
    """Show that the entry has a dated heading a blank line and the body."""
    # Act
    entry = release.render_entry(
        version="0.4.0", date="2026-12-01", body="### Added\n- x"
    )

    # Assert
    assert entry == "## [0.4.0] - 2026-12-01\n\n### Added\n- x\n"


@pytest.mark.unit
def test_the_entry_goes_above_the_newest_entry_with_one_blank_line_between() -> None:
    """Show that the entry goes above the newest entry with one blank line between."""
    # Arrange
    log = "# Changelog\n\nIntro.\n\n## [0.3.0] - 2026-11-28\n\n### Added\n- old\n"
    entry = "## [0.4.0] - 2026-12-01\n\n### Added\n- new\n"

    # Act / Assert
    assert release.insert_entry(changelog=log, entry=entry) == (
        "# Changelog\n\nIntro.\n\n"
        "## [0.4.0] - 2026-12-01\n\n### Added\n- new\n\n"
        "## [0.3.0] - 2026-11-28\n\n### Added\n- old\n"
    )


@pytest.mark.unit
def test_the_entry_is_appended_when_the_log_has_no_entry_yet() -> None:
    """Show that the entry is appended when the log has no entry yet."""
    # Arrange
    entry = "## [0.1.0] - 2026-11-07\n\n### Added\n- first\n"

    # Act / Assert
    assert release.insert_entry(changelog="# Changelog\n", entry=entry) == (
        "# Changelog\n\n" + entry
    )


@pytest.mark.unit
def test_the_entries_are_read_newest_first() -> None:
    """Show that the entries are read newest first."""
    # Arrange
    log = (
        "# Changelog\n\n## [0.4.0] - 2026-12-01\n\n- x\n\n"
        "## [0.3.0] - 2026-11-28\n\n- y\n"
    )

    # Act / Assert
    assert release.entries(changelog=log) == [
        ("0.4.0", "2026-12-01"),
        ("0.3.0", "2026-11-28"),
    ]


@pytest.mark.unit
def test_a_malformed_entry_heading_is_refused() -> None:
    """Show that a malformed entry heading is refused."""
    # Act / Assert
    with pytest.raises(release.ReleaseError, match=r"CHANGELOG\.md"):
        release.entries(changelog="## [0.4] - soon\n")


# ------------------------------------------------------ reading and setting versions


@pytest.mark.unit
def test_the_version_is_read_from_the_about_module() -> None:
    """Show that the version is read from the about module."""
    # Act / Assert
    assert release.about_version(text='NAME = "x"\nVERSION = "0.3.0"\n') == "0.3.0"


@pytest.mark.unit
def test_an_about_module_without_a_version_is_refused() -> None:
    """Show that an about module without a version is refused."""
    # Act / Assert
    with pytest.raises(release.ReleaseError, match=r"_about\.py"):
        release.about_version(text='NAME = "x"\n')


@pytest.mark.unit
def test_only_the_version_line_of_the_about_module_changes() -> None:
    """Show that only the version line of the about module changes."""
    # Arrange
    text = '"""Doc."""\n\nNAME = "x"\nVERSION = "0.3.0"\n'

    # Act / Assert
    assert release.set_about_version(text=text, new="0.4.0") == text.replace(
        "0.3.0", "0.4.0"
    )


@pytest.mark.unit
def test_only_the_project_table_version_changes() -> None:
    """Show that only the project table version changes."""
    # Arrange
    text = (
        '[project]\nname = "x"\nversion = "0.3.0"\n\n[tool.other]\nversion = "9.9.9"\n'
    )

    # Act
    changed = release.set_project_version(text=text, new="0.4.0")

    # Assert
    assert changed == text.replace('version = "0.3.0"', 'version = "0.4.0"')
    assert 'version = "9.9.9"' in changed


@pytest.mark.unit
def test_a_project_file_without_a_project_version_is_refused() -> None:
    """Show that a project file without a project version is refused."""
    # Act / Assert
    with pytest.raises(release.ReleaseError, match=r"pyproject\.toml"):
        release.set_project_version(
            text='[tool.other]\nversion = "9.9.9"\n', new="0.4.0"
        )


@pytest.mark.unit
def test_the_project_version_is_read_from_the_project_table() -> None:
    """Show that the project version is read from the project table."""
    # Arrange
    text = '[project]\nname = "x"\nversion = "0.3.0"\n\n[tool.o]\nversion = "9"\n'

    # Act / Assert
    assert release.project_version(text=text) == "0.3.0"


# ----------------------------------------------------------------------- the checks


@pytest.mark.unit
def test_matching_versions_and_change_log_pass_the_check() -> None:
    """Show that matching versions and change log pass the check."""
    # Act / Assert
    release.check_versions(about="0.3.0", project="0.3.0", lock="0.3.0", top="0.3.0")


@pytest.mark.unit
def test_differing_versions_are_refused_with_all_three_values() -> None:
    """Show that differing versions are refused with all three values."""
    # Act / Assert
    with pytest.raises(release.ReleaseError) as caught:
        release.check_versions(
            about="0.3.0", project="0.3.1", lock="0.2.0", top="0.3.0"
        )

    message = str(caught.value)
    assert message.startswith("V1:")
    assert "_about.py=0.3.0" in message
    assert "pyproject.toml=0.3.1" in message
    assert "uv.lock=0.2.0" in message


@pytest.mark.unit
def test_a_change_log_whose_newest_entry_is_not_the_version_is_refused() -> None:
    """Show that a change log whose newest entry is not the version is refused."""
    # Act / Assert
    with pytest.raises(release.ReleaseError, match=r"V2:.*0\.2\.0.*0\.3\.0"):
        release.check_versions(
            about="0.3.0", project="0.3.0", lock="0.3.0", top="0.2.0"
        )


@pytest.mark.unit
def test_a_change_log_without_entries_is_refused() -> None:
    """Show that a change log without entries is refused."""
    # Act / Assert
    with pytest.raises(release.ReleaseError, match="V2"):
        release.check_versions(about="0.3.0", project="0.3.0", lock="0.3.0", top=None)


@pytest.mark.unit
@pytest.mark.parametrize("date", ["2026-11-28", "2026-12-01", "2027-01-01"])
def test_a_date_on_or_after_the_previous_entry_is_accepted(date: str) -> None:
    """Show that a date on or after the previous entry is accepted."""
    # Act / Assert
    release.check_date(date=date, previous="2026-11-28")


@pytest.mark.unit
@pytest.mark.parametrize("date", ["2026-11-27", "2025-01-01"])
def test_a_date_before_the_previous_entry_is_refused(date: str) -> None:
    """Show that a date before the previous entry is refused."""
    # Act / Assert
    with pytest.raises(release.ReleaseError, match="before"):
        release.check_date(date=date, previous="2026-11-28")


@pytest.mark.unit
@pytest.mark.parametrize("date", ["", "tomorrow", "2026-13-01", "2026-2-3", "20261201"])
def test_a_date_that_is_not_an_iso_date_is_refused(date: str) -> None:
    """Show that a date that is not an iso date is refused."""
    # Act / Assert
    with pytest.raises(release.ReleaseError, match="date"):
        release.check_date(date=date, previous="2026-11-28")


@pytest.mark.unit
def test_the_default_date_is_today_in_utc() -> None:
    """Show that the default date is today in utc."""
    # Act / Assert
    with time_machine.travel(
        dt.datetime(2026, 12, 1, 23, 30, tzinfo=dt.UTC), tick=False
    ):
        assert release.today() == "2026-12-01"


# --------------------------------------------------------------------- the arguments


@pytest.mark.unit
def test_the_defaults_are_a_minor_bump_and_a_dry_run(tmp_path: Path) -> None:
    """Show that the defaults are a minor bump and a dry run."""
    # Act
    arguments = release.parse_arguments(argv=["--summary", str(tmp_path / "s.md")])

    # Assert
    assert arguments.bump == "minor"
    assert arguments.apply is False
    assert arguments.date is None


@pytest.mark.unit
def test_every_option_is_read(tmp_path: Path) -> None:
    """Show that every option is read."""
    # Act
    arguments = release.parse_arguments(
        argv=[
            "--summary", str(tmp_path / "s.md"),
            "--bump", "patch",
            "--date", "2026-12-01",
            "--repo", str(tmp_path),
            "--apply",
        ]
    )  # fmt: skip

    # Assert
    assert (arguments.bump, arguments.date, arguments.apply) == (
        "patch",
        "2026-12-01",
        True,
    )
    assert arguments.repo == tmp_path


@pytest.mark.unit
@pytest.mark.parametrize(
    "argv",
    [[], ["--summary"], ["--summary", "s.md", "--bump", "huge"], ["--nonsense"]],
)
def test_a_bad_argument_exits_with_status_two(argv: list[str]) -> None:
    """Show that a bad argument exits with status two."""
    # Act / Assert
    assert release.main(argv=argv) == 2


# --------------------------------------------- the project file and the lock file


@pytest.mark.unit
@pytest.mark.parametrize("text", ["[tool.x]\na = 1\n", "not = [valid", ""])
def test_a_project_file_without_a_readable_version_or_name_is_refused(
    text: str,
) -> None:
    """Show that a project file without a readable version or name is refused."""
    # Act / Assert
    with pytest.raises(release.ReleaseError, match=r"pyproject\.toml"):
        release.project_version(text=text)
    with pytest.raises(release.ReleaseError, match=r"pyproject\.toml"):
        release.project_name(text=text)


@pytest.mark.unit
def test_the_project_name_is_read_from_the_project_table() -> None:
    """Show that the project name is read from the project table."""
    # Act / Assert
    assert release.project_name(text='[project]\nname = "demo"\n') == "demo"


LOCK = (
    '[[package]]\nname = "other"\nversion = "1.0.0"\n\n'
    '[[package]]\nname = "demo-framework"\nversion = "0.3.0"\n\n'
    '[[package]]\nname = "no-version"\n'
)


@pytest.mark.unit
@pytest.mark.parametrize(
    ("name", "expected"),
    [
        ("demo-framework", "0.3.0"),
        ("Demo_Framework", "0.3.0"),
        ("demo.framework", "0.3.0"),
        ("other", "1.0.0"),
        ("no-version", "not found"),
        ("absent", "not found"),
    ],
)
def test_the_lock_version_is_found_by_normalised_name(name: str, expected: str) -> None:
    """Show that the lock version is found by normalised name."""
    # Act / Assert
    assert release.lock_version(text=LOCK, name=name) == expected


@pytest.mark.unit
def test_a_lock_file_without_packages_gives_a_note() -> None:
    """Show that a lock file without packages gives a note."""
    # Act / Assert
    assert release.lock_version(text="version = 1\n", name="demo") == "not found"


@pytest.mark.unit
def test_a_lock_file_that_is_not_toml_is_refused() -> None:
    """Show that a lock file that is not toml is refused."""
    # Act / Assert
    with pytest.raises(release.ReleaseError, match=r"uv\.lock"):
        release.lock_version(text="not = [valid", name="demo")


@pytest.mark.unit
def test_a_missing_uv_is_reported(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    """Show that a missing uv is reported."""
    # Arrange
    monkeypatch.setattr(release.shutil, "which", lambda *_args, **_kwargs: None)

    # Act / Assert
    with pytest.raises(release.ReleaseError, match="uv is not on PATH"):
        release.check_lock(repo=tmp_path)


@pytest.mark.unit
def test_a_failing_lock_check_is_reported_with_its_last_line(tmp_path: Path) -> None:
    """Show that a failing lock check is reported with its last line."""
    # Arrange
    (tmp_path / "pyproject.toml").write_text("not = [valid", encoding="utf-8")

    # Act / Assert
    with pytest.raises(release.ReleaseError, match=r"uv lock --check failed: ."):
        release.check_lock(repo=tmp_path)


@pytest.mark.unit
def test_a_failed_atomic_write_leaves_the_file_and_no_temporary_file(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    """Show that a failed atomic write leaves the file and no temporary file."""
    # Arrange
    target = tmp_path / "file.txt"
    target.write_text("old\n", encoding="utf-8")

    def failing(*_args: object, **_kwargs: object) -> None:
        raise OSError(1, "simulated")

    monkeypatch.setattr(release.shutil, "copymode", failing)

    # Act / Assert
    with pytest.raises(OSError, match="simulated"):
        release.write_atomic(path=target, text="new\n")

    assert target.read_text(encoding="utf-8") == "old\n"
    assert sorted(path.name for path in tmp_path.iterdir()) == ["file.txt"]


@pytest.mark.unit
def test_an_atomic_write_replaces_the_text_and_keeps_the_mode(tmp_path: Path) -> None:
    """Show that an atomic write replaces the text and keeps the mode."""
    # Arrange
    target = tmp_path / "file.txt"
    target.write_text("old\n", encoding="utf-8")
    target.chmod(0o640)

    # Act
    release.write_atomic(path=target, text="new\n")

    # Assert
    assert target.read_text(encoding="utf-8") == "new\n"
    assert target.stat().st_mode & 0o777 == 0o640
    assert sorted(path.name for path in tmp_path.iterdir()) == ["file.txt"]


LOCK_SAME_VERSION = (
    '[[package]]\nname = "other"\nversion = "0.3.0"\nsource = { registry = "x" }\n\n'
    '[[package]]\nname = "demo-framework"\nversion = "0.3.0"\n'
    'source = { editable = "." }\n'
)


@pytest.mark.unit
@pytest.mark.parametrize("name", ["demo-framework", "Demo_Framework", "demo.framework"])
def test_only_the_project_entry_of_the_lock_file_changes(name: str) -> None:
    """Show that only the project entry of the lock file changes."""
    # Act
    changed = release.set_lock_version(text=LOCK_SAME_VERSION, name=name, new="0.4.0")

    # Assert
    assert changed == LOCK_SAME_VERSION.replace(
        'name = "demo-framework"\nversion = "0.3.0"',
        'name = "demo-framework"\nversion = "0.4.0"',
    )
    assert release.lock_version(text=changed, name="other") == "0.3.0"


@pytest.mark.unit
@pytest.mark.parametrize(
    "text",
    [
        pytest.param('[[package]]\nname = "other"\nversion = "1.0.0"\n', id="no-entry"),
        pytest.param(
            '[[package]]\nname = "demo-framework"\nversion = "0.3.0"\n\n'
            '[[package]]\nname = "demo-framework"\nversion = "0.3.0"\n',
            id="two-entries",
        ),
        pytest.param(
            '[[package]]\nname = "demo-framework"\nsource = "x"\n', id="no-version"
        ),
        pytest.param("not = [valid", id="not-toml"),
    ],
)
def test_a_lock_file_without_one_project_entry_is_refused(text: str) -> None:
    """Show that a lock file without exactly one project entry is refused."""
    # Act / Assert
    with pytest.raises(release.ReleaseError, match=r"uv\.lock"):
        release.set_lock_version(text=text, name="demo-framework", new="0.4.0")
