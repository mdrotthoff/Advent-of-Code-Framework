"""Integration tests: the script against a temporary repository with a real lock file.

The repository comes from ``tests/tools/release/conftest.py``: the four files the script
edits, a lock file made offline by ``uv``, and one commit. Nothing touches the real
repository. Token-like text is built at run time.
"""

# Standard libraries
import runpy
import stat
import subprocess
import tomllib
from pathlib import Path

# Third-party packages
import pytest

# Local application
from tests.support.tools_release import Project
from tests.support.tools_snapshot import Kit
from tools import release

COOKIE = "session=" + "ab" * 10
DATE = "2026-12-01"
EDITED = {
    "src/aoc_framework/_about.py",
    "pyproject.toml",
    "uv.lock",
    "CHANGELOG.md",
}


def run(project: Project, *extra: str, apply: bool = False) -> int:
    """Run the script's ``main`` against ``project`` with the fixed date."""
    argv = [
        "--summary",
        str(project.summary),
        "--repo",
        str(project.repo),
        "--date",
        DATE,
        *extra,
    ]
    if apply:
        argv.append("--apply")
    return release.main(argv=argv)


def lock_version(project: Project) -> str:
    """Return the version of the demo project in its lock file."""
    lock = tomllib.loads(project.read("uv.lock"))
    return next(
        package["version"]
        for package in lock["package"]
        if package["name"] == "demo-framework"
    )


def changed_files(project: Project, kit: Kit) -> set[str]:
    """Return the tracked files that differ from the commit."""
    out = kit.git(project.repo, "status", "--porcelain", "--untracked-files=no")
    return {line[3:] for line in out.splitlines()}


# ------------------------------------------------------------------------- dry run


@pytest.mark.integration
def test_a_dry_run_reports_the_plan_and_writes_nothing(
    project: Project, kit: Kit, capsys: pytest.CaptureFixture[str]
) -> None:
    """Show that a dry run reports the plan and writes nothing."""
    # Arrange
    before = project.snapshot()

    # Act
    status = run(project)

    # Assert
    out = capsys.readouterr().out
    assert status == 0
    assert project.snapshot() == before
    assert changed_files(project, kit) == set()
    assert "dry run" in out
    assert "0.3.0" in out
    assert "0.4.0" in out
    assert f"## [0.4.0] - {DATE}" in out
    assert "- a new capability" in out
    for name in EDITED:
        assert name in out


# --------------------------------------------------------------------------- apply


@pytest.mark.integration
def test_apply_edits_exactly_the_four_files(
    project: Project, kit: Kit, capsys: pytest.CaptureFixture[str]
) -> None:
    """Show that apply edits exactly the four files."""
    # Act
    status = run(project, apply=True)

    # Assert
    assert status == 0
    assert "0.4.0" in capsys.readouterr().out
    assert changed_files(project, kit) == EDITED
    assert 'VERSION = "0.4.0"' in project.read("src/aoc_framework/_about.py")
    pyproject = project.read("pyproject.toml")
    assert 'version = "0.4.0"' in pyproject
    assert 'version = "9.9.9"' in pyproject
    assert lock_version(project) == "0.4.0"
    log = project.read("CHANGELOG.md")
    assert log.index(f"## [0.4.0] - {DATE}") < log.index("## [0.3.0]")
    assert "- a defect" in log
    assert project.leftovers() == []


@pytest.mark.integration
def test_apply_leaves_the_lock_file_consistent(project: Project) -> None:
    """Show that apply leaves the lock file consistent."""
    # Arrange
    run(project, apply=True)

    # Act
    checked = subprocess.run(
        ["uv", "lock", "--check", "--offline"],  # noqa: S607  # uv is found on PATH
        cwd=project.repo,
        capture_output=True,
        check=False,
    )

    # Assert
    assert checked.returncode == 0


@pytest.mark.integration
@pytest.mark.parametrize(
    ("bump", "expected"),
    [("minor", "0.4.0"), ("patch", "0.3.1"), ("major", "1.0.0")],
)
def test_each_bump_kind_is_applied(project: Project, bump: str, expected: str) -> None:
    """Show that each bump kind is applied."""
    # Act / Assert
    assert run(project, "--bump", bump, apply=True) == 0

    assert f'VERSION = "{expected}"' in project.read("src/aoc_framework/_about.py")
    assert lock_version(project) == expected


@pytest.mark.integration
def test_the_default_bump_is_minor(project: Project) -> None:
    """Show that the default bump is minor."""
    # Act / Assert
    assert run(project, apply=True) == 0

    assert lock_version(project) == "0.4.0"


@pytest.mark.integration
def test_the_modes_of_the_edited_files_do_not_change(project: Project) -> None:
    """Show that the modes of the edited files do not change."""
    # Arrange
    before = {
        name: stat.S_IMODE((project.repo / name).stat().st_mode) for name in EDITED
    }
    (project.repo / "CHANGELOG.md").chmod(0o640)
    before["CHANGELOG.md"] = 0o640

    # Act
    run(project, apply=True)

    # Assert
    after = {
        name: stat.S_IMODE((project.repo / name).stat().st_mode) for name in EDITED
    }
    assert after == before


