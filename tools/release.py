"""Bump the package version and add the change-log entry in one step.

Run from the project root, in the close-out merge request of a feature (never on the
assistant's own initiative)::

    uv run python -m tools.release --summary FILE [--bump minor|patch|major]
        [--date YYYY-MM-DD] [--repo DIR] [--apply]

Each feature is one MINOR release, so ``minor`` is the default; ``patch`` is for a
fix-only release and ``major`` must be named. Without ``--apply`` the script is a dry
run: it prints the plan and the new entry and writes nothing. With ``--apply`` it writes
four files, all or nothing:

* ``src/aoc_framework/_about.py`` (``VERSION``, the one source of the version),
* ``pyproject.toml`` (``[project].version``),
* ``CHANGELOG.md`` (a new ``## [X.Y.Z] - YYYY-MM-DD`` entry above the newest one),
* ``uv.lock`` (the ``version`` line of the project's own entry; nothing is resolved).

Each write is atomic; after the four writes ``uv lock --check --offline`` confirms that
the lock still matches the project file. If any step fails, every file already written
is restored. The
script only reads git state (the branch and whether tracked files are modified); it
never commits, tags, pushes or switches branches. It refuses on ``main``, with
uncommitted changes to tracked files, when the three versions disagree (guard V1), when
the change log's newest entry is not the current version (guard V2), and when the date
is not an ISO date or is before the newest entry. The summary file holds the entry's
body (``### Added`` and the other Keep a Changelog headings, each with ``- `` bullets)
and is scanned for token-like text. The script uses the standard library only.

Exit status: 0 on success, 1 on a refusal or a failure (one line names the problem),
2 on a bad argument.
"""

# Standard libraries
import argparse
import datetime as dt
import re
import shutil
import subprocess
import sys
import tomllib
from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path

# Third-party packages
# None
# Local application
from tools import session_snapshot

ABOUT = Path("src") / "aoc_framework" / "_about.py"
PROJECT_FILE = Path("pyproject.toml")
LOCK_FILE = Path("uv.lock")
CHANGELOG = Path("CHANGELOG.md")
BUMPS = ("major", "minor", "patch")
LOCK_TIMEOUT = 120.0  # seconds a ``uv lock --check`` may run before it is given up
HEADINGS = ("Added", "Changed", "Deprecated", "Removed", "Fixed", "Security")
VERSION_TEXT = re.compile(r"(0|[1-9]\d*)\.(0|[1-9]\d*)\.(0|[1-9]\d*)")
DATE_TEXT = re.compile(r"\d{4}-\d{2}-\d{2}")
ENTRY_HEADING = re.compile(r"^## \[(\d+\.\d+\.\d+)\] - (\d{4}-\d{2}-\d{2})$")
ABOUT_LINE = re.compile(r'^VERSION = "([^"]*)"$', re.MULTILINE)
PROJECT_LINE = re.compile(r'^version = "[^"]*"$')
LOCK_NAME_LINE = re.compile(r'^name = "([^"]*)"$')


class ReleaseError(Exception):
    """A problem that stops the release (exit status 1); the text names it."""


@dataclass(frozen=True)
class Release:
    """What one run would do: the versions, the entry and the new text of each file."""

    old: str
    new: str
    bump: str
    date: str
    entry: str
    files: dict[Path, str]


# ------------------------------------------------------------------ version arithmetic


def next_version(*, current: str, bump: str) -> str:
    """Return the version after ``current`` for the bump kind ``bump``.

    Args:
        current: The current ``MAJOR.MINOR.PATCH`` version.
        bump: ``major``, ``minor`` or ``patch``.

    Returns:
        The next version; the numbers below the bumped one are reset to zero.

    Raises:
        ReleaseError: If ``current`` is not three numbers or ``bump`` is unknown.
    """
    match = VERSION_TEXT.fullmatch(current)
    if match is None:
        message = f"the version {current!r} is not MAJOR.MINOR.PATCH"
        raise ReleaseError(message)
    major, minor, patch = (int(part) for part in match.groups())
    if bump == "major":
        return f"{major + 1}.0.0"
    if bump == "minor":
        return f"{major}.{minor + 1}.0"
    if bump == "patch":
        return f"{major}.{minor}.{patch + 1}"
    message = f"unknown bump kind {bump!r} (use one of {', '.join(BUMPS)})"
    raise ReleaseError(message)


