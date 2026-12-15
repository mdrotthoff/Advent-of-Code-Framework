"""Write the shutdown snapshot of ``docs/session-handoff.md`` (feature 006, FR-014).

Run from the project root, on the owner's words "shut down" (never on the assistant's
own initiative)::

    uv run python tools/session_snapshot.py [--notes FILE] [--repo DIR]
        [--out-root DIR] [--claude-dir DIR] [--now ISO-TIMESTAMP]

The snapshot is built aside in ``<UTC timestamp>.partial``, scanned in full for
token-like text, and renamed to ``<UTC timestamp>`` only when it is clean; then
``LATEST`` is replaced. The script uses the standard library only, calls only ``git``,
never changes the repository, and never reads ``aoc-data/``, the glab configuration,
``.env*`` files or conversation transcripts. See
``specs/006-publishable-foundations/contracts/snapshot-script.md``.

Exit status: 0 on success (the snapshot path is printed), 1 on a finding, an existing
folder or an unreadable file (one line names the problem), 2 on a bad argument.
"""

# Standard libraries
import argparse
import contextlib
import datetime as dt
import os
import re
import shutil
import stat
import subprocess
import sys
import threading
from collections.abc import Generator, Iterator, Sequence
from pathlib import Path

# Third-party packages
# None

# Local application
# None

SESSION_STATE = Path("local") / "session-state"
STAMP_FORMAT = "%Y%m%dT%H%M%SZ"
MAX_BYTES = 1024 * 1024
NOT_SUPPLIED = "not supplied"
SECTIONS = ("decisions", "todo", "gitlab", "plans")
COPY_SUFFIXES = frozenset({".py", ".md", ".toml", ".feature", ".yml", ".yaml", ".txt"})
REFUSED_NAMES = frozenset(
    {
        "accounts.json",
        "tokens.json",
        "users.json",
        "config.json",
        "token2id.json",
        ".tokens.lock",
        ".credentials.json",
    }
)
DATA_FOLDER_VARIABLE = "AOC_FRAMEWORK_DATA_DIR"
PRIVATE_DIR_MODE = 0o700
PRIVATE_FILE_MODE = 0o600
GIT_TIMEOUT = 120.0  # seconds a single git command may run (``run_git``)
STREAM_TIMEOUT = 300.0  # seconds a streamed git command may run (``stream_git``)
# The patterns of docs/session-handoff.md, shared with the history audit. The hashes of
# ``uv.lock`` are written ``hash = "sha256:<hex>"`` and appear in patches whenever the
# lock changes: only those 64 characters are exempt, so a secret behind a bare
# ``sha256:`` prefix is still found. Known limits: exactly 64 hex characters inside a
# ``hash = "sha256:`` entry are treated as a hash; other credential shapes, base64 and
# split strings are not matched.
PATTERNS: dict[str, re.Pattern[str]] = {
    "session cookie": re.compile(r"session=[0-9a-fA-F]{20,}"),
    "GitLab token": re.compile(r"gl(?:pat|cbt|dt|rt)-[A-Za-z0-9_-]{10,}"),
    "GitHub token": re.compile(r"gh[pousr]_[A-Za-z0-9]{20,}"),
    "private key": re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----"),
    "URL credentials": re.compile(r"://[^/\s:@]+:[^/\s@]+@"),
    "long hex string": re.compile(r'(?<!hash = "sha256:)[0-9a-fA-F]{64,}'),
}
EXPIRING = """\
# What expires and how to reload it (as of {as_of})

Nothing here contains a secret.

| Expires or is lost | Reload on restore |
|--------------------|-------------------|
| GitLab login (`glab`) | `glab auth status`; the owner logs in again if it fails. \
The token is never copied. |
| Advent of Code session tokens | Never copied. Run `refresh_token(name=...)` \
interactively (see docs/user-acceptance-testing.md). |
| An open browser window | Gone. A new `refresh_token` call opens a fresh window. |
| Plan mode and tool permissions | Re-enter plan mode and re-grant permissions. |
| Approvals ("yes" to a plan, commit, push, merge request) | Void. Ask again. |
| The session scratchpad and files in `/tmp` | Gone; only what is in the snapshot \
remains. |
| Background commands, monitors, scheduled wake-ups | None survive; recreate them. |
| Merge request, pipeline and branch state | Re-query: `git fetch origin` (never \
with `--prune`), `git status`, `git log`, `glab mr view`, `glab ci status`. |
| The virtual environment and build caches | `uv sync`; `uv run pytest` regenerates \
`coverage/`. |
| Dates and anything time-sensitive | Re-check puzzle unlock times and the like. |
| Anything fetched from the web | Cached pages go stale; fetch again. |
"""