@pytest.mark.integration
def test_untracked_files_do_not_stop_a_release(project: Project, kit: Kit) -> None:
    """Show that untracked files do not stop a release."""
    # Arrange
    kit.write(project.repo / "local" / "notes.md", "scratch\n")
    kit.write(project.repo / "stray.txt", "stray\n")

    # Act / Assert
    assert run(project, apply=True) == 0


# ------------------------------------------------------------------------- rollback


@pytest.mark.integration
def test_a_failing_lock_check_restores_every_file(
    project: Project,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    """Show that a failing lock check restores every file."""
    # Arrange
    before = project.snapshot()

    def failing(*, repo: Path) -> None:
        del repo
        message = "uv lock failed (simulated)"
        raise release.ReleaseError(message)

    monkeypatch.setattr(release, "check_lock", failing)

    # Act
    status = run(project, apply=True)

    # Assert
    assert status == 1
    assert "simulated" in capsys.readouterr().err
    assert project.snapshot() == before
    assert project.leftovers() == []


@pytest.mark.integration
@pytest.mark.parametrize("failing_name", ["pyproject.toml", "CHANGELOG.md"])
def test_a_failing_write_restores_the_files_already_written(
    project: Project,
    monkeypatch: pytest.MonkeyPatch,
    failing_name: str,
    capsys: pytest.CaptureFixture[str],
) -> None:
    """Show that a failing write restores the files already written."""
    # Arrange
    before = project.snapshot()
    real_write = release.write_atomic

    def failing(*, path: Path, text: str) -> None:
        if path.name == failing_name:
            raise OSError(28, "No space left on device")
        real_write(path=path, text=text)

    monkeypatch.setattr(release, "write_atomic", failing)

    # Act
    status = run(project, apply=True)

    # Assert
    assert status == 1
    assert "No space left" in capsys.readouterr().err
    assert project.snapshot() == before
    assert project.leftovers() == []


# ------------------------------------------------------------------------- refusals


def refused(
    project: Project, capsys: pytest.CaptureFixture[str], *extra: str, text: str
) -> None:
    """Assert a refusal: status 1, one line naming ``text``, and no file changed."""
    before = project.snapshot()

    status = run(project, *extra, apply=True)

    err = capsys.readouterr().err
    assert status == 1
    assert text in err
    assert len(err.strip().splitlines()) == 1
    assert project.snapshot() == before


@pytest.mark.integration
def test_a_release_on_main_is_refused(
    project: Project, kit: Kit, capsys: pytest.CaptureFixture[str]
) -> None:
    """Show that a release on main is refused."""
    # Arrange
    kit.git(project.repo, "switch", "-q", "-c", "main")

    # Act / Assert
    refused(project, capsys, text="main")


@pytest.mark.integration
def test_a_release_on_a_detached_head_is_refused(
    project: Project, kit: Kit, capsys: pytest.CaptureFixture[str]
) -> None:
    """Show that a release on a detached head is refused."""
    # Arrange
    kit.git(project.repo, "switch", "-q", "--detach")

    # Act / Assert
    refused(project, capsys, text="detached head")


@pytest.mark.integration
def test_uncommitted_changes_to_tracked_files_are_refused(
    project: Project, kit: Kit, capsys: pytest.CaptureFixture[str]
) -> None:
    """Show that uncommitted changes to tracked files are refused."""
    # Arrange
    kit.write(project.repo / "CHANGELOG.md", project.read("CHANGELOG.md") + "\nextra\n")

    # Act / Assert
    refused(project, capsys, text="uncommitted")


@pytest.mark.integration
def test_staged_changes_are_refused(
    project: Project, kit: Kit, capsys: pytest.CaptureFixture[str]
) -> None:
    """Show that staged changes are refused."""
    # Arrange
    kit.write(project.repo / ".gitignore", "local/\n")
    kit.git(project.repo, "add", ".gitignore")

    # Act / Assert
    refused(project, capsys, text="uncommitted")


@pytest.mark.integration
def test_a_change_log_that_is_behind_the_version_is_refused(
    project: Project, kit: Kit, capsys: pytest.CaptureFixture[str]
) -> None:
    """Show that a change log that is behind the version is refused."""
    # Arrange
    log = project.read("CHANGELOG.md")
    start = log.index("## [0.3.0]")
    end = log.index("## [0.2.0]")
    kit.write(project.repo / "CHANGELOG.md", log[:start] + log[end:])
    kit.git(project.repo, "commit", "-q", "-am", "drop the newest entry")

    # Act / Assert
    refused(project, capsys, text="V2")


@pytest.mark.integration
def test_versions_that_disagree_are_refused(
    project: Project, kit: Kit, capsys: pytest.CaptureFixture[str]
) -> None:
    """Show that versions that disagree are refused."""
    # Arrange
    kit.write(
        project.repo / "pyproject.toml",
        project.read("pyproject.toml").replace(
            'name = "demo-framework"\nversion = "0.3.0"',
            'name = "demo-framework"\nversion = "0.3.1"',
        ),
    )
    kit.git(project.repo, "commit", "-q", "-am", "edit one place only")

    # Act / Assert
    refused(project, capsys, text="V1")


@pytest.mark.integration
def test_a_date_before_the_previous_entry_is_refused(
    project: Project, capsys: pytest.CaptureFixture[str]
) -> None:
    """Show that a date before the previous entry is refused."""
    # Act / Assert
    refused(project, capsys, "--date", "2026-11-01", text="before")


@pytest.mark.integration
def test_an_invalid_summary_is_refused(
    project: Project, kit: Kit, capsys: pytest.CaptureFixture[str]
) -> None:
    """Show that an invalid summary is refused."""
    # Arrange
    kit.write(project.summary, "### Added\n- " + COOKIE + "\n")

    # Act / Assert
    refused(project, capsys, text="session cookie")


@pytest.mark.integration
def test_a_missing_summary_file_is_refused(
    project: Project, capsys: pytest.CaptureFixture[str]
) -> None:
    """Show that a missing summary file is refused."""
    # Arrange
    project.summary.unlink()

    # Act / Assert
    refused(project, capsys, text="summary")


@pytest.mark.integration
def test_a_missing_project_file_is_refused(
    project: Project, kit: Kit, capsys: pytest.CaptureFixture[str]
) -> None:
    """Show that a missing project file is refused."""
    # Arrange
    (project.repo / "pyproject.toml").unlink()
    kit.git(project.repo, "commit", "-q", "-am", "remove the project file")

    # Act / Assert
    refused(project, capsys, text="pyproject.toml")


@pytest.mark.integration
def test_a_folder_that_is_not_a_repository_is_refused(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    """Show that a folder that is not a repository is refused."""
    # Arrange
    summary = tmp_path / "s.md"
    summary.write_text("### Added\n- x\n", encoding="utf-8")

    # Act
    status = release.main(
        argv=["--summary", str(summary), "--repo", str(tmp_path / "missing"), "--apply"]
    )

    # Assert
    assert status == 1
    assert "repository" in capsys.readouterr().err


# ------------------------------------------------------------------- never git state


@pytest.mark.integration
def test_the_script_never_commits_tags_or_changes_the_branch(
    project: Project, kit: Kit
) -> None:
    """Show that the script never commits tags or changes the branch."""
    # Arrange
    head = kit.git(project.repo, "rev-parse", "HEAD")

    # Act
    run(project, apply=True)

    # Assert
    assert kit.git(project.repo, "rev-parse", "HEAD") == head
    assert kit.git(project.repo, "tag") == ""
    assert kit.git(project.repo, "branch", "--show-current").strip() == "work"


@pytest.mark.integration
@pytest.mark.filterwarnings("ignore:.tools.release. found in sys.modules")
def test_running_the_module_as_a_script_uses_main(
    project: Project, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Show that running the module as a script uses main."""
    # Arrange
    monkeypatch.setattr(
        "sys.argv",
        ["release", "--summary", str(project.summary), "--repo", str(project.repo)],
    )

    # Act / Assert
    with pytest.raises(SystemExit) as caught:
        runpy.run_module("tools.release", run_name="__main__")

    assert caught.value.code == 0


@pytest.mark.integration
def test_a_lock_check_that_changed_the_lock_file_before_failing_is_restored(
    project: Project, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Show that a lock check that changed the lock file before failing is restored."""
    # Arrange
    before = project.snapshot()

    def half_done(*, repo: Path) -> None:
        (repo / "uv.lock").write_text("changed before the failure\n", encoding="utf-8")
        message = "uv lock failed (simulated)"
        raise release.ReleaseError(message)

    monkeypatch.setattr(release, "check_lock", half_done)

    # Act / Assert
    assert run(project, apply=True) == 1
    assert project.snapshot() == before


@pytest.mark.integration
def test_apply_changes_one_line_of_the_lock_file_and_never_resolves(
    project: Project, monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    """Show that apply changes one lock line and only checks the lock, offline."""
    # Arrange
    calls = tmp_path / "calls.txt"
    program = tmp_path / "bin" / "uv"
    program.parent.mkdir()
    program.write_text(
        f'#!/bin/sh\necho "$@" >> {calls}\n[ "$1 $2 $3" = "lock --check --offline" ]\n',
        encoding="utf-8",
    )
    program.chmod(program.stat().st_mode | stat.S_IEXEC)
    monkeypatch.setattr(release.shutil, "which", lambda *_args, **_kwargs: str(program))
    before = project.read("uv.lock").splitlines()

    # Act
    status = run(project, apply=True)

    # Assert
    assert status == 0
    assert calls.read_text(encoding="utf-8").splitlines() == ["lock --check --offline"]
    after = project.read("uv.lock").splitlines()
    assert len(after) == len(before)
    assert [(a, b) for a, b in zip(before, after, strict=True) if a != b] == [
        ('version = "0.3.0"', 'version = "0.4.0"')
    ]
