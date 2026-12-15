"""Integration tests: the script against a temporary git repository.

The repository, the fake Claude folder, the notes and the fake ``HOME`` (with a fake
``aoc-data/`` and glab folder holding token-like text) come from
``tests/tools/conftest.py``.
Token-like text is built at run time.
"""

from __future__ import annotations

# Standard libraries
import os
import runpy
import stat
import subprocess
import sys
from pathlib import Path
from typing import TYPE_CHECKING

# Third-party packages
import pytest

# Local application
from tools import session_snapshot as snap

if TYPE_CHECKING:
    from tests.support.tools_snapshot import Kit, Workspace

HEX64 = "0123456789abcdef" * 4
GITLAB = "glpat-" + "x" * 12
LAYOUT = {
    "RESTORE.md",
    "expiring.md",
    "git",
    "plan",
    "memory",
    "decisions.md",
    "todo.md",
    "gitlab.md",
}
SCRIPT = Path(snap.__file__).resolve()


def snapshot_of(workspace: Workspace) -> Path:
    """Return the finished snapshot folder of the fixed ``NOW``."""
    return workspace.out_root / workspace.snapshot_name


def deny_reading(*, monkeypatch: pytest.MonkeyPatch, path: Path) -> None:
    """Make opening ``path`` fail with PermissionError, even when running as root.

    A file mode does not stop root (the CI container runs as root), so the open of
    that one file is replaced; every other open is passed on unchanged.
    """
    real_open = os.open

    def refusing(file: str | Path, *args: int, **kwargs: int | None) -> int:
        if Path(file) == path:
            raise PermissionError(13, "Permission denied", str(file))
        return real_open(file, *args, **kwargs)

    monkeypatch.setattr(os, "open", refusing)


def leftovers(workspace: Workspace) -> list[str]:
    """Return what is in the out-root besides finished snapshots and ``LATEST``."""
    if not workspace.out_root.exists():
        return []
    return sorted(
        p.name
        for p in workspace.out_root.iterdir()
        if p.name.endswith(".partial") or p.name.startswith("LATEST.")
    )


def tree_text(folder: Path) -> str:
    """Return the paths and the text of every file under ``folder``."""
    parts = []
    for path in sorted(folder.rglob("*")):
        parts.append(str(path.relative_to(folder)))
        if path.is_file():
            parts.append(path.read_text(encoding="utf-8", errors="replace"))
    return "\n".join(parts)


@pytest.mark.integration
def test_a_run_writes_the_layout_of_the_handoff_document(
    workspace: Workspace, run_args: list[str], capsys: pytest.CaptureFixture[str]
) -> None:
    """Show that a run writes the layout of the handoff document."""
    # Act
    code = snap.main(argv=run_args)

    # Assert
    folder = snapshot_of(workspace)
    assert code == 0
    assert capsys.readouterr().out.strip() == str(folder)
    assert {p.name for p in folder.iterdir()} == LAYOUT
    assert (workspace.out_root / "LATEST").read_text(encoding="utf-8") == (
        workspace.snapshot_name + "\n"
    )
    assert (folder / "plan" / "wanted-plan.md").read_text(encoding="utf-8") == (
        "# the plan\n"
    )
    assert not (folder / "plan" / "unrelated-plan.md").exists()
    assert (folder / "memory" / "MEMORY.md").read_text(encoding="utf-8") == (
        "- a memory\n"
    )
    assert "Next step: plan C8." in (folder / "decisions.md").read_text("utf-8")
    assert "C8" in (folder / "todo.md").read_text("utf-8")
    assert "!1 merged" in (folder / "gitlab.md").read_text("utf-8")
    git_folder = {p.name for p in (folder / "git").iterdir()}
    assert {
        "branch.txt",
        "status.txt",
        "stash.txt",
        "unpushed.txt",
        "staged.patch",
        "unstaged.patch",
        "untracked.txt",
    } <= git_folder
    assert "work" in (folder / "git" / "branch.txt").read_text("utf-8")
    assert workspace.snapshot_name in (folder / "RESTORE.md").read_text("utf-8")
    assert "glab auth status" in (folder / "expiring.md").read_text("utf-8")


