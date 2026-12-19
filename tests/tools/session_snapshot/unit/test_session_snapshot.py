"""Unit tests: the scan, the names, the notes, the refusals and the git helper.

Every string that matches a scan pattern is built at run time (concatenation or
repetition), never written as a literal, so this file never matches itself.
"""

# Standard libraries
import datetime as dt
import os
import stat
import subprocess
from pathlib import Path

# Third-party packages
import pytest

# Local application
from tools import session_snapshot as snap

HEX64 = "0123456789abcdef" * 4
COOKIE = "session=" + "ab" * 10
GITLAB = "glpat-" + "x" * 12
GITLAB_FAMILIES = [
    "gl" + family + "-" + "x" * 12 for family in ("pat", "cbt", "dt", "rt")
]
GITHUB = ["gh" + prefix + "_" + "A1" * 10 for prefix in "pousr"]
PRIVATE_KEYS = [
    "-----BEGIN " + kind + "-----" for kind in ("PRIVATE KEY", "RSA PRIVATE KEY")
]
URL_CREDENTIALS = "https" + "://" + "user" + ":" + "pass" + "@host/x"
LOCK_ENTRY = 'hash = "sha256:' + HEX64 + '"'


def names_matching(text: str) -> list[str]:
    """Return the names of the scan patterns that match ``text``."""
    return snap.scan_text(text=text)


# ---------------------------------------------------------------------- the scan


@pytest.mark.unit
@pytest.mark.parametrize(
    ("text", "expected"),
    [
        (COOKIE, ["session cookie"]),
        ("x " + COOKIE + " y", ["session cookie"]),
        (GITLAB, ["GitLab token"]),
        *[(text, ["GitLab token"]) for text in GITLAB_FAMILIES],
        *[(text, ["GitHub token"]) for text in GITHUB],
        *[(text, ["private key"]) for text in PRIVATE_KEYS],
        (URL_CREDENTIALS, ["URL credentials"]),
        ("clone " + URL_CREDENTIALS + " now", ["URL credentials"]),
        ("sha256:" + HEX64, ["long hex string"]),
        ('hash = "sha256:' + HEX64 + "a" + '"', ["long hex string"]),
        (HEX64, ["long hex string"]),
        ("z" + HEX64 + "z", ["long hex string"]),
        ("a" * 80, ["long hex string"]),
    ],
)
def test_each_pattern_matches_its_case(text: str, expected: list[str]) -> None:
    """Show that each pattern matches its case."""
    # Act / Assert
    assert names_matching(text) == expected


@pytest.mark.unit
@pytest.mark.parametrize(
    "text",
    [
        "a" * 40,  # a commit hash
        "session=" + "ab" * 9,  # too short
        "glpat-" + "x" * 9,  # too short
        "0123456789abcdef" * 3 + "0123456789abcde",  # 63 hex characters
        LOCK_ENTRY,  # the hash of a uv.lock entry
        "ssh" + "://" + "git@host/x",  # a user without a password
        "https" + "://" + "host/path",  # no credentials
        "git@host:path",
        "gh" + "p_" + "A1" * 9 + "A",  # 19 characters after the prefix
        "-----BEGIN " + "PUBLIC KEY" + "-----",
        "plain words and numbers 12345",
        "",
    ],
)
def test_text_that_is_not_a_token_does_not_match(text: str) -> None:
    """Show that text that is not a token does not match."""
    # Act / Assert
    assert names_matching(text) == []


@pytest.mark.unit
def test_a_bare_hash_matches_while_a_lock_file_entry_does_not() -> None:
    """Show that a bare hash matches while a lock file entry does not."""
    # Act / Assert
    assert names_matching(LOCK_ENTRY) == []
    assert names_matching(LOCK_ENTRY + "\n" + HEX64) == ["long hex string"]