class SnapshotError(Exception):
    """A problem that stops the snapshot (exit status 1); the text names it."""


# ------------------------------------------------------------------------- the scan


def scan_text(text: str) -> list[str]:
    """Return the names of the scan patterns that match ``text``, in a fixed order."""
    return [name for name, pattern in PATTERNS.items() if pattern.search(text)]


def scan_folder(folder: Path) -> list[tuple[str, str]]:
    """Scan every file under ``folder``.

    Args:
        folder: The partial snapshot.

    Returns:
        ``(relative file, pattern name)`` for each finding; never the matching text.
    """
    findings = []
    for path in sorted(folder.rglob("*")):
        if not path.is_file():
            continue
        text = path.read_bytes().decode("utf-8", errors="replace")
        findings += [
            (path.relative_to(folder).as_posix(), name) for name in scan_text(text=text)
        ]
    return findings


# ------------------------------------------------------------------ names and notes


def parse_now(text: str) -> dt.datetime:
    """Parse an ISO timestamp as UTC (a time without a zone is taken as UTC).

    Args:
        text: The ``--now`` value.

    Returns:
        An aware datetime in UTC.

    Raises:
        argparse.ArgumentTypeError: If the text is not an ISO timestamp.
    """
    try:
        moment = dt.datetime.fromisoformat(text)
    except ValueError:
        message = f"not an ISO timestamp: {text!r}"
        raise argparse.ArgumentTypeError(message) from None
    if moment.tzinfo is None:
        return moment.replace(tzinfo=dt.UTC)
    return moment.astimezone(dt.UTC)


def folder_names(now: dt.datetime) -> tuple[str, str]:
    """Return the final folder name and the name of its partial sibling."""
    final = now.strftime(STAMP_FORMAT)
    return final, f"{final}.partial"


def parse_notes(text: str) -> dict[str, str]:
    """Split the notes file into its four sections.

    Args:
        text: The notes: Markdown with ``## decisions``, ``## todo``, ``## gitlab`` and
            ``## plans`` sections (names are case-insensitive, other sections ignored).

    Returns:
        Each section's text, or ``not supplied`` when it is missing or empty.
    """
    found: dict[str, list[str]] = {}
    current: str | None = None
    for line in text.splitlines():
        if line.startswith("## "):
            name = line[3:].strip().lower()
            current = name if name in SECTIONS else None
            if current is not None:
                found.setdefault(current, [])
        elif current is not None:
            found[current].append(line)
    sections = {}
    for name in SECTIONS:
        body = "\n".join(found.get(name, [])).strip()
        sections[name] = body or NOT_SUPPLIED
    return sections


def plan_paths(body: str) -> list[str]:
    """Return the plan file paths listed in the body of the ``## plans`` section."""
    if body == NOT_SUPPLIED:
        return []
    paths = []
    for raw in body.splitlines():
        line = raw.strip().removeprefix("-").removeprefix("*").strip().strip("`")
        if line:
            paths.append(line)
    return paths


# ------------------------------------------------------------------------ refusals


def configured_data_dir() -> Path | None:
    """Return the data folder named by the environment variable, resolved, if any."""
    value = os.environ.get(DATA_FOLDER_VARIABLE, "").strip()
    return Path(value).resolve() if value else None