@pytest.mark.integration
def test_the_modes_are_owner_only(workspace: Workspace, run_args: list[str]) -> None:
    """Show that the modes are owner only."""
    # Arrange
    old = os.umask(0)

    # Act
    try:
        snap.main(argv=run_args)
    finally:
        os.umask(old)

    # Assert
    folder = snapshot_of(workspace)
    for path in [folder, *folder.rglob("*")]:
        mode = stat.S_IMODE(path.stat().st_mode)
        assert mode == (0o700 if path.is_dir() else 0o600), path
    assert stat.S_IMODE((workspace.out_root / "LATEST").stat().st_mode) == 0o600


@pytest.mark.integration
def test_the_patches_and_untracked_files_are_captured(
    workspace: Workspace, run_args: list[str], kit: Kit
) -> None:
    """Show that the patches and untracked files are captured."""
    # Arrange
    kit.write(workspace.repo / "README.md", "# changed\n")  # unstaged
    kit.write(workspace.repo / "staged.txt", "new\n")
    kit.git(workspace.repo, "add", "staged.txt")
    kit.write(workspace.repo / "notes" / "idea.md", "an idea\n")  # untracked
    kit.write(workspace.repo / "data.bin", "binary-ish")  # wrong suffix

    # Act / Assert
    assert snap.main(argv=run_args) == 0

    git_folder = snapshot_of(workspace) / "git"
    assert "# changed" in (git_folder / "unstaged.patch").read_text("utf-8")
    assert "staged.txt" in (git_folder / "staged.patch").read_text("utf-8")
    untracked = (git_folder / "untracked.txt").read_text("utf-8")
    assert "notes/idea.md" in untracked
    assert "data.bin" in untracked
    assert (git_folder / "untracked" / "notes" / "idea.md").read_text("utf-8") == (
        "an idea\n"
    )
    assert not (git_folder / "untracked" / "data.bin").exists()
    assert "data.bin" in (snapshot_of(workspace) / "RESTORE.md").read_text("utf-8")


@pytest.mark.integration
def test_a_lock_file_diff_does_not_stop_the_run(
    workspace: Workspace, run_args: list[str], kit: Kit
) -> None:
    """Show that a lock file diff does not stop the run."""
    # Arrange
    kit.write(workspace.repo / "uv.lock", 'hash = "sha256:' + "b" * 64 + '"\n')
    kit.git(workspace.repo, "add", "uv.lock")

    # Act / Assert
    assert snap.main(argv=run_args) == 0

    assert "sha256:" in (snapshot_of(workspace) / "git" / "staged.patch").read_text(
        "utf-8"
    )


@pytest.mark.integration
def test_a_bare_sha256_secret_in_a_diff_stops_the_run(
    workspace: Workspace,
    run_args: list[str],
    kit: Kit,
    capsys: pytest.CaptureFixture[str],
) -> None:
    """Show that a bare sha256 secret in a diff stops the run."""
    # Arrange
    kit.write(workspace.repo / "notes.txt", "sha256:" + "c" * 64 + "\n")
    kit.git(workspace.repo, "add", "notes.txt")

    # Act / Assert
    assert snap.main(argv=run_args) == 1

    err = capsys.readouterr().err
    assert "long hex string" in err
    assert "c" * 64 not in err
    assert not snapshot_of(workspace).exists()


@pytest.mark.integration
def test_a_tracked_env_file_is_not_in_the_patch(
    workspace: Workspace, run_args: list[str], kit: Kit
) -> None:
    """Show that a tracked env file is not in the patch."""
    # Arrange
    kit.write(workspace.repo / ".env", "TOKEN=" + HEX64 + "\n")
    kit.git(workspace.repo, "add", "-f", ".env")

    # Act / Assert
    assert snap.main(argv=run_args) == 0

    patch = (snapshot_of(workspace) / "git" / "staged.patch").read_text("utf-8")
    assert ".env" not in patch
    assert HEX64 not in tree_text(snapshot_of(workspace))