def today() -> str:
    """Return today's date in UTC as ``YYYY-MM-DD``."""
    return dt.datetime.now(dt.UTC).date().isoformat()


def check_date(*, date: str, previous: str) -> None:
    """Refuse a date that is not an ISO date or is before ``previous``.

    Raises:
        ReleaseError: If ``date`` is not an ISO date or is before ``previous``.
    """
    valid = DATE_TEXT.fullmatch(date) is not None
    if valid:
        try:
            dt.date.fromisoformat(date)
        except ValueError:
            valid = False
    if not valid:
        message = f"the date {date!r} is not an ISO date (YYYY-MM-DD)"
        raise ReleaseError(message)
    if date < previous:
        message = f"the date {date} is before the newest entry ({previous})"
        raise ReleaseError(message)


# ----------------------------------------------------------------------- the summary


def read_summary(*, text: str) -> str:
    """Check the summary's layout and return it without outer blank lines.

    The layout is one or more ``### <heading>`` lines (a Keep a Changelog heading),
    each followed by ``- `` bullets that may continue on indented lines. Token-like
    text is refused by pattern name; the text itself is never shown.

    Raises:
        ReleaseError: If the summary is empty, breaks the layout or looks like a token.
    """
    body = text.strip()
    if not body:
        message = "the summary is empty"
        raise ReleaseError(message)
    names = session_snapshot.scan_text(text=body)
    if names:
        message = f"the summary matches the scan pattern {', '.join(names)}"
        raise ReleaseError(message)
    heading = None
    bullets = 0
    for number, line in enumerate(body.splitlines(), start=1):
        if not line.strip():
            continue
        if line.startswith("### "):
            _require_bullet(heading=heading, bullets=bullets)
            heading = line[4:].strip()
            bullets = 0
            if heading not in HEADINGS:
                message = f"line {number}: unknown heading (use {', '.join(HEADINGS)})"
                raise ReleaseError(message)
        else:
            problem = _line_problem(line=line, heading=heading, bullets=bullets)
            if problem:
                message = f"line {number}: {problem}"
                raise ReleaseError(message)
            bullets += line.startswith("- ")
    _require_bullet(heading=heading, bullets=bullets)
    return body


def _line_problem(*, line: str, heading: str | None, bullets: int) -> str | None:
    """Return what is wrong with a line that is not a ``###`` heading, or ``None``."""
    if line.startswith("#"):
        return "only ### headings are allowed"
    if line.rstrip() == "-":
        return "a bullet has no text"
    if line.startswith("- "):
        return None if heading is not None else "a bullet comes before any heading"
    if line.startswith("  ") and bullets:
        return None
    return "expected a bullet (- text)"


def _require_bullet(*, heading: str | None, bullets: int) -> None:
    """Refuse a heading that has no bullet under it."""
    if heading is not None and bullets == 0:
        message = f"the heading {heading!r} has no bullet"
        raise ReleaseError(message)


# ------------------------------------------------------------------------- the entry


def render_entry(*, version: str, date: str, body: str) -> str:
    """Return the change-log entry for ``version``."""
    return f"## [{version}] - {date}\n\n{body}\n"


def insert_entry(*, changelog: str, entry: str) -> str:
    """Return ``changelog`` with ``entry`` above its newest entry (or at the end)."""
    first = re.search(r"^## \[", changelog, re.MULTILINE)
    if first is None:
        return changelog.rstrip("\n") + "\n\n" + entry
    return changelog[: first.start()] + entry + "\n" + changelog[first.start() :]


def entries(*, changelog: str) -> list[tuple[str, str]]:
    """Return ``(version, date)`` of every entry, in file order (newest first).

    Raises:
        ReleaseError: If a ``## `` line is not ``## [X.Y.Z] - YYYY-MM-DD``.
    """
    found = []
    for number, line in enumerate(changelog.splitlines(), start=1):
        if not line.startswith("## "):
            continue
        match = ENTRY_HEADING.match(line)
        if match is None:
            message = f"CHANGELOG.md line {number} is not '## [X.Y.Z] - YYYY-MM-DD'"
            raise ReleaseError(message)
        found.append((match.group(1), match.group(2)))
    return found