@pytest.mark.unit
def test_a_bare_sha256_prefix_no_longer_hides_a_secret() -> None:
    """Show that a bare sha256 prefix no longer hides a secret."""
    # Act / Assert
    assert names_matching("sha256:" + HEX64) == ["long hex string"]
    assert names_matching("hash = sha256:" + HEX64) == ["long hex string"]


@pytest.mark.unit
def test_every_pattern_is_reported_in_its_fixed_order() -> None:
    """Show that every pattern is reported in its fixed order."""
    # Arrange
    text = " ".join(
        [HEX64, URL_CREDENTIALS, PRIVATE_KEYS[0], GITHUB[0], GITLAB, COOKIE]
    )

    # Act / Assert
    assert names_matching(text) == [
        "session cookie",
        "GitLab token",
        "GitHub token",
        "private key",
        "URL credentials",
        "long hex string",
    ]


@pytest.mark.unit
def test_several_patterns_are_reported_in_order() -> None:
    """Show that several patterns are reported in order."""
    # Act / Assert
    assert names_matching(HEX64 + " " + COOKIE + " " + GITLAB) == [
        "session cookie",
        "GitLab token",
        "long hex string",
    ]


@pytest.mark.unit
def test_scanning_a_folder_names_the_file_and_the_pattern_not_the_text(
    tmp_path: Path,
) -> None:
    """Show that scanning a folder names the file and the pattern not the text."""
    # Arrange
    (tmp_path / "sub").mkdir()
    (tmp_path / "sub" / "bad.txt").write_text("x " + COOKIE, encoding="utf-8")
    (tmp_path / "good.txt").write_text("nothing here", encoding="utf-8")
    (tmp_path / "binary.bin").write_bytes(b"\xff\xfe" + COOKIE.encode())

    # Act
    findings = snap.scan_folder(folder=tmp_path)

    # Assert
    assert ("sub/bad.txt", "session cookie") in findings
    assert ("binary.bin", "session cookie") in findings
    assert all(COOKIE not in str(item) for item in findings)
    assert len(findings) == 2


@pytest.mark.unit
def test_scanning_a_clean_folder_finds_nothing(tmp_path: Path) -> None:
    """Show that scanning a clean folder finds nothing."""
    # Arrange
    (tmp_path / "a.md").write_text("fine", encoding="utf-8")

    # Act / Assert
    assert snap.scan_folder(folder=tmp_path) == []


# ---------------------------------------------------------------------- the names


@pytest.mark.unit
def test_the_folder_names_come_from_the_parsed_timestamp() -> None:
    """Show that the folder names come from the parsed timestamp."""
    # Act
    now = snap.parse_now(text="2026-11-28T12:34:56+00:00")

    # Assert
    assert snap.folder_names(now=now) == (
        "20261128T123456Z",
        "20261128T123456Z.partial",
    )


@pytest.mark.unit
def test_a_timestamp_with_an_offset_is_converted_to_utc() -> None:
    """Show that a timestamp with an offset is converted to utc."""
    # Act
    now = snap.parse_now(text="2026-11-28T14:34:56+02:00")

    # Assert
    assert snap.folder_names(now=now)[0] == "20261128T123456Z"


@pytest.mark.unit
def test_a_timestamp_without_a_zone_is_taken_as_utc() -> None:
    """Show that a timestamp without a zone is taken as utc."""
    # Act
    now = snap.parse_now(text="2026-11-28T12:34:56")

    # Assert
    assert now.tzinfo is dt.UTC
    assert snap.folder_names(now=now)[0] == "20261128T123456Z"


@pytest.mark.unit
def test_a_bad_timestamp_is_an_argument_error() -> None:
    """Show that a bad timestamp is an argument error."""
    # Act / Assert
    with pytest.raises(SystemExit) as caught:
        snap.parse_arguments(argv=["--now", "yesterday"])

    assert caught.value.code == 2
    assert snap.main(argv=["--now", "yesterday"]) == 2


# ----------------------------------------------------------------------- the notes