def refusal(path: Path, data_dir: Path | None) -> str | None:
    """Tell why ``path`` must never be read or written, or ``None`` if it may be.

    Args:
        path: A path the script was given or is about to copy.
        data_dir: The resolved data folder of ``AOC_FRAMEWORK_DATA_DIR``, if set.

    Returns:
        The reason, or ``None``.
    """
    resolved = path.resolve()
    parts = resolved.parts
    reasons = []
    if "aoc-data" in parts:
        reasons.append("is inside an aoc-data folder")
    if any(parts[i : i + 2] == (".config", "glab-cli") for i in range(len(parts))):
        reasons.append("is inside the glab configuration folder")
    if any(part.startswith(".env") for part in parts):
        reasons.append("is an .env file or inside an .env folder")
    if resolved.suffix == ".jsonl":
        reasons.append(f"is a transcript ({resolved.name})")
    if resolved.name in REFUSED_NAMES:
        reasons.append(f"is named {resolved.name}")
    if data_dir is not None and (resolved == data_dir or data_dir in resolved.parents):
        reasons.append("is inside the configured data folder")
    return reasons[0] if reasons else None


def readable_file(path: Path, label: str) -> str | None:
    """Tell why ``path`` cannot be copied (symlink, size, not text), or ``None``.

    Args:
        path: The file to examine without following a symlink.
        label: What the file is, for the message of an unreadable file.

    Returns:
        The reason, or ``None`` when it is a regular, small, UTF-8 file.

    Raises:
        SnapshotError: If the file exists but cannot be opened or read.
    """
    try:
        info = path.lstat()
    except FileNotFoundError:
        return "does not exist"
    if stat.S_ISLNK(info.st_mode):
        return "is a symlink"
    if not stat.S_ISREG(info.st_mode):
        return "is not a regular file"
    if info.st_size > MAX_BYTES:
        return "is over 1 MiB"
    try:
        descriptor = os.open(path, os.O_RDONLY | os.O_NOFOLLOW)
        with os.fdopen(descriptor, "rb") as handle:
            handle.read().decode("utf-8")
    except UnicodeDecodeError:
        return "is not UTF-8 text"
    except OSError as error:
        message = f"the {label} file {path} cannot be read ({type(error).__name__})"
        raise SnapshotError(message) from error
    return None


def copyable_suffix(name: str) -> bool:
    """Tell whether an untracked file of this name may be copied."""
    return Path(name).suffix in COPY_SUFFIXES


def memory_folder(claude_dir: Path, repo: Path) -> Path:
    """Return the project memory folder inside the Claude folder."""
    folder = "-" + str(repo).strip("/").replace("/", "-")
    return claude_dir / "projects" / folder / "memory"


# ----------------------------------------------------------------------- writing


def make_private_dir(path: Path) -> None:
    """Create ``path`` and its missing parents owner-only (0700), whatever the umask."""
    missing = []
    level = path
    while not level.exists():
        missing.append(level)
        level = level.parent
    for folder in reversed(missing):
        folder.mkdir(mode=PRIVATE_DIR_MODE)
        folder.chmod(PRIVATE_DIR_MODE)
    path.chmod(PRIVATE_DIR_MODE)


def write_private(path: Path, text: str) -> None:
    """Create ``path`` (never overwriting) owner-only and write ``text`` to it."""
    descriptor = os.open(
        path, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, PRIVATE_FILE_MODE
    )
    with os.fdopen(descriptor, "w", encoding="utf-8") as handle:
        os.fchmod(handle.fileno(), PRIVATE_FILE_MODE)
        handle.write(text)


def replace_latest(out_root: Path, name: str) -> None:
    """Point ``LATEST`` at ``name`` by an atomic replace."""
    temporary = out_root / f"LATEST.{os.getpid()}.tmp"
    temporary.unlink(missing_ok=True)
    write_private(path=temporary, text=name + "\n")
    temporary.replace(out_root / "LATEST")


# ------------------------------------------------------------------------- git


def git_environment(*, isolate_config: bool = False) -> dict[str, str]:
    """Return the environment of a git child: no ``GIT_*`` variable of the caller.

    Args:
        isolate_config: Also ignore the system-wide git configuration (the global
            one is chosen by ``HOME``, which the caller controls).

    Returns:
        A copy of the environment, without any variable that starts with ``GIT_``.
    """
    environment = {
        key: value for key, value in os.environ.items() if not key.startswith("GIT_")
    }
    if isolate_config:
        environment["GIT_CONFIG_NOSYSTEM"] = "1"
    return environment


