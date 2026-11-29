"""Integration tests: the script against a temporary repository with a real lock file.

The repository comes from ``tests/tools/release/conftest.py``: the four files the script
edits, a lock file made offline by ``uv``, and one commit. Nothing touches the real
repository. Token-like text is built at run time.
"""

import runpy
import stat
import subprocess
import tomllib
lazy from pathlib import Path

import pytest

from tools import release

COOKIE = "session=" + "ab" * 10
DATE = "2026-12-01"
EDITED = {
    "src/aoc_framework/_about.py",
    "pyproject.toml",
    "uv.lock",
    "CHANGELOG.md",
}


def run(project, *extra: str, apply: bool = False) -> int:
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


def lock_version(project) -> str:
    """Return the version of the demo project in its lock file."""
    lock = tomllib.loads(project.read("uv.lock"))
    return next(
        package["version"]
        for package in lock["package"]
        if package["name"] == "demo-framework"
    )


def changed_files(project, kit) -> set[str]:
    """Return the tracked files that differ from the commit."""
    out = kit.git(project.repo, "status", "--porcelain", "--untracked-files=no")
    return {line[3:] for line in out.splitlines()}


# ------------------------------------------------------------------------- dry run


@pytest.mark.integration
def test_a_dry_run_reports_the_plan_and_writes_nothing(project, kit, capsys) -> None:
    before = project.snapshot()

    status = run(project)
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
def test_apply_edits_exactly_the_four_files(project, kit, capsys) -> None:
    status = run(project, apply=True)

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
def test_apply_leaves_the_lock_file_consistent(project) -> None:
    run(project, apply=True)

    checked = subprocess.run(
        ["uv", "lock", "--check", "--offline"],  # noqa: S607
        cwd=project.repo,
        capture_output=True,
        check=False,
    )

    assert checked.returncode == 0


@pytest.mark.integration
@pytest.mark.parametrize(
    ("bump", "expected"),
    [("minor", "0.4.0"), ("patch", "0.3.1"), ("major", "1.0.0")],
)
def test_each_bump_kind_is_applied(project, bump: str, expected: str) -> None:
    assert run(project, "--bump", bump, apply=True) == 0

    assert f'VERSION = "{expected}"' in project.read("src/aoc_framework/_about.py")
    assert lock_version(project) == expected


@pytest.mark.integration
def test_the_default_bump_is_minor(project) -> None:
    assert run(project, apply=True) == 0

    assert lock_version(project) == "0.4.0"


@pytest.mark.integration
def test_the_modes_of_the_edited_files_do_not_change(project) -> None:
    before = {
        name: stat.S_IMODE((project.repo / name).stat().st_mode) for name in EDITED
    }
    (project.repo / "CHANGELOG.md").chmod(0o640)
    before["CHANGELOG.md"] = 0o640

    run(project, apply=True)

    after = {
        name: stat.S_IMODE((project.repo / name).stat().st_mode) for name in EDITED
    }
    assert after == before


@pytest.mark.integration
def test_untracked_files_do_not_stop_a_release(project, kit) -> None:
    kit.write(project.repo / "local" / "notes.md", "scratch\n")
    kit.write(project.repo / "stray.txt", "stray\n")

    assert run(project, apply=True) == 0


# ------------------------------------------------------------------------- rollback


@pytest.mark.integration
def test_a_failing_lock_step_restores_every_file(
    project, monkeypatch: pytest.MonkeyPatch, capsys
) -> None:
    before = project.snapshot()

    def failing(*, repo: Path) -> None:
        del repo
        message = "uv lock failed (simulated)"
        raise release.ReleaseError(message)

    monkeypatch.setattr(release, "run_lock", failing)

    status = run(project, apply=True)

    assert status == 1
    assert "simulated" in capsys.readouterr().err
    assert project.snapshot() == before
    assert project.leftovers() == []


@pytest.mark.integration
@pytest.mark.parametrize("failing_name", ["pyproject.toml", "CHANGELOG.md"])
def test_a_failing_write_restores_the_files_already_written(
    project, monkeypatch: pytest.MonkeyPatch, failing_name: str, capsys
) -> None:
    before = project.snapshot()
    real_write = release.write_atomic

    def failing(*, path: Path, text: str) -> None:
        if path.name == failing_name:
            raise OSError(28, "No space left on device")
        real_write(path=path, text=text)

    monkeypatch.setattr(release, "write_atomic", failing)

    status = run(project, apply=True)

    assert status == 1
    assert "No space left" in capsys.readouterr().err
    assert project.snapshot() == before
    assert project.leftovers() == []


# ------------------------------------------------------------------------- refusals