@pytest.mark.unit
def test_the_notes_are_split_into_their_four_sections() -> None:
    """Show that the notes are split into their four sections."""
    # Arrange
    text = "## decisions\nd1\nd2\n\n## todo\nt\n## gitlab\ng\n## plans\n- p\n"

    # Act
    sections = snap.parse_notes(text=text)

    # Assert
    assert sections == {
        "decisions": "d1\nd2",
        "todo": "t",
        "gitlab": "g",
        "plans": "- p",
    }


@pytest.mark.unit
def test_a_missing_or_empty_section_is_not_supplied() -> None:
    """Show that a missing or empty section is not supplied."""
    # Act
    sections = snap.parse_notes(text="## decisions\n\n## todo\nx\n")

    # Assert
    assert sections["decisions"] == snap.NOT_SUPPLIED
    assert sections["todo"] == "x"
    assert sections["gitlab"] == snap.NOT_SUPPLIED
    assert sections["plans"] == snap.NOT_SUPPLIED


@pytest.mark.unit
def test_no_notes_at_all_gives_four_not_supplied() -> None:
    """Show that no notes at all gives four not supplied."""
    # Act
    sections = snap.parse_notes(text="")

    # Assert
    assert set(sections) == {"decisions", "todo", "gitlab", "plans"}
    assert set(sections.values()) == {snap.NOT_SUPPLIED}


@pytest.mark.unit
def test_unknown_sections_are_ignored_and_names_are_case_insensitive() -> None:
    """Show that unknown sections are ignored and names are case insensitive."""
    # Act
    sections = snap.parse_notes(text="## Decisions\nkeep\n## other\nignored\n")

    # Assert
    assert sections["decisions"] == "keep"
    assert "ignored" not in "".join(sections.values())


@pytest.mark.unit
def test_the_plan_paths_are_listed_one_per_line() -> None:
    """Show that the plan paths are listed one per line."""
    # Arrange
    body = "- /a/plans/one.md\n* `/a/plans/two.md`\n\n  /a/plans/three.md  \n"

    # Act / Assert
    assert snap.plan_paths(body=body) == [
        "/a/plans/one.md",
        "/a/plans/two.md",
        "/a/plans/three.md",
    ]
    assert snap.plan_paths(body=snap.NOT_SUPPLIED) == []


# --------------------------------------------------------------------- the refusals


@pytest.mark.unit
@pytest.mark.parametrize(
    "relative",
    [
        "aoc-data/x.txt",
        "deep/aoc-data/accounts.txt",
        "home/.config/glab-cli/config.yml",
        ".env",
        "sub/.env.local",
        "transcript.jsonl",
        "accounts.json",
        "d/tokens.json",
        "users.json",
        "config.json",
        "token2id.json",
        ".tokens.lock",
        ".credentials.json",
    ],
)
def test_a_forbidden_path_is_refused(tmp_path: Path, relative: str) -> None:
    """Show that a forbidden path is refused."""
    # Act
    reason = snap.refusal(path=tmp_path / relative, data_dir=None)

    # Assert
    assert reason is not None
    assert relative.rsplit("/", maxsplit=1)[-1] in reason or "folder" in reason


@pytest.mark.unit
@pytest.mark.parametrize(
    "relative",
    ["notes.md", "plans/p.md", "memory/MEMORY.md", "tools/a.py", "environ.md"],
)
def test_an_ordinary_path_is_accepted(tmp_path: Path, relative: str) -> None:
    """Show that an ordinary path is accepted."""
    # Act / Assert
    assert snap.refusal(path=tmp_path / relative, data_dir=None) is None


@pytest.mark.unit
def test_a_path_under_the_configured_data_folder_is_refused(tmp_path: Path) -> None:
    """Show that a path under the configured data folder is refused."""
    # Arrange
    data = tmp_path / "somewhere" / "data"

    # Act / Assert
    assert snap.refusal(path=data / "a.txt", data_dir=data) is not None
    assert snap.refusal(path=data, data_dir=data) is not None
    assert snap.refusal(path=tmp_path / "somewhere" / "other", data_dir=data) is None