@pytest.mark.integration
def test_a_token_in_a_copied_untracked_file_stops_the_run(
    workspace: Workspace,
    run_args: list[str],
    kit: Kit,
    capsys: pytest.CaptureFixture[str],
) -> None:
    """Show that a token in a copied untracked file stops the run."""
    # Arrange
    kit.write(workspace.repo / "leak.txt", "x " + kit.fake_token() + "\n")

    # Act
    code = snap.main(argv=run_args)

    # Assert
    captured = capsys.readouterr()
    assert code == 1
    assert "leak.txt" in captured.err
    assert "session cookie" in captured.err
    assert kit.fake_token() not in captured.out + captured.err
    assert not snapshot_of(workspace).exists()
    assert leftovers(workspace) == []
    assert not (workspace.out_root / "LATEST").exists()


@pytest.mark.integration
def test_a_token_in_a_plan_file_stops_the_run(
    workspace: Workspace,
    run_args: list[str],
    kit: Kit,
    capsys: pytest.CaptureFixture[str],
) -> None:
    """Show that a token in a plan file stops the run."""
    # Arrange
    kit.write(workspace.plan_file, "plan\n" + GITLAB + "\n")

    # Act
    code = snap.main(argv=run_args)

    # Assert
    assert code == 1
    assert "GitLab token" in capsys.readouterr().err
    assert not snapshot_of(workspace).exists()
    assert leftovers(workspace) == []


@pytest.mark.integration
def test_a_token_in_the_notes_stops_the_run_before_any_copy(
    workspace: Workspace,
    run_args: list[str],
    kit: Kit,
    capsys: pytest.CaptureFixture[str],
) -> None:
    """Show that a token in the notes stops the run before any copy."""
    # Arrange
    kit.write(workspace.notes, "## decisions\n" + kit.fake_token() + "\n")

    # Act
    code = snap.main(argv=run_args)

    # Assert
    captured = capsys.readouterr()
    assert code == 1
    assert "notes" in captured.err
    assert kit.fake_token() not in captured.out + captured.err
    assert not workspace.out_root.exists()  # nothing was even created


@pytest.mark.integration
def test_an_existing_snapshot_folder_is_not_overwritten(
    workspace: Workspace, run_args: list[str], capsys: pytest.CaptureFixture[str]
) -> None:
    """Show that an existing snapshot folder is not overwritten."""
    # Arrange
    folder = snapshot_of(workspace)
    folder.mkdir(parents=True)
    (folder / "keep.txt").write_text("mine", encoding="utf-8")

    # Act
    code = snap.main(argv=run_args)

    # Assert
    assert code == 1
    assert "already exists" in capsys.readouterr().err
    assert [p.name for p in folder.iterdir()] == ["keep.txt"]
    assert leftovers(workspace) == []


@pytest.mark.integration
def test_a_stale_partial_folder_is_refused_and_left_alone(
    workspace: Workspace, run_args: list[str], capsys: pytest.CaptureFixture[str]
) -> None:
    """Show that a stale partial folder is refused and left alone."""
    # Arrange
    partial = workspace.out_root / (workspace.snapshot_name + ".partial")
    partial.mkdir(parents=True)
    (partial / "old.txt").write_text("stale", encoding="utf-8")

    # Act
    code = snap.main(argv=run_args)

    # Assert
    assert code == 1
    assert "partial" in capsys.readouterr().err
    assert (partial / "old.txt").read_text(encoding="utf-8") == "stale"
    assert not snapshot_of(workspace).exists()


@pytest.mark.integration
def test_a_symlinked_untracked_file_is_not_followed(
    workspace: Workspace, run_args: list[str], kit: Kit
) -> None:
    """Show that a symlinked untracked file is not followed."""
    # Arrange
    outside = kit.write(workspace.root / "outside.md", "outside content\n")
    (workspace.repo / "link.md").symlink_to(outside)

    # Act / Assert
    assert snap.main(argv=run_args) == 0

    folder = snapshot_of(workspace)
    assert not (folder / "git" / "untracked" / "link.md").exists()
    assert "outside content" not in tree_text(folder)
    assert "link.md" in (folder / "RESTORE.md").read_text("utf-8")