def git_command(*, repo: Path) -> list[str]:
    """Return the fixed start of every git command on ``repo``."""
    return ["git", "-C", str(repo), "-c", "core.fsmonitor=false", "--no-pager"]


@contextlib.contextmanager
def stream_git(
    repo: Path, args: Sequence[str], *, isolate_config: bool = False
) -> Generator[Iterator[bytes]]:
    """Run ``git`` and yield its standard output line by line, as bytes.

    The output is never held in memory as a whole. Standard error is discarded
    (never a pipe, so it cannot fill and block the child). When the block ends
    normally the exit status is checked; when it ends with an error, or early,
    the child is terminated and reaped.

    Args:
        repo: The working tree.
        args: The git sub-command and its arguments (fixed by the caller).
        isolate_config: Also ignore the system-wide git configuration.

    Yields:
        An iterator over the lines of standard output, newline included.

    Raises:
        SnapshotError: If git exits with a non-zero status after the block, or runs
            longer than ``STREAM_TIMEOUT`` seconds (it is then killed).
    """
    child = subprocess.Popen(  # noqa: S603  # fixed git arguments, no shell
        [*git_command(repo=repo), *args],
        stdout=subprocess.PIPE,
        stderr=subprocess.DEVNULL,
        env=git_environment(isolate_config=isolate_config),
    )
    stream = child.stdout
    if stream is None:  # pragma: no cover  # PIPE always gives a stream
        message = "git gave no output stream"
        raise SnapshotError(message)
    timed_out = threading.Event()

    def give_up() -> None:
        """Kill the child once it has run too long; the stream then ends."""
        timed_out.set()
        child.kill()

    # A timer, because a blocked read of the pipe cannot be given a limit itself.
    timer = threading.Timer(STREAM_TIMEOUT, give_up)
    timer.daemon = True
    timer.start()
    try:
        yield iter(stream.readline, b"")
    except BaseException:
        child.terminate()
        raise
    finally:
        timer.cancel()
        timer.join()  # the timer thread has ended when the block ends
        stream.close()
        status = child.wait()
    if timed_out.is_set():
        message = f"git {args[0]} timed out after {STREAM_TIMEOUT:g} seconds"
        raise SnapshotError(message)
    if status != 0:
        message = f"git {args[0]} failed"
        raise SnapshotError(message)


def run_git(repo: Path, args: Sequence[str], *, check: bool = True) -> bytes | None:
    """Run ``git`` on ``repo`` with fixed arguments and no ``GIT_*`` variables.

    Args:
        repo: The working tree.
        args: The git sub-command and its arguments (fixed by the caller).
        check: Raise on a non-zero exit status; otherwise return ``None`` for it.

    Returns:
        The standard output.

    Raises:
        SnapshotError: If ``check`` is true and git fails, or if git runs longer than
            ``GIT_TIMEOUT`` seconds (whatever ``check`` is).
    """
    try:
        done = subprocess.run(  # noqa: S603  # fixed git arguments, no shell
            [*git_command(repo=repo), *args],
            capture_output=True,
            check=False,
            env=git_environment(),
            timeout=GIT_TIMEOUT,
        )
    except subprocess.TimeoutExpired as error:
        message = f"git {args[0]} timed out after {GIT_TIMEOUT:g} seconds"
        raise SnapshotError(message) from error
    if done.returncode != 0:
        if check:
            message = f"git {args[0]} failed"
            raise SnapshotError(message)
        return None
    return done.stdout


def git_text(repo: Path, args: Sequence[str]) -> str:
    """Return the output of a git command as text (undecodable bytes replaced)."""
    return (run_git(repo=repo, args=args) or b"").decode("utf-8", errors="replace")


def diff(repo: Path, *, staged: bool) -> bytes:
    """Return the patch of the staged or unstaged changes, without secret paths."""
    args = ["diff", "--no-ext-diff", "--no-textconv"]
    if staged:
        args.append("--cached")
    args += ["--", ":(exclude)aoc-data", ":(exclude).env*"]
    return run_git(repo=repo, args=args) or b""