@pytest.mark.unit
def test_the_data_folder_variable_is_read_resolved(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Show that the data folder variable is read resolved."""
    # Arrange
    monkeypatch.setenv("AOC_FRAMEWORK_DATA_DIR", str(tmp_path / "d" / ".." / "e"))

    # Act / Assert
    assert snap.configured_data_dir() == (tmp_path / "e").resolve()
    monkeypatch.setenv("AOC_FRAMEWORK_DATA_DIR", "  ")
    assert snap.configured_data_dir() is None
    monkeypatch.delenv("AOC_FRAMEWORK_DATA_DIR")
    assert snap.configured_data_dir() is None


@pytest.mark.unit
def test_a_symlink_is_refused_even_when_its_target_is_fine(tmp_path: Path) -> None:
    """Show that a symlink is refused even when its target is fine."""
    # Arrange
    target = tmp_path / "target.md"
    target.write_text("x", encoding="utf-8")
    link = tmp_path / "link.md"
    link.symlink_to(target)

    # Act / Assert
    assert snap.readable_file(path=link, label="link") == "is a symlink"
    assert snap.readable_file(path=target, label="target") is None


@pytest.mark.unit
def test_a_file_that_is_too_big_or_not_text_is_not_readable(tmp_path: Path) -> None:
    """Show that a file that is too big or not text is not readable."""
    # Arrange
    big = tmp_path / "big.md"
    big.write_bytes(b"a" * (snap.MAX_BYTES + 1))
    binary = tmp_path / "binary.md"
    binary.write_bytes(b"\xff\xfe\x00")
    exact = tmp_path / "exact.md"
    exact.write_bytes(b"a" * snap.MAX_BYTES)
    folder = tmp_path / "folder"
    folder.mkdir()

    # Act / Assert
    assert snap.readable_file(path=big, label="big") == "is over 1 MiB"
    assert snap.readable_file(path=binary, label="binary") == "is not UTF-8 text"
    assert snap.readable_file(path=exact, label="exact") is None
    assert snap.readable_file(path=folder, label="folder") == "is not a regular file"
    assert snap.readable_file(path=tmp_path / "gone", label="gone") == "does not exist"


@pytest.mark.unit
@pytest.mark.parametrize(
    ("name", "copied"),
    [
        ("a.py", True),
        ("b.md", True),
        ("c.toml", True),
        ("d.feature", True),
        ("e.yml", True),
        ("f.yaml", True),
        ("g.txt", True),
        ("h.bin", False),
        ("i.json", False),
        ("Makefile", False),
        ("j.PY", False),
    ],
)
def test_only_the_listed_suffixes_of_untracked_files_are_copied(
    name: str, copied: bool
) -> None:
    """Show that only the listed suffixes of untracked files are copied."""
    # Act / Assert
    assert snap.copyable_suffix(name=name) is copied


@pytest.mark.unit
def test_the_memory_folder_is_the_repository_path_with_dashes(tmp_path: Path) -> None:
    """Show that the memory folder is the repository path with dashes."""
    # Act
    folder = snap.memory_folder(claude_dir=tmp_path, repo=Path("/home/a/b-c/d"))

    # Assert
    assert folder == tmp_path / "projects" / "-home-a-b-c-d" / "memory"


# ------------------------------------------------------------------------- writing


@pytest.mark.unit
def test_files_and_folders_are_created_owner_only(tmp_path: Path) -> None:
    """Show that files and folders are created owner only."""
    # Arrange
    old = os.umask(0)

    # Act
    try:
        folder = tmp_path / "made"
        snap.make_private_dir(path=folder)
        file = tmp_path / "made" / "f.txt"
        snap.write_private(path=file, text="hello")
    finally:
        os.umask(old)

    # Assert
    assert stat.S_IMODE(folder.stat().st_mode) == 0o700
    assert stat.S_IMODE(file.stat().st_mode) == 0o600
    assert file.read_text(encoding="utf-8") == "hello"


@pytest.mark.unit
def test_a_private_file_is_never_overwritten(tmp_path: Path) -> None:
    """Show that a private file is never overwritten."""
    # Arrange
    file = tmp_path / "f.txt"
    snap.write_private(path=file, text="one")

    # Act / Assert
    with pytest.raises(FileExistsError):
        snap.write_private(path=file, text="two")

    assert file.read_text(encoding="utf-8") == "one"


@pytest.mark.unit
def test_a_copied_text_file_lands_owner_only_in_a_new_folder(tmp_path: Path) -> None:
    """Show that a copied text file keeps its text and lands owner only."""
    # Arrange
    source = tmp_path / "source.md"
    source.write_text("plan text", encoding="utf-8")
    target = tmp_path / "partial" / "plan" / "copy.md"
    old = os.umask(0)

    # Act
    try:
        snap.copy_text_file(source=source, target=target)
    finally:
        os.umask(old)

    # Assert
    assert target.read_text(encoding="utf-8") == "plan text"
    assert stat.S_IMODE(target.stat().st_mode) == 0o600
    assert stat.S_IMODE(target.parent.stat().st_mode) == 0o700


@pytest.mark.unit
def test_a_copy_whose_folder_cannot_be_made_raises_and_writes_no_file(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Show that a folder that cannot be made stops the copy before any file."""
    # Arrange
    source = tmp_path / "source.md"
    source.write_text("plan text", encoding="utf-8")
    target = tmp_path / "partial" / "copy.md"

    def refuse(*, path: Path) -> None:
        """Fail the way a full or read-only disk does."""
        message = f"cannot make {path}"
        raise OSError(message)

    monkeypatch.setattr(snap, "make_private_dir", refuse)

    # Act / Assert
    with pytest.raises(OSError, match="cannot make"):
        snap.copy_text_file(source=source, target=target)

    assert not target.exists()


@pytest.mark.unit
def test_a_copy_onto_an_existing_file_raises_and_keeps_that_file(
    tmp_path: Path,
) -> None:
    """Show that a failed private write reaches the caller and keeps the old file."""
    # Arrange
    source = tmp_path / "source.md"
    source.write_text("new text", encoding="utf-8")
    target = tmp_path / "copy.md"
    target.write_text("old text", encoding="utf-8")

    # Act / Assert
    with pytest.raises(FileExistsError):
        snap.copy_text_file(source=source, target=target)

    assert target.read_text(encoding="utf-8") == "old text"


@pytest.mark.unit
def test_the_latest_marker_is_replaced_atomically(tmp_path: Path) -> None:
    """Show that the latest marker is replaced atomically."""
    # Act
    snap.replace_latest(out_root=tmp_path, name="20261128T000000Z")
    snap.replace_latest(out_root=tmp_path, name="20261128T000001Z")

    # Assert
    latest = tmp_path / "LATEST"
    assert latest.read_text(encoding="utf-8") == "20261128T000001Z\n"
    assert stat.S_IMODE(latest.stat().st_mode) == 0o600
    assert [p.name for p in tmp_path.iterdir()] == ["LATEST"]


# ---------------------------------------------------------------------- the helper


class Recorder:
    """Stand in for ``subprocess.run`` and keep what it was asked to run."""

    def __init__(self, *, code: int = 0, out: bytes = b"out") -> None:
        """Remember the exit code and the output to return."""
        self.calls: list[tuple[list[str], dict[str, object]]] = []
        self.code = code
        self.out = out

    def __call__(self, command: list[str], **kwargs: object) -> object:
        """Record the call and return a made-up completed process."""
        self.calls.append((command, kwargs))
        return subprocess.CompletedProcess(command, self.code, self.out, b"")


@pytest.mark.unit
def test_git_runs_with_fixed_arguments_and_a_scrubbed_environment(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Show that git runs with fixed arguments and a scrubbed environment."""
    # Arrange
    recorder = Recorder()
    monkeypatch.setattr(subprocess, "run", recorder)
    monkeypatch.setenv("GIT_INDEX_FILE", "/decoy")
    monkeypatch.setenv("GIT_DIR", "/decoy")
    monkeypatch.setenv("KEEP_ME", "yes")

    # Act
    out = snap.run_git(repo=tmp_path, args=["status", "--short"])

    # Assert
    assert out == b"out"
    ((command, kwargs),) = recorder.calls
    assert command == [
        "git",
        "-C",
        str(tmp_path),
        "-c",
        "core.fsmonitor=false",
        "--no-pager",
        "status",
        "--short",
    ]
    environment = kwargs["env"]
    assert isinstance(environment, dict)
    assert not [name for name in environment if name.startswith("GIT_")]
    assert environment["KEEP_ME"] == "yes"
    assert kwargs["check"] is False


@pytest.mark.unit
def test_every_diff_excludes_the_data_folder_and_env_files(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Show that every diff excludes the data folder and env files."""
    # Arrange
    recorder = Recorder()
    monkeypatch.setattr(subprocess, "run", recorder)

    snap.diff(repo=tmp_path, staged=True)
    snap.diff(repo=tmp_path, staged=False)

    staged, unstaged = (call[0] for call in recorder.calls)

    # Act
    for command in (staged, unstaged):
        assert "--no-ext-diff" in command
        assert "--no-textconv" in command
        assert ":(exclude)aoc-data" in command
        assert ":(exclude).env*" in command
        assert command.index("--") < command.index(":(exclude)aoc-data")

    # Assert
    assert "--cached" in staged
    assert "--cached" not in unstaged


@pytest.mark.unit
def test_a_failing_git_command_is_a_snapshot_error(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Show that a failing git command is a snapshot error."""
    # Arrange
    monkeypatch.setattr(subprocess, "run", Recorder(code=128))

    # Act / Assert
    with pytest.raises(snap.SnapshotError, match="git status failed"):
        snap.run_git(repo=tmp_path, args=["status"])


@pytest.mark.unit
def test_a_failing_optional_git_command_gives_none(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Show that a failing optional git command gives none."""
    # Act
    monkeypatch.setattr(subprocess, "run", Recorder(code=1))

    # Assert
    assert snap.run_git(repo=tmp_path, args=["rev-parse", "@{u}"], check=False) is None


@pytest.mark.unit
def test_names_from_git_are_split_on_nul() -> None:
    """Show that names from git are split on nul."""
    # Act / Assert
    assert snap.split_names(raw=b"a.py\0dir/b.md\0") == ["a.py", "dir/b.md"]
    assert snap.split_names(raw=b"") == []
    assert snap.split_names(raw=b"with space.txt\0new\nline.txt\0") == [
        "with space.txt",
        "new\nline.txt",
    ]


# ---------------------------------------------------------------------- the arguments


@pytest.mark.unit
def test_the_defaults_come_from_the_script_and_the_home_folder(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    """Show that the defaults come from the script and the home folder."""
    # Arrange
    monkeypatch.setenv("HOME", str(tmp_path))

    # Act
    arguments = snap.parse_arguments(argv=[])

    # Assert
    assert arguments.notes is None
    assert arguments.repo == Path(snap.__file__).resolve().parents[1]
    assert arguments.out_root == arguments.repo / "local" / "session-state"
    assert arguments.claude_dir == tmp_path / ".claude"
    assert arguments.now is None


@pytest.mark.unit
def test_an_unknown_argument_exits_with_two(capsys: pytest.CaptureFixture[str]) -> None:
    """Show that an unknown argument exits with two."""
    # Act / Assert
    with pytest.raises(SystemExit) as caught:
        snap.parse_arguments(argv=["--nope"])

    assert caught.value.code == 2
    assert "--nope" in capsys.readouterr().err