@pytest.mark.integration
def test_the_out_root_inside_the_repository_is_not_copied_again(
    workspace: Workspace, run_args: list[str]
) -> None:
    """Show that the out root inside the repository is not copied again."""
    # Arrange
    inside = workspace.repo / "snapshots"
    first = [*run_args]
    first[first.index("--out-root") + 1] = str(inside)

    # Act / Assert
    assert snap.main(argv=first) == 0
    second = [*first]
    second[second.index("--now") + 1] = "2026-11-28T12:34:57+00:00"

    assert snap.main(argv=second) == 0

    untracked = (inside / "20261128T123457Z" / "git" / "untracked.txt").read_text(
        "utf-8"
    )
    assert "snapshots" not in untracked
    assert not (
        inside / "20261128T123457Z" / "git" / "untracked" / "snapshots"
    ).exists()


@pytest.mark.integration
def test_the_fake_data_and_glab_folders_are_neither_read_nor_copied(
    workspace: Workspace, run_args: list[str], kit: Kit
) -> None:
    """Show that the fake data and glab folders are neither read nor copied."""
    # Act / Assert
    assert snap.main(argv=run_args) == 0

    text = tree_text(snapshot_of(workspace))
    assert kit.fake_token() not in text
    assert "glpat-" + "x" * 20 not in text
    assert "aoc-data" not in text.replace("aoc-data/", "")  # only the docs' mention
    assert "credentials" not in text


@pytest.mark.integration
def test_a_plan_outside_the_plans_folder_is_refused(
    workspace: Workspace,
    run_args: list[str],
    kit: Kit,
    capsys: pytest.CaptureFixture[str],
) -> None:
    """Show that a plan outside the plans folder is refused."""
    # Arrange
    elsewhere = kit.write(workspace.root / "elsewhere.md", "not a plan\n")
    kit.write(workspace.notes, "## plans\n- " + str(elsewhere) + "\n")

    # Act
    code = snap.main(argv=run_args)

    # Assert
    assert code == 1
    assert "elsewhere.md" in capsys.readouterr().err
    assert leftovers(workspace) == []


@pytest.mark.integration
def test_a_credentials_file_listed_as_a_plan_is_refused(
    workspace: Workspace,
    run_args: list[str],
    kit: Kit,
    capsys: pytest.CaptureFixture[str],
) -> None:
    """Show that a credentials file listed as a plan is refused."""
    # Arrange
    credentials = workspace.claude_dir / "plans" / ".credentials.json"
    kit.write(credentials, "{}")
    kit.write(workspace.notes, "## plans\n- " + str(credentials) + "\n")

    # Act / Assert
    assert snap.main(argv=run_args) == 1
    assert ".credentials.json" in capsys.readouterr().err