def split_names(raw: bytes) -> list[str]:
    """Split git's NUL-separated output into names."""
    return [name.decode("utf-8", errors="replace") for name in raw.split(b"\0") if name]


# ------------------------------------------------------------------- arguments


def default_repo() -> Path:
    """Return the repository root found from this file's own path."""
    return Path(__file__).resolve().parents[1]


def parse_arguments(argv: Sequence[str] | None) -> argparse.Namespace:
    """Parse the command line (exit status 2 on a bad argument)."""
    repo = default_repo()
    parser = argparse.ArgumentParser(
        prog="session_snapshot.py", description="Write the shutdown snapshot."
    )
    parser.add_argument("--notes", type=Path, default=None, help="notes file")
    parser.add_argument("--repo", type=Path, default=repo, help="working tree")
    parser.add_argument("--out-root", type=Path, default=None, help="snapshot folder")
    parser.add_argument(
        "--claude-dir", type=Path, default=Path.home() / ".claude", help="plans/memory"
    )
    parser.add_argument(
        "--now", type=parse_now, default=None, help="fixed ISO timestamp (tests)"
    )
    arguments = parser.parse_args(argv)
    if arguments.out_root is None:
        arguments.out_root = arguments.repo / SESSION_STATE
    return arguments


# ------------------------------------------------------------------- the snapshot


def check_inputs(arguments: argparse.Namespace) -> None:
    """Refuse any given path that must never be read or written.

    Raises:
        SnapshotError: If ``--repo``, ``--out-root``, ``--claude-dir`` or ``--notes``
            names a forbidden path.
    """
    data_dir = configured_data_dir()
    given = {
        "--repo": arguments.repo,
        "--out-root": arguments.out_root,
        "--claude-dir": arguments.claude_dir,
        "--notes": arguments.notes,
    }
    for label, path in given.items():
        if path is None:
            continue
        reason = refusal(path=path, data_dir=data_dir)
        if reason is not None:
            message = f"{label} {path} is refused: it {reason}"
            raise SnapshotError(message)


def read_notes(arguments: argparse.Namespace) -> dict[str, str]:
    """Read and scan the notes file (before anything is copied) and split it.

    Raises:
        SnapshotError: If the notes file cannot be copied (see ``readable_file``) or
            holds
            token-like text.
    """
    if arguments.notes is None:
        return parse_notes(text="")
    reason = readable_file(path=arguments.notes, label="notes")
    if reason is not None:
        message = f"the notes file {arguments.notes} {reason}"
        raise SnapshotError(message)
    text = arguments.notes.read_text(encoding="utf-8")
    hit = scan_text(text=text)
    if hit:
        message = f"the notes file {arguments.notes} holds token-like text ({hit[0]})"
        raise SnapshotError(message)
    return parse_notes(text=text)


def copy_text_file(source: Path, target: Path) -> None:
    """Copy one small text file (already checked) into the partial folder."""
    make_private_dir(path=target.parent)
    write_private(path=target, text=source.read_text(encoding="utf-8"))


def copy_plans(
    arguments: argparse.Namespace, sections: dict[str, str], partial: Path
) -> list[str]:
    """Copy the plan files listed in the notes; return what was copied.

    Raises:
        SnapshotError: If a listed plan file is refused, is not below the plans
            folder, or
            cannot be copied (see ``readable_file``).
    """
    plans = (arguments.claude_dir / "plans").resolve()
    data_dir = configured_data_dir()
    copied = []
    for listed in plan_paths(body=sections["plans"]):
        path = Path(listed)
        reason = refusal(path=path, data_dir=data_dir)
        if reason is None and plans not in path.resolve().parents:
            reason = f"is not below {plans}"
        if reason is None:
            reason = readable_file(path=path, label="plan")
        if reason is not None:
            message = f"the plan file {path} {reason}"
            raise SnapshotError(message)
        copy_text_file(source=path, target=partial / "plan" / path.name)
        copied.append(path.name)
    return copied