def refused(project, capsys, *extra: str, text: str) -> None:
    """Assert a refusal: status 1, one line naming ``text``, and no file changed."""
    before = project.snapshot()

    status = run(project, *extra, apply=True)

    err = capsys.readouterr().err
    assert status == 1
    assert text in err
    assert len(err.strip().splitlines()) == 1
    assert project.snapshot() == before


@pytest.mark.integration
def test_a_release_on_main_is_refused(project, kit, capsys) -> None:
    kit.git(project.repo, "switch", "-q", "-c", "main")

    refused(project, capsys, text="main")


@pytest.mark.integration
def test_uncommitted_changes_to_tracked_files_are_refused(project, kit, capsys) -> None:
    kit.write(project.repo / "CHANGELOG.md", project.read("CHANGELOG.md") + "\nextra\n")

    refused(project, capsys, text="uncommitted")


@pytest.mark.integration
def test_staged_changes_are_refused(project, kit, capsys) -> None:
    kit.write(project.repo / ".gitignore", "local/\n")
    kit.git(project.repo, "add", ".gitignore")

    refused(project, capsys, text="uncommitted")


@pytest.mark.integration
def test_a_change_log_that_is_behind_the_version_is_refused(
    project, kit, capsys
) -> None:
    log = project.read("CHANGELOG.md")
    start = log.index("## [0.3.0]")
    end = log.index("## [0.2.0]")
    kit.write(project.repo / "CHANGELOG.md", log[:start] + log[end:])
    kit.git(project.repo, "commit", "-q", "-am", "drop the newest entry")

    refused(project, capsys, text="V2")


@pytest.mark.integration
def test_versions_that_disagree_are_refused(project, kit, capsys) -> None:
    kit.write(
        project.repo / "pyproject.toml",
        project.read("pyproject.toml").replace(
            'name = "demo-framework"\nversion = "0.3.0"',
            'name = "demo-framework"\nversion = "0.3.1"',
        ),
    )
    kit.git(project.repo, "commit", "-q", "-am", "edit one place only")

    refused(project, capsys, text="V1")


@pytest.mark.integration
def test_a_date_before_the_previous_entry_is_refused(project, capsys) -> None:
    refused(project, capsys, "--date", "2026-11-01", text="before")


@pytest.mark.integration
def test_an_invalid_summary_is_refused(project, kit, capsys) -> None:
    kit.write(project.summary, "### Added\n- " + COOKIE + "\n")

    refused(project, capsys, text="session cookie")


@pytest.mark.integration
def test_a_missing_summary_file_is_refused(project, capsys) -> None:
    project.summary.unlink()

    refused(project, capsys, text="summary")


@pytest.mark.integration
def test_a_missing_project_file_is_refused(project, kit, capsys) -> None:
    (project.repo / "pyproject.toml").unlink()
    kit.git(project.repo, "commit", "-q", "-am", "remove the project file")

    refused(project, capsys, text="pyproject.toml")


@pytest.mark.integration
def test_a_folder_that_is_not_a_repository_is_refused(tmp_path, capsys) -> None:
    summary = tmp_path / "s.md"
    summary.write_text("### Added\n- x\n", encoding="utf-8")

    status = release.main(
        argv=["--summary", str(summary), "--repo", str(tmp_path / "missing"), "--apply"]
    )

    assert status == 1
    assert "repository" in capsys.readouterr().err


# ------------------------------------------------------------------- never git state


@pytest.mark.integration
def test_the_script_never_commits_tags_or_changes_the_branch(project, kit) -> None:
    head = kit.git(project.repo, "rev-parse", "HEAD")

    run(project, apply=True)

    assert kit.git(project.repo, "rev-parse", "HEAD") == head
    assert kit.git(project.repo, "tag") == ""
    assert kit.git(project.repo, "branch", "--show-current").strip() == "work"


@pytest.mark.integration
@pytest.mark.filterwarnings("ignore:.tools.release. found in sys.modules")
def test_running_the_module_as_a_script_uses_main(project, monkeypatch) -> None:
    monkeypatch.setattr(
        "sys.argv",
        ["release", "--summary", str(project.summary), "--repo", str(project.repo)],
    )

    with pytest.raises(SystemExit) as caught:
        runpy.run_module("tools.release", run_name="__main__")

    assert caught.value.code == 0


@pytest.mark.integration
def test_a_lock_step_that_changed_the_lock_file_before_failing_is_restored(
    project, monkeypatch: pytest.MonkeyPatch
) -> None:
    before = project.snapshot()

    def half_done(*, repo: Path) -> None:
        (repo / "uv.lock").write_text("changed before the failure\n", encoding="utf-8")
        message = "uv lock failed (simulated)"
        raise release.ReleaseError(message)

    monkeypatch.setattr(release, "run_lock", half_done)

    assert run(project, apply=True) == 1
    assert project.snapshot() == before