@pytest.mark.integration
def test_an_unreadable_input_stops_the_run_naming_the_file(
    workspace: Workspace,
    run_args: list[str],
    capsys: pytest.CaptureFixture[str],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Show that an unreadable input stops the run naming the file."""
    # Arrange
    deny_reading(monkeypatch=monkeypatch, path=workspace.plan_file)

    # Act
    code = snap.main(argv=run_args)

    # Assert
    assert code == 1
    assert "wanted-plan.md" in capsys.readouterr().err
    assert not snapshot_of(workspace).exists()
    assert leftovers(workspace) == []


@pytest.mark.integration
def test_a_run_without_notes_or_memory_still_writes_a_snapshot(
    workspace: Workspace, kit: Kit
) -> None:
    """Show that a run without notes or memory still writes a snapshot."""
    # Arrange
    arguments = [
        "--repo",
        str(workspace.repo),
        "--out-root",
        str(workspace.out_root),
        "--claude-dir",
        str(workspace.root / "no-claude"),
        "--now",
        kit.now,
    ]

    # Act / Assert
    assert snap.main(argv=arguments) == 0

    folder = snapshot_of(workspace)
    assert snap.NOT_SUPPLIED in (folder / "decisions.md").read_text("utf-8")
    assert list((folder / "plan").iterdir()) == []
    assert list((folder / "memory").iterdir()) == []


@pytest.mark.integration
def test_a_refused_input_folder_stops_the_run(
    workspace: Workspace,
    run_args: list[str],
    kit: Kit,
    capsys: pytest.CaptureFixture[str],
) -> None:
    """Show that a refused input folder stops the run."""
    # Arrange
    bad = workspace.home / "aoc-data" / "notes.md"
    kit.write(bad, "## decisions\nx\n")
    arguments = [*run_args]
    arguments[arguments.index("--notes") + 1] = str(bad)

    # Act / Assert
    assert snap.main(argv=arguments) == 1
    assert "aoc-data" in capsys.readouterr().err

    arguments = [*run_args]
    arguments[arguments.index("--out-root") + 1] = str(
        workspace.home / "aoc-data" / "o"
    )
    assert snap.main(argv=arguments) == 1
    assert not (workspace.home / "aoc-data" / "o").exists()


@pytest.mark.integration
def test_the_repository_is_unchanged_by_a_run(
    workspace: Workspace, run_args: list[str], kit: Kit
) -> None:
    """Show that the repository is unchanged by a run."""
    # Arrange
    kit.write(workspace.repo / "README.md", "# changed\n")
    kit.write(workspace.repo / "new.md", "new\n")
    before = (
        kit.git(workspace.repo, "status", "--porcelain=v2", "--branch"),
        kit.git(workspace.repo, "rev-parse", "HEAD"),
        kit.git(workspace.repo, "stash", "list"),
        kit.git(workspace.repo, "branch", "--list"),
    )

    # Act / Assert
    assert snap.main(argv=run_args) == 0

    after = (
        kit.git(workspace.repo, "status", "--porcelain=v2", "--branch"),
        kit.git(workspace.repo, "rev-parse", "HEAD"),
        kit.git(workspace.repo, "stash", "list"),
        kit.git(workspace.repo, "branch", "--list"),
    )
    assert after == before


@pytest.mark.integration
def test_a_decoy_index_file_variable_is_not_used_or_touched(
    workspace: Workspace,
    run_args: list[str],
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    """Show that a decoy index file variable is not used or touched."""
    # Arrange
    decoy = tmp_path / "decoy-index"
    decoy.write_bytes(b"decoy")
    monkeypatch.setenv("GIT_INDEX_FILE", str(decoy))

    # Act / Assert
    assert snap.main(argv=run_args) == 0

    assert decoy.read_bytes() == b"decoy"
    assert "README.md" not in (
        snapshot_of(workspace) / "git" / "untracked.txt"
    ).read_text("utf-8")


@pytest.mark.integration
def test_the_script_runs_as_a_program_and_reports_its_exit_status(
    workspace: Workspace, run_args: list[str]
) -> None:
    """Show that the script runs as a program and reports its exit status."""
    # Arrange
    environment = {
        key: value for key, value in os.environ.items() if not key.startswith("GIT_")
    }
    done = subprocess.run(  # noqa: S603  # our own interpreter and script
        [sys.executable, str(SCRIPT), *run_args],
        capture_output=True,
        text=True,
        check=False,
        env=environment,
    )
    again = subprocess.run(  # noqa: S603  # the same run: the folder now exists
        [sys.executable, str(SCRIPT), *run_args],
        capture_output=True,
        text=True,
        check=False,
        env=environment,
    )

    # Act
    bad = subprocess.run(  # noqa: S603  # fixed command, no shell
        [sys.executable, str(SCRIPT), "--nope"],
        capture_output=True,
        text=True,
        check=False,
        env=environment,
    )

    # Assert
    assert (done.returncode, again.returncode, bad.returncode) == (0, 1, 2)
    assert done.stdout.strip() == str(snapshot_of(workspace))


@pytest.mark.integration
def test_a_notes_file_that_cannot_be_used_stops_the_run(
    workspace: Workspace, run_args: list[str], capsys: pytest.CaptureFixture[str]
) -> None:
    """Show that a notes file that cannot be used stops the run."""
    # Arrange
    workspace.notes.write_bytes(b"\xff\xfe\x00")

    # Act / Assert
    assert snap.main(argv=run_args) == 1
    assert "notes file" in capsys.readouterr().err
    assert not workspace.out_root.exists()


@pytest.mark.integration
def test_a_memory_file_that_cannot_be_read_stops_the_run(
    workspace: Workspace,
    run_args: list[str],
    capsys: pytest.CaptureFixture[str],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Show that a memory file that cannot be read stops the run."""
    # Arrange
    deny_reading(monkeypatch=monkeypatch, path=workspace.memory_file)

    # Act
    code = snap.main(argv=run_args)

    # Assert
    assert code == 1
    assert "MEMORY.md" in capsys.readouterr().err
    assert leftovers(workspace) == []


@pytest.mark.integration
def test_an_untracked_file_with_a_refused_name_is_listed_but_not_copied(
    workspace: Workspace, run_args: list[str], kit: Kit
) -> None:
    """Show that an untracked file with a refused name is listed but not copied."""
    # Arrange
    kit.write(workspace.repo / "sub" / "config.json", "{}")
    kit.write(workspace.repo / "sub" / "settings.txt", "fine\n")
    kit.write(workspace.repo / "sub" / ".env.txt", "a=b\n")

    # Act / Assert
    assert snap.main(argv=run_args) == 0

    folder = snapshot_of(workspace) / "git"
    assert "sub/config.json" in (folder / "untracked.txt").read_text("utf-8")
    assert not (folder / "untracked" / "sub" / "config.json").exists()
    assert "sub/.env.txt" in (folder / "untracked.txt").read_text("utf-8")
    assert not (folder / "untracked" / "sub" / ".env.txt").exists()
    assert (folder / "untracked" / "sub" / "settings.txt").exists()


@pytest.mark.integration
def test_a_folder_that_appears_before_the_rename_is_not_overwritten(
    workspace: Workspace,
    run_args: list[str],
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    """Show that a folder that appears before the rename is not overwritten."""
    # Arrange
    real_scan = snap.scan_folder

    def scan_then_appear(*, folder: Path) -> list[tuple[str, str]]:
        found = real_scan(folder=folder)
        (workspace.out_root / workspace.snapshot_name).mkdir()
        return found

    # Act
    monkeypatch.setattr(snap, "scan_folder", scan_then_appear)

    # Assert
    assert snap.main(argv=run_args) == 1
    assert "already exists" in capsys.readouterr().err
    assert leftovers(workspace) == []


@pytest.mark.integration
def test_the_module_runs_as_a_script_in_this_process(
    workspace: Workspace,
    run_args: list[str],
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    """Show that the module runs as a script in this process."""
    # Arrange
    monkeypatch.setattr(sys, "argv", [str(SCRIPT), *run_args])

    # Act / Assert
    with pytest.raises(SystemExit) as caught:
        runpy.run_path(str(SCRIPT), run_name="__main__")

    assert caught.value.code == 0
    assert capsys.readouterr().out.strip() == str(snapshot_of(workspace))


@pytest.mark.integration
@pytest.mark.parametrize("kind", ["symlink", "env"])
def test_a_memory_file_that_must_not_be_copied_stops_the_run(
    workspace: Workspace,
    run_args: list[str],
    kit: Kit,
    capsys: pytest.CaptureFixture[str],
    kind: str,
) -> None:
    """Show that a memory file that must not be copied stops the run."""
    # Arrange
    memory = workspace.memory_file.parent
    if kind == "symlink":
        target = kit.write(workspace.root / "elsewhere.md", "x\n")
        (memory / "linked.md").symlink_to(target)
    else:
        kit.write(memory / ".env.md", "x\n")

    # Act / Assert
    assert snap.main(argv=run_args) == 1
    assert "memory file" in capsys.readouterr().err
    assert leftovers(workspace) == []