def copy_memory(arguments: argparse.Namespace, partial: Path) -> list[str]:
    """Copy the project memory files; return what was copied.

    Raises:
        SnapshotError: If a memory file is refused or cannot be copied (see
            ``readable_file``).
    """
    folder = memory_folder(claude_dir=arguments.claude_dir, repo=arguments.repo)
    if not folder.is_dir() or folder.is_symlink():
        return []
    copied = []
    for path in sorted(folder.glob("*.md")):
        reason = refusal(path=path, data_dir=configured_data_dir())
        if reason is None:
            reason = readable_file(path=path, label="memory")
        if reason is not None:
            message = f"the memory file {path} {reason}"
            raise SnapshotError(message)
        copy_text_file(source=path, target=partial / "memory" / path.name)
        copied.append(path.name)
    return copied


def write_git_state(
    arguments: argparse.Namespace, partial: Path
) -> tuple[list[str], list[str]]:
    """Write ``git/``; return the untracked names copied and those not copied."""
    repo = arguments.repo
    git_folder = partial / "git"
    make_private_dir(path=git_folder)
    upstream = run_git(
        repo=repo,
        args=["rev-parse", "--abbrev-ref", "--symbolic-full-name", "@{u}"],
        check=False,
    )
    branch = [
        "branch: " + git_text(repo=repo, args=["branch", "--show-current"]).strip(),
        "HEAD: " + git_text(repo=repo, args=["rev-parse", "HEAD"]).strip(),
        "upstream: "
        + (upstream.decode("utf-8", errors="replace").strip() if upstream else "none"),
    ]
    write_private(path=git_folder / "branch.txt", text="\n".join(branch) + "\n")
    write_private(
        path=git_folder / "status.txt",
        text=git_text(repo=repo, args=["status", "--short", "--branch"]),
    )
    write_private(
        path=git_folder / "stash.txt", text=git_text(repo=repo, args=["stash", "list"])
    )
    unpushed = run_git(repo=repo, args=["log", "--oneline", "@{u}..HEAD"], check=False)
    write_private(
        path=git_folder / "unpushed.txt",
        text=unpushed.decode("utf-8", errors="replace") if unpushed else "none\n",
    )
    for name, staged in (("staged.patch", True), ("unstaged.patch", False)):
        patch = diff(repo=repo, staged=staged).decode("utf-8", errors="replace")
        write_private(path=git_folder / name, text=patch)
    return copy_untracked(arguments=arguments, git_folder=git_folder)


def copy_untracked(
    arguments: argparse.Namespace, git_folder: Path
) -> tuple[list[str], list[str]]:
    """Write ``untracked.txt`` and copy the small, safe untracked text files."""
    repo = arguments.repo
    out_root = arguments.out_root.resolve()
    raw = run_git(repo=repo, args=["ls-files", "-z", "--others", "--exclude-standard"])
    names = []
    for name in split_names(raw=raw or b""):
        path = (repo / name).resolve(strict=False)
        if path == out_root or out_root in path.parents:
            continue  # an earlier snapshot is never copied into the next one
        names.append(name)
    write_private(path=git_folder / "untracked.txt", text="\n".join(names) + "\n")
    copied: list[str] = []
    skipped: list[str] = []
    for name in names:
        path = repo / name
        reason = None
        if not copyable_suffix(name=name):
            reason = "suffix not copied"
        elif refusal(path=path, data_dir=configured_data_dir()) is not None:
            reason = "refused"
        else:
            reason = readable_file(path=path, label=name)
        if reason is not None:
            skipped.append(f"{name}: {reason}")
            continue
        copy_text_file(source=path, target=git_folder / "untracked" / name)
        copied.append(name)
    return copied, skipped