# ------------------------------------------------------ reading and setting versions


def about_version(*, text: str) -> str:
    """Return ``VERSION`` from the text of ``_about.py``.

    Raises:
        ReleaseError: If the text has no ``VERSION`` line.
    """
    match = ABOUT_LINE.search(text)
    if match is None:
        message = "_about.py has no VERSION line"
        raise ReleaseError(message)
    return match.group(1)


def set_about_version(*, text: str, new: str) -> str:
    """Return the text of ``_about.py`` with ``VERSION`` set to ``new``."""
    about_version(text=text)
    return ABOUT_LINE.sub(f'VERSION = "{new}"', text, count=1)


def project_version(*, text: str) -> str:
    """Return ``[project].version`` from the text of ``pyproject.toml``.

    Raises:
        ReleaseError: If the text is not TOML or has no ``[project]`` version.
    """
    try:
        version = tomllib.loads(text)["project"]["version"]
    except (tomllib.TOMLDecodeError, KeyError) as error:
        message = "pyproject.toml has no readable [project] version"
        raise ReleaseError(message) from error
    return str(version)


def project_name(*, text: str) -> str:
    """Return ``[project].name`` from the text of ``pyproject.toml``.

    Raises:
        ReleaseError: If the text is not TOML or has no ``[project]`` name.
    """
    try:
        return str(tomllib.loads(text)["project"]["name"])
    except (tomllib.TOMLDecodeError, KeyError) as error:
        message = "pyproject.toml has no readable [project] name"
        raise ReleaseError(message) from error


def set_project_version(*, text: str, new: str) -> str:
    """Return ``pyproject.toml`` text with ``[project].version`` set to ``new``.

    Only the ``[project]`` table is touched; a ``version`` line in another table stays.

    Raises:
        ReleaseError: If the ``[project]`` table has no ``version`` line.
    """
    lines = text.splitlines(keepends=True)
    in_project = False
    for index, line in enumerate(lines):
        stripped = line.strip()
        if stripped.startswith("["):
            in_project = stripped == "[project]"
        elif in_project and PROJECT_LINE.match(stripped):
            ending = line[len(line.rstrip("\r\n")) :]
            lines[index] = f'version = "{new}"{ending}'
            return "".join(lines)
    message = "pyproject.toml has no [project] version line"
    raise ReleaseError(message)


def lock_version(*, text: str, name: str) -> str:
    """Return the version of package ``name`` in the text of ``uv.lock`` (or a note).

    Raises:
        ReleaseError: If the text is not valid TOML.
    """
    try:
        packages = tomllib.loads(text).get("package", [])
    except tomllib.TOMLDecodeError as error:
        message = "uv.lock is not valid TOML"
        raise ReleaseError(message) from error
    wanted = _normalise_name(name=name)
    for package in packages:
        if _normalise_name(name=str(package.get("name", ""))) == wanted:
            return str(package.get("version", "not found"))
    return "not found"


def _normalise_name(*, name: str) -> str:
    """Return ``name`` in the form packages are compared in (PEP 503)."""
    return re.sub(r"[-_.]+", "-", name).lower()


def set_lock_version(*, text: str, name: str, new: str) -> str:
    """Return ``text`` with the version of the entry for ``name`` set to ``new``.

    Only that one line changes: a release changes the project's own version and no
    dependency, so the lock needs no new resolution.

    Raises:
        ReleaseError: If the text is not valid TOML, or it does not hold exactly one
            entry for ``name`` whose ``version`` line follows its ``name`` line.
    """
    wanted = _normalise_name(name=name)
    try:
        packages = tomllib.loads(text).get("package", [])
    except tomllib.TOMLDecodeError as error:
        message = "uv.lock is not valid TOML"
        raise ReleaseError(message) from error
    matching = [
        package
        for package in packages
        if _normalise_name(name=str(package.get("name", ""))) == wanted
    ]
    lines = text.splitlines(keepends=True)
    for index, line in enumerate(lines[:-1]):
        found = LOCK_NAME_LINE.match(line.rstrip("\r\n"))
        following = lines[index + 1]
        if (
            len(matching) == 1
            and found
            and _normalise_name(name=found[1]) == wanted
            and PROJECT_LINE.match(following.rstrip("\r\n"))
        ):
            ending = following[len(following.rstrip("\r\n")) :]
            lines[index + 1] = f'version = "{new}"{ending}'
            return "".join(lines)
    message = f"uv.lock does not hold exactly one entry with a version for {name}"
    raise ReleaseError(message)


def check_versions(*, about: str, project: str, lock: str, top: str | None) -> None:
    """Refuse a state where the versions or the change log disagree (guards V1, V2).

    Raises:
        ReleaseError: If the three versions differ (V1), or the change log has no
            entry or
            its newest entry is not the version (V2).
    """
    if not about == project == lock:
        message = (
            f"V1: _about.py={about}, pyproject.toml={project}, uv.lock={lock}; "
            "edit _about.py and pyproject.toml together, then run uv lock"
        )
        raise ReleaseError(message)
    if top is None:
        message = "V2: CHANGELOG.md has no entries"
        raise ReleaseError(message)
    if top != about:
        message = f"V2: CHANGELOG.md top entry {top} is not the version {about}"
        raise ReleaseError(message)


# ------------------------------------------------------------------------ files, git


def read_file(*, repo: Path, name: Path) -> str:
    """Return the text of ``repo / name``, or refuse naming the file.

    Raises:
        ReleaseError: If the file cannot be read as UTF-8 text.
    """
    try:
        return (repo / name).read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as error:
        message = f"cannot read {name.as_posix()}"
        raise ReleaseError(message) from error


def write_atomic(*, path: Path, text: str) -> None:
    """Write ``text`` to ``path`` through a temporary file, keeping the file's mode."""
    temporary = path.with_name(path.name + ".tmp")
    try:
        temporary.write_bytes(text.encode("utf-8"))
        shutil.copymode(path, temporary)
        temporary.replace(path)
    finally:
        temporary.unlink(missing_ok=True)


def check_lock(*, repo: Path) -> None:
    """Confirm with ``uv lock --check --offline`` that the lock matches the project.

    The check needs no package metadata, so it works without a network.

    Raises:
        ReleaseError: If ``uv`` is missing, the check fails, or it runs longer than
            ``LOCK_TIMEOUT`` seconds.
    """
    uv = shutil.which("uv")
    if uv is None:
        message = "uv is not on PATH"
        raise ReleaseError(message)
    try:
        done = subprocess.run(  # noqa: S603  # fixed command, no shell
            [uv, "lock", "--check", "--offline"],
            cwd=repo,
            capture_output=True,
            text=True,
            check=False,
            timeout=LOCK_TIMEOUT,
        )
    except subprocess.TimeoutExpired as error:
        message = f"uv lock --check timed out after {LOCK_TIMEOUT:g} seconds"
        raise ReleaseError(message) from error
    if done.returncode != 0:
        detail = (done.stderr.strip().splitlines() or ["no output"])[-1]
        message = f"uv lock --check failed: {detail}"
        raise ReleaseError(message)


def check_git(*, repo: Path) -> None:
    """Refuse on ``main``, on a detached head and with modified tracked files.

    Raises:
        ReleaseError: If ``repo`` is not a git repository, the branch is ``main`` or a
            detached head, or a tracked file is modified.
    """
    if not (repo / ".git").exists():
        message = f"{repo} is not a git repository"
        raise ReleaseError(message)
    branch = session_snapshot.git_text(repo=repo, args=["branch", "--show-current"])
    if branch.strip() in {"", "main"}:
        message = (
            "refusing to release on main or a detached head; use the feature branch"
        )
        raise ReleaseError(message)
    status = session_snapshot.run_git(
        repo=repo, args=["status", "--porcelain", "--untracked-files=no"]
    )
    if status:
        message = "uncommitted changes in tracked files; commit or stash them first"
        raise ReleaseError(message)


# ---------------------------------------------------------------------- the run itself