def restore_text(
    name: str, branch_file: Path, skipped: list[str], notes: dict[str, str]
) -> str:
    """Return ``RESTORE.md``: the manifest and the steps for a fresh session."""
    state = branch_file.read_text(encoding="utf-8").strip().replace("\n", "; ")
    lines = [
        f"# Restore (snapshot {name})",
        "",
        f"Git state when written: {state}",
        "",
        "1. At the project root read `LATEST`, then this file, `decisions.md`,",
        "   `todo.md` and `gitlab.md`.",
        "2. Verify git: `git branch --show-current`, `git rev-parse HEAD`,",
        "   `git status`; apply `git/staged.patch` or `git/unstaged.patch` only if the",
        "   working tree is missing those changes.",
        "3. Re-enter plan mode (docs/working-agreements.md); copies of plans are in",
        "   `plan/` and of the memory in `memory/`.",
        "4. Work through `expiring.md`, reloading each item; re-ask every approval.",
        "5. Resume at the next step in `decisions.md`.",
        "",
        "Snapshots are kept; the owner deletes old ones.",
        "",
        "Not copied (listed, not read): " + (", ".join(skipped) if skipped else "none"),
        "",
        "Transcript (by path only): ~/.claude/projects/<project>/<session>.jsonl",
        "",
    ]
    if notes["plans"] == NOT_SUPPLIED:
        lines.append("No plan files were listed in the notes.")
    return "\n".join(lines) + "\n"


def build(arguments: argparse.Namespace, notes: dict[str, str], partial: Path) -> None:
    """Write every file of the snapshot into the (new) ``partial`` folder."""
    now = arguments.now or dt.datetime.now(dt.UTC)
    final, _ = folder_names(now=now)
    make_private_dir(path=partial / "plan")
    make_private_dir(path=partial / "memory")
    copy_plans(arguments=arguments, sections=notes, partial=partial)
    copy_memory(arguments=arguments, partial=partial)
    _, skipped = write_git_state(arguments=arguments, partial=partial)
    for section in ("decisions", "todo", "gitlab"):
        write_private(path=partial / f"{section}.md", text=notes[section] + "\n")
    write_private(
        path=partial / "expiring.md", text=EXPIRING.format(as_of=now.date().isoformat())
    )
    write_private(
        path=partial / "RESTORE.md",
        text=restore_text(
            name=final,
            branch_file=partial / "git" / "branch.txt",
            skipped=skipped,
            notes=notes,
        ),
    )


def publish(partial: Path, final: Path) -> None:
    """Scan the finished partial folder and rename it to ``final`` when it is clean.

    Raises:
        SnapshotError: On token-like text (the file and the pattern are named, never
            the text) or when ``final`` appeared meanwhile.
    """
    findings = scan_folder(folder=partial)
    if findings:
        file, pattern = findings[0]
        message = f"token-like text ({pattern}) in {file}; no snapshot was kept"
        raise SnapshotError(message)
    if final.exists():
        message = f"the snapshot folder {final} already exists; nothing was changed"
        raise SnapshotError(message)
    partial.replace(final)


def snapshot(arguments: argparse.Namespace) -> Path:
    """Build, scan and publish the snapshot; return its folder.

    Raises:
        SnapshotError: On a finding, an existing folder, a stale partial folder or an
            unreadable file; nothing complete or partial is left behind by this run.
    """
    check_inputs(arguments=arguments)
    notes = read_notes(arguments=arguments)
    now = arguments.now or dt.datetime.now(dt.UTC)
    final_name, partial_name = folder_names(now=now)
    out_root = arguments.out_root
    final = out_root / final_name
    partial = out_root / partial_name
    if final.exists():
        message = f"the snapshot folder {final} already exists; nothing was changed"
        raise SnapshotError(message)
    make_private_dir(path=out_root)
    try:
        partial.mkdir(mode=PRIVATE_DIR_MODE)
    except FileExistsError:
        message = f"a stale partial folder {partial} exists; remove it and run again"
        raise SnapshotError(message) from None
    try:
        partial.chmod(PRIVATE_DIR_MODE)
        build(arguments=arguments, notes=notes, partial=partial)
        publish(partial=partial, final=final)
    except BaseException:
        shutil.rmtree(partial, ignore_errors=True)
        raise
    replace_latest(out_root=out_root, name=final_name)
    return final


def main(argv: Sequence[str] | None = None) -> int:
    """Run the script; return the exit status (0, 1 or 2)."""
    try:
        arguments = parse_arguments(argv=argv)
    except SystemExit as error:
        return error.code if isinstance(error.code, int) else 2
    try:
        folder = snapshot(arguments=arguments)
    except SnapshotError as error:
        sys.stderr.write(f"session_snapshot: {error}\n")
        return 1
    sys.stdout.write(f"{folder}\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