def prepare(*, arguments: argparse.Namespace) -> Release:
    """Check everything and compute the new text of each file; write nothing.

    Raises:
        ReleaseError: On any refusal listed in the module docstring.
    """
    repo: Path = arguments.repo
    check_git(repo=repo)
    about = read_file(repo=repo, name=ABOUT)
    project = read_file(repo=repo, name=PROJECT_FILE)
    lock = read_file(repo=repo, name=LOCK_FILE)
    changelog = read_file(repo=repo, name=CHANGELOG)
    found = entries(changelog=changelog)
    current = about_version(text=about)
    check_versions(
        about=current,
        project=project_version(text=project),
        lock=lock_version(text=lock, name=project_name(text=project)),
        top=found[0][0] if found else None,
    )
    try:
        summary = arguments.summary.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as error:
        message = f"cannot read the summary file {arguments.summary.name}"
        raise ReleaseError(message) from error
    body = read_summary(text=summary)
    date = arguments.date or today()
    check_date(date=date, previous=found[0][1])
    new = next_version(current=current, bump=arguments.bump)
    entry = render_entry(version=new, date=date, body=body)
    files = {
        ABOUT: set_about_version(text=about, new=new),
        PROJECT_FILE: set_project_version(text=project, new=new),
        CHANGELOG: insert_entry(changelog=changelog, entry=entry),
        LOCK_FILE: set_lock_version(
            text=lock, name=project_name(text=project), new=new
        ),
    }
    return Release(
        old=current, new=new, bump=arguments.bump, date=date, entry=entry, files=files
    )


def apply(*, release: Release, repo: Path) -> None:
    """Write the files, then check the lock; restore everything if a step fails.

    Raises:
        ReleaseError: If the lock check fails (after the restore).
        OSError: If a write fails (after the restore).
    """
    originals = {name: read_file(repo=repo, name=name) for name in release.files}
    written: list[Path] = []
    try:
        for name, text in release.files.items():
            write_atomic(path=repo / name, text=text)
            written.append(name)
        check_lock(repo=repo)
    except (ReleaseError, OSError):
        for name in reversed(written):
            write_atomic(path=repo / name, text=originals[name])
        raise


def describe(*, release: Release, applied: bool) -> str:
    """Return the report printed after a dry run or an applied release."""
    names = [name.as_posix() for name in release.files]
    head = "release" if applied else "release (dry run, nothing written)"
    verb = "changed" if applied else "would change"
    lines = [
        f"{head}: {release.old} -> {release.new} ({release.bump}), {release.date}",
        f"{verb}:",
        *(f"  {name}" for name in names),
        "new change-log entry:",
        release.entry.rstrip("\n"),
    ]
    if applied:
        lines.append("next: review with git diff, then commit (the script never does).")
    return "\n".join(lines) + "\n"


# ------------------------------------------------------------------- arguments, main


def parse_arguments(*, argv: Sequence[str] | None) -> argparse.Namespace:
    """Parse the command line (exit status 2 on a bad argument)."""
    parser = argparse.ArgumentParser(
        prog="python -m tools.release",
        description="Bump the version and add the change-log entry.",
    )
    parser.add_argument("--summary", type=Path, required=True, help="entry body file")
    parser.add_argument("--bump", choices=BUMPS, default="minor", help="default minor")
    parser.add_argument("--date", default=None, help="YYYY-MM-DD (default: today, UTC)")
    parser.add_argument(
        "--repo",
        type=Path,
        default=session_snapshot.default_repo(),
        help="project root",
    )
    parser.add_argument(
        "--apply", action="store_true", help="write the files (default: dry run)"
    )
    return parser.parse_args(argv)


def main(*, argv: Sequence[str] | None = None) -> int:
    """Run the script; return the exit status (0, 1 or 2)."""
    try:
        arguments = parse_arguments(argv=argv)
    except SystemExit as error:
        return error.code if isinstance(error.code, int) else 2
    try:
        release = prepare(arguments=arguments)
        if arguments.apply:
            apply(release=release, repo=arguments.repo)
    except (ReleaseError, session_snapshot.SnapshotError, OSError) as error:
        sys.stderr.write(f"release: {' '.join(str(error).split())}\n")
        return 1
    sys.stdout.write(describe(release=release, applied=arguments.apply))
    return 0


if __name__ == "__main__":
    raise SystemExit(main(argv=None))
