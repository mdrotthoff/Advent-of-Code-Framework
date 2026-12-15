"""Read-only audit of the whole git history before anything is published.

Run from the project root, by the owner only (never from CI or a background job)::

    uv run python -m tools.history_audit [--repo DIR] [--data FILE] [--allow-stale]
        [--staged [--message FILE]] [--reveal-paths]

The audit reads every commit that every branch, tag and remote-tracking reference of the
clone reaches (and ``HEAD``), through two streamed git commands, and reports four kinds
of finding: token-like text, secret-bearing path, puzzle material and private term. A
finding is a commit, a kind and a path, never the text that matched. Findings the owner
reviewed are listed, with a reason and a ceiling, in ``tools/history_audit.toml``; every
other finding, every accepted entry over its ceiling and every stale entry fails the
run.

The script never writes to the repository, never fetches, and never reads the working
tree except the data file. The contract is ``specs/007-publication/contracts``.

Exit status: 0 clean, 1 findings or git/repository problems, 2 a bad argument or data
file. It uses the standard library and ``tools.session_snapshot`` only.
"""

# Standard libraries
import argparse
import fnmatch
import io
import itertools
import sys
import tomllib
from collections.abc import Iterable, Iterator, Sequence
from dataclasses import dataclass, field
from pathlib import Path, PurePosixPath

# Third-party packages
# None
# Local application
from tools import session_snapshot

TOKEN = "token-like text"  # noqa: S105  # a kind name, not a password
SECRET = "secret-bearing path"  # noqa: S105  # a kind name, not a password
PUZZLE = "puzzle material"
PRIVATE = "private term"
KINDS = (TOKEN, SECRET, PUZZLE, PRIVATE)
PATH_KINDS = (SECRET, PUZZLE)
DEFAULT_DATA = "tools/history_audit.toml"
STAGED = "STAGED"
FRAMEWORK_SOURCE = "src/aoc_framework/"
SECRET_FOLDERS = ("aoc-data", "local")
SECRET_FILES = ("accounts.json", "tokens.json", "users.json")
PUZZLE_NAMES = ("input", "input*.txt", "*.input", "*.in", "puzzle_input*", "day*.txt")
HTML_FREE_FOLDERS = ("docs", "tests", "specs")
WILDCARDS = "*?["
PROBE_PATHS = (
    "a",
    "a/b",
    "a/b/c.txt",
    ".hidden",
    "src/aoc_framework/a.py",
    "x/y/z.json",
    ".env",
    "aoc-data/x",
    "local/x",
    "README.md",
    "tests/a.py",
)
# Global options go before the sub-command (after ``log`` a ``-c`` would mean "combined
# diff"). Each pin stops the host's git configuration from changing the diff shape.
PINS = (
    "-c", "core.quotepath=false",
    "-c", "diff.noprefix=false",
    "-c", "diff.mnemonicPrefix=false",
    "-c", "diff.suppressBlankEmpty=false",
    "-c", "log.showSignature=false",
    "-c", "log.showRoot=true",
    "-c", "core.bigFileThreshold=1g",
    "-c", "diff.submodule=short",
    "-c", "core.pager=cat",
    "--no-replace-objects",
)  # fmt: skip
DIFF_FLAGS = (
    "--text",
    "--no-color",
    "--no-ext-diff",
    "--no-textconv",
    "--no-renames",
    "--src-prefix=a/",
    "--dst-prefix=b/",
    "--abbrev=12",
)
RECORD_START = b"\x00C "
REF_FORMAT = "--format=%(objectname)%00%(objecttype)%00%(contents)%00%00"
ESCAPES = {"\\": "\\\\", '"': '\\"'}
UNQUOTE = {
    ord("n"): 10,
    ord("t"): 9,
    ord("r"): 13,
    ord("a"): 7,
    ord("b"): 8,
    ord("f"): 12,
    ord("v"): 11,
}


class AuditError(Exception):
    """A problem that stops the audit (exit status 1); the text names it."""


class UsageError(Exception):
    """A bad argument (exit status 2); the text names it."""


class DataFileError(UsageError):
    """The audit data file is missing or invalid (exit status 2)."""


# --------------------------------------------------------------------------- events


@dataclass(frozen=True)
class CommitStart:
    """A commit (or the staged changes) begins."""

    commit: str


@dataclass(frozen=True)
class Message:
    """The message of the commit that just began."""

    text: str


@dataclass(frozen=True)
class PathTouched:
    """A file appears in the diff of the current commit."""

    path: str


@dataclass(frozen=True)
class AddedLine:
    """A line that the current commit adds to the current file."""

    text: str


Event = CommitStart | Message | PathTouched | AddedLine


@dataclass(frozen=True)
class Finding:
    """One finding: never holds the text that matched."""

    commit: str
    kind: str
    path: str | None
    where: str = "path"


@dataclass(frozen=True)
class Entry:
    """One accepted entry of the data file."""

    kind: str
    path: str
    reason: str
    max_occurrences: int | None


@dataclass(frozen=True)
class DataFile:
    """The private terms and the accepted entries."""

    terms: tuple[str, ...]
    entries: tuple[Entry, ...]


@dataclass
class Result:
    """The outcome of matching the findings against the accepted entries."""

    unaccepted: list[Finding] = field(default_factory=list)
    over: list[tuple[Entry, int]] = field(default_factory=list)
    stale: list[Entry] = field(default_factory=list)
    coverage: list[tuple[Entry, int]] = field(default_factory=list)


@dataclass(frozen=True)
class RefRecord:
    """One reference: its object, the object's type and its message text."""

    object_id: str
    object_type: str
    contents: str


# ------------------------------------------------------------------------------ kinds


def is_secret_path(*, path: str) -> bool:
    """Return whether ``path`` is a place where a credential is kept."""
    parts = PurePosixPath(path).parts
    name = parts[-1] if parts else ""
    return (
        any(part in SECRET_FOLDERS for part in parts)
        or (name.startswith(".env") and name != ".env.example")
        or name in SECRET_FILES
    )


def is_puzzle_path(*, path: str) -> bool:
    """Return whether the name of ``path`` marks puzzle text or a puzzle input."""
    posix = PurePosixPath(path)
    name = posix.name
    if posix.full_match("src/aoc/y*/day_*.py"):
        return True
    if any(fnmatch.fnmatchcase(name, pattern) for pattern in PUZZLE_NAMES):
        return True
    top = posix.parts[0] if len(posix.parts) > 1 else ""
    return name.endswith(".html") and top not in HTML_FREE_FOLDERS


def has_private_term(*, text: str, terms: Iterable[str]) -> bool:
    """Return whether ``text`` holds a private term (case-insensitive, one line)."""
    lowered = text.lower()
    return any(term.lower() in lowered for term in terms)


def has_token(*, text: str) -> bool:
    """Return whether ``text`` matches one of the shared token patterns."""
    return bool(session_snapshot.scan_text(text))


def path_matches(*, pattern: str, path: str) -> bool:
    """Return whether ``path`` matches ``pattern`` as a whole (case-sensitive)."""
    return PurePosixPath(path).full_match(pattern)


# ------------------------------------------------------------------------- the parser


def c_unquote(text: bytes) -> str:
    """Return a git C-quoted name (without its quotes) as text."""
    out = bytearray()
    index = 0
    while index < len(text):
        byte = text[index]
        index += 1
        if byte != ord("\\"):
            out.append(byte)
            continue
        escaped = text[index]
        if escaped in UNQUOTE:
            out.append(UNQUOTE[escaped])
            index += 1
        elif ord("0") <= escaped <= ord("7"):
            out.append(int(text[index : index + 3], 8) & 0xFF)
            index += 3
        else:
            out.append(escaped)
            index += 1
    return out.decode("utf-8", errors="replace")


def take_quoted(text: bytes) -> tuple[bytes, bytes]:
    """Split ``text`` (which starts with a quote) into the quoted body and the rest."""
    index = 1
    while index < len(text) and text[index] != ord('"'):
        index += 2 if text[index] == ord("\\") else 1
    return text[1:index], text[index + 1 :]


def strip_side(*, name: str, prefix: str) -> str:
    """Return ``name`` without the ``a/`` or ``b/`` prefix git adds."""
    return name.removeprefix(prefix)


def read_name(text: bytes) -> str:
    """Return a name that git wrote with or without quotes."""
    if text.startswith(b'"'):
        return c_unquote(take_quoted(text)[0])
    return text.decode("utf-8", errors="replace")


def split_git_header(rest: bytes) -> str | None:
    """Return the path of a ``diff --git a/P b/P`` line, or ``None`` if unsure.

    Both halves name the same path (renames are off), so an unquoted line is ``a/P b/P``
    with ``2 * len(P) + 5`` characters and is split exactly in the middle, even when the
    name holds spaces or `` b/``.
    """
    if rest.startswith(b'"'):
        first, remainder = take_quoted(rest)
        left = strip_side(name=c_unquote(first), prefix="a/")
        right = strip_side(name=read_name(remainder[1:]), prefix="b/")
        return right if left == right else None
    half, odd = divmod(len(rest) - 5, 2)
    path = rest[2 : 2 + half]
    if odd or rest != b"a/" + path + b" b/" + path:
        return None
    return path.decode("utf-8", errors="replace")


def side_path(*, line: bytes, marker: bytes, prefix: str) -> str | None:
    """Return the path of a ``---`` or ``+++`` header line (``None`` for /dev/null)."""
    body = line[len(marker) :].rstrip(b"\n")
    body = body.removesuffix(b"\t")
    if body == b"/dev/null":
        return None
    return strip_side(name=read_name(body), prefix=prefix)


class Parser:
    """A line-by-line state machine over the byte lines of the log stream.

    The states are ``idle`` (before a record or between diffs), ``message`` (from a
    record start to the first NUL byte), ``header`` (after a ``diff`` line until the
    first ``@@``) and ``hunk``. In ``hunk`` and ``header`` NUL bytes are content.
    """

    # Initialization
    def __init__(self) -> None:
        """Start in the idle state."""
        self.state = "idle"
        self.message: list[bytes] = []
        self.columns = 1
        self.pending: bytes | None = None
        self.old_path: str | None = None

    # Public methods
    def feed(self, raw: bytes) -> Iterator[Event]:
        """Yield the events of one line."""
        if self.state == "message":
            yield from self.feed_message(raw)
        elif raw.startswith(RECORD_START):
            yield from self.flush()
            self.state = "message"
            self.message = []
            yield CommitStart(commit=raw[len(RECORD_START) :].split()[0].decode())
        elif raw.startswith((b"diff --git ", b"diff --cc ")):
            yield from self.start_diff(raw)
        elif raw.startswith(b"@@"):
            yield from self.flush()
            self.state = "hunk"
            self.columns = len(raw) - len(raw.lstrip(b"@")) - 1
        elif self.state == "hunk":
            yield from self.feed_hunk(raw)
        else:
            yield from self.feed_header(raw)

    def feed_header(self, raw: bytes) -> Iterator[Event]:
        """Read the ``---`` and ``+++`` lines of a header that has no clear path yet."""
        if self.pending is None:
            return
        if raw.startswith(b"--- "):
            self.old_path = side_path(line=raw, marker=b"--- ", prefix="a/")
        elif raw.startswith(b"+++ "):
            new_path = side_path(line=raw, marker=b"+++ ", prefix="b/")
            self.pending = None
            chosen = new_path if new_path is not None else self.old_path
            if chosen is not None:
                yield PathTouched(path=chosen)

    def feed_hunk(self, raw: bytes) -> Iterator[Event]:
        """Yield an added line: every prefix column is ``+`` (several in a merge)."""
        if raw[: self.columns] == b"+" * self.columns:
            text = raw[self.columns :].removesuffix(b"\n")
            yield AddedLine(text=text.decode("utf-8", errors="replace"))

    def feed_message(self, raw: bytes) -> Iterator[Event]:
        """Collect a message line; the first NUL byte ends the message."""
        end = raw.find(b"\x00")
        if end < 0:
            self.message.append(raw)
            return
        self.message.append(raw[:end])
        self.state = "idle"
        text = b"".join(self.message).decode("utf-8", errors="replace")
        yield Message(text=text)

    def flush(self) -> Iterator[Event]:
        """Yield the best-effort path of a header whose path never became clear."""
        if self.pending is not None:
            rest, self.pending = self.pending, None
            yield PathTouched(path=rest.decode("utf-8", errors="replace"))

    def start_diff(self, raw: bytes) -> Iterator[Event]:
        """Begin the diff of one file and yield its path when it is already clear."""
        yield from self.flush()
        self.state = "header"
        self.old_path = None
        line = raw.rstrip(b"\n")
        if line.startswith(b"diff --cc "):
            yield PathTouched(path=read_name(line[len(b"diff --cc ") :]))
            return
        rest = line[len(b"diff --git ") :]
        path = split_git_header(rest)
        if path is None:
            self.pending = rest
        else:
            yield PathTouched(path=path)


def parse_stream(*, lines: Iterable[bytes]) -> Iterator[Event]:
    r"""Yield the events of a ``git log -p`` stream, lazily, line by line.

    Args:
        lines: The byte lines of the stream, newline included (split on ``\\n`` only).

    Yields:
        The commit starts, messages, touched paths and added lines, in stream order.
    """
    parser = Parser()
    for raw in lines:
        yield from parser.feed(raw)
    yield from parser.flush()


def parse_ref_records(*, raw: bytes) -> list[RefRecord]:
    """Split the output of ``for-each-ref`` into its records."""
    records: list[RefRecord] = []
    for chunk in raw.split(b"\x00\x00\n"):
        if chunk:
            object_id, object_type, contents = chunk.split(b"\x00", 2)
            records.append(
                RefRecord(
                    object_id=object_id.decode(),
                    object_type=object_type.decode(),
                    contents=contents.decode("utf-8", errors="replace"),
                )
            )
    return records


# ------------------------------------------------------------------------- findings


def tag_message_findings(*, tag_id: str, message: str) -> Iterator[Finding]:
    """Yield a finding when the message of an annotated tag holds a token."""
    if has_token(text=message):
        yield Finding(commit=tag_id, kind=TOKEN, path=None, where="tag message")


def collect_findings(
    *, events: Iterable[Event], terms: Sequence[str], exempt_paths: frozenset[str]
) -> Iterator[Finding]:
    """Yield each distinct finding of an event stream once.

    Args:
        events: The events of the history (and of the staged changes).
        terms: The private terms.
        exempt_paths: Paths that may hold private terms (the data file itself).

    Yields:
        Findings, each (commit, kind, path, where) once.
    """
    seen: set[Finding] = set()
    commit = ""
    path = ""
    for event in events:
        if isinstance(event, CommitStart):
            commit = event.commit
            continue
        if isinstance(event, PathTouched):
            path = event.path
            found = path_findings(path=path, terms=terms, exempt=exempt_paths)
        else:
            found = text_findings(
                event=event, path=path, terms=terms, exempt=exempt_paths
            )
        for kind, where, location in found:
            finding = Finding(commit=commit, kind=kind, path=location, where=where)
            if finding not in seen:
                seen.add(finding)
                yield finding


def path_findings(
    *, path: str, terms: Sequence[str], exempt: frozenset[str]
) -> Iterator[tuple[str, str, str | None]]:
    """Yield the kinds that the path of a touched file alone gives."""
    if is_secret_path(path=path):
        yield SECRET, "path", path
    if is_puzzle_path(path=path):
        yield PUZZLE, "path", path
    if path not in exempt and has_private_term(text=path, terms=terms):
        yield PRIVATE, "path", path


def text_findings(
    *,
    event: Event,
    path: str,
    terms: Sequence[str],
    exempt: frozenset[str],
) -> Iterator[tuple[str, str, str | None]]:
    """Yield the kinds that an added line or a commit message gives."""
    if isinstance(event, Message) and has_token(text=event.text):
        yield TOKEN, "message", None
    if isinstance(event, AddedLine):
        if has_token(text=event.text):
            yield TOKEN, "path", path
        if path not in exempt and has_private_term(text=event.text, terms=terms):
            yield PRIVATE, "path", path


# ----------------------------------------------------------------------- data file


def refuse(*, number: int | None, what: str, problem: str) -> DataFileError:
    """Return the error for entry ``number`` of ``what`` (never quoting a term)."""
    where = what if number is None else f"{what} {number}"
    return DataFileError(f"the data file is invalid: {where}: {problem}")


def required_text(*, number: int, what: str, table: dict[str, object], key: str) -> str:
    """Return the non-empty text value ``key`` of ``table``, or raise.

    Raises:
        DataFileError: If ``key`` is missing, not text, or blank.
    """
    value = table.get(key)
    if not isinstance(value, str) or not value.strip():
        raise refuse(number=number, what=what, problem=f"{key} is missing or empty")
    return value


def parse_term(*, number: int, table: object) -> str:
    """Return the text of one ``[[private_term]]`` table, or raise.

    Raises:
        DataFileError: If the table has a key other than ``text`` or an empty text.
    """
    if not isinstance(table, dict) or set(table) - {"text"}:
        raise refuse(number=number, what="private_term", problem="unknown key")
    return required_text(number=number, what="private_term", table=table, key="text")


def check_pattern(*, number: int, kind: str, path: str) -> None:
    """Refuse a path pattern that the entry's kind may not use.

    Raises:
        DataFileError: If a wildcard is used by a kind that may not, ``**`` is not a
            whole
            path component, or the pattern matches a probe path.
    """
    wildcard = any(char in path for char in WILDCARDS)
    if kind != PRIVATE:
        if wildcard:
            problem = "a wildcard is allowed for a private term entry only"
            raise refuse(number=number, what="accepted entry", problem=problem)
        return
    if any("**" in part and part != "**" for part in path.split("/")):
        problem = "** must be a whole path component"
        raise refuse(number=number, what="accepted entry", problem=problem)
    if wildcard and any(
        path_matches(pattern=path, path=probe) for probe in PROBE_PATHS
    ):
        problem = "the pattern would accept every path (it matches a probe path)"
        raise refuse(number=number, what="accepted entry", problem=problem)


def check_ceiling(*, number: int, kind: str, value: object) -> int | None:
    """Return the ceiling of an entry; refuse a missing or bad one where required.

    Raises:
        DataFileError: If ``max_occurrences`` is missing or not an integer of at least 1
            where the kind requires it.
    """
    if value is None and kind == PRIVATE:
        return None
    if isinstance(value, int) and not isinstance(value, bool) and value >= 1:
        return value
    problem = "max_occurrences must be an integer of at least 1"
    raise refuse(number=number, what="accepted entry", problem=problem)


def parse_entry(*, number: int, table: object) -> Entry:
    """Return one ``[[accepted]]`` table as an entry, or raise.

    Raises:
        DataFileError: If the table has an unknown key, the kind is missing or
            unknown, or
            a required value is bad.
    """
    what = "accepted entry"
    allowed = {"kind", "path", "reason", "max_occurrences"}
    if not isinstance(table, dict) or set(table) - allowed:
        raise refuse(number=number, what=what, problem="unknown key")
    kind = table.get("kind")
    if kind not in KINDS:
        raise refuse(number=number, what=what, problem="kind is missing or unknown")
    path = required_text(number=number, what=what, table=table, key="path")
    reason = required_text(number=number, what=what, table=table, key="reason")
    check_pattern(number=number, kind=kind, path=path)
    ceiling = check_ceiling(
        number=number, kind=kind, value=table.get("max_occurrences")
    )
    return Entry(kind=kind, path=path, reason=reason, max_occurrences=ceiling)


def parse_document(document: dict[str, object]) -> DataFile:
    """Validate a loaded TOML document and return it as a ``DataFile``.

    Raises:
        DataFileError: If the document has an unknown top-level key, a value that is
            not a
            table array, a duplicate term or a duplicate entry, or an invalid entry.
    """
    if set(document) - {"private_term", "accepted"}:
        raise refuse(number=None, what="file", problem="unknown top-level key")
    raw_terms = document.get("private_term", [])
    raw_entries = document.get("accepted", [])
    if not isinstance(raw_terms, list) or not isinstance(raw_entries, list):
        raise refuse(number=None, what="file", problem="a table array is expected")
    terms = [parse_term(number=n, table=t) for n, t in enumerate(raw_terms, 1)]
    for number, term in enumerate(terms, 1):
        if term.casefold() in {other.casefold() for other in terms[: number - 1]}:
            raise refuse(number=number, what="private_term", problem="duplicate term")
    entries: list[Entry] = []
    for number, table in enumerate(raw_entries, 1):
        entry = parse_entry(number=number, table=table)
        if any(entry.kind == old.kind and entry.path == old.path for old in entries):
            raise refuse(
                number=number, what="accepted entry", problem="duplicate entry"
            )
        entries.append(entry)
    return DataFile(terms=tuple(terms), entries=tuple(entries))


def load_data_file(*, path: Path) -> DataFile:
    """Read and validate the audit data file.

    Raises:
        DataFileError: If the file cannot be read, is not UTF-8 or TOML, or breaks a
            rule; the message names the entry and the problem, never a term.
    """
    try:
        raw = path.read_bytes()
    except OSError as error:
        message = "cannot read the data file"
        raise DataFileError(message) from error
    try:
        document = tomllib.loads(raw.decode("utf-8"))
    except UnicodeDecodeError as error:
        message = "the data file is not valid UTF-8"
        raise DataFileError(message) from error
    except tomllib.TOMLDecodeError as error:
        message = "the data file is not valid TOML"
        raise DataFileError(message) from error
    return parse_document(document)


# ------------------------------------------------------------------ matching, report


def apply_entries(*, findings: Iterable[Finding], entries: Sequence[Entry]) -> Result:
    """Match findings against accepted entries.

    A finding with a path is covered by the first entry of its kind whose pattern
    matches; a message finding and a private-term finding under the framework source are
    never covered. An entry over its ceiling is reported once and its findings are not
    repeated.
    """
    counts = [0] * len(entries)
    covered_by: list[int | None] = []
    ordered = list(findings)
    for finding in ordered:
        covered_by.append(first_match(finding=finding, entries=entries))
        if covered_by[-1] is not None:
            counts[covered_by[-1]] += 1
    result = Result()
    over = {
        index
        for index, entry in enumerate(entries)
        if entry.max_occurrences is not None and counts[index] > entry.max_occurrences
    }
    result.unaccepted = [
        finding
        for finding, index in zip(ordered, covered_by, strict=True)
        if index is None
    ]
    for index, entry in enumerate(entries):
        result.coverage.append((entry, counts[index]))
        if index in over:
            result.over.append((entry, counts[index]))
        if counts[index] == 0:
            result.stale.append(entry)
    return result


def first_match(*, finding: Finding, entries: Sequence[Entry]) -> int | None:
    """Return the index of the entry that covers ``finding``, if any."""
    path = finding.path
    if path is None or (finding.kind == PRIVATE and path.startswith(FRAMEWORK_SOURCE)):
        return None
    for index, entry in enumerate(entries):
        if entry.kind == finding.kind and path_matches(pattern=entry.path, path=path):
            return index
    return None


def escape(text: str) -> str:
    """Return ``text`` with quotes, backslashes and unprintable characters escaped."""
    out: list[str] = []
    for char in text:
        if char in ESCAPES:
            out.append(ESCAPES[char])
        elif char.isprintable():
            out.append(char)
        else:
            out.append(char.encode("unicode_escape").decode("ascii"))
    return "".join(out)


def display_path(
    *, path: str, terms: Sequence[str], reveal: bool, numbers: dict[str, int]
) -> str:
    """Return how ``path`` is printed on every line type.

    A path that holds a private term or a token is shown as ``<redacted path N>``
    (numbered by first appearance) unless ``reveal`` is set.
    """
    hidden = has_private_term(text=path, terms=terms) or has_token(text=path)
    if hidden and not reveal:
        number = numbers.setdefault(path, len(numbers) + 1)
        return f"<redacted path {number}>"
    return escape(path)


def sort_key(finding: Finding) -> tuple[int, str, str]:
    """Return the order of the report: kind, path, commit."""
    return KINDS.index(finding.kind), finding.path or "", finding.commit


def finding_line(*, finding: Finding, shown: str) -> str:
    """Return the report line of one unaccepted finding."""
    if finding.where == "message":
        return f"{finding.commit} {finding.kind} (message)"
    if finding.where == "tag message":
        return f"tag {finding.commit} {finding.kind} (tag message)"
    return f"{finding.commit} {finding.kind} {shown}"


def render_report(  # noqa: PLR0913  # the six inputs are the report's contract
    *,
    result: Result,
    commits: int,
    head: str,
    terms: Sequence[str],
    allow_stale: bool,
    reveal: bool,
) -> tuple[list[str], int]:
    """Return the report lines and the exit status for a matching result."""
    numbers: dict[str, int] = {}

    def show(path: str | None) -> str:
        if path is None:
            return ""
        return display_path(path=path, terms=terms, reveal=reveal, numbers=numbers)

    lines = [
        finding_line(finding=finding, shown=show(finding.path))
        for finding in sorted(result.unaccepted, key=sort_key)
    ]
    lines += [
        f"over {e.kind} {show(e.path)}: {n} occurrences, limit {e.max_occurrences}"
        for e, n in result.over
    ]
    label = "stale (allowed)" if allow_stale else "stale"
    lines += [f"{label} {e.kind} {show(e.path)}" for e in result.stale]
    for entry, count in result.coverage:
        bound = f" of {entry.max_occurrences}" if entry.max_occurrences else ""
        lines.append(
            f"accepted {entry.kind} {show(entry.path)}: {count}{bound} occurrences"
        )
    lines.append(f"audited HEAD {head}")
    lines.append(summary(result=result, commits=commits, allow_stale=allow_stale))
    failed = result.unaccepted or result.over or (result.stale and not allow_stale)
    return lines, 1 if failed else 0


def summary(*, result: Result, commits: int, allow_stale: bool) -> str:
    """Return the one-line summary of a run."""
    counts = ", ".join(
        f"{kind} {sum(f.kind == kind for f in result.unaccepted)}" for kind in KINDS
    )
    accepted = sum(count for _entry, count in result.coverage)
    line = (
        f"history_audit: {commits} commits, {len(result.unaccepted)} findings "
        f"({counts}), {accepted} accepted occurrences, "
        f"{len(result.stale)} stale entries"
    )
    return line + (" (partial: stale entries allowed)" if allow_stale else "")


# ------------------------------------------------------------------------ git layer


def git_ok(*, repo: Path, args: Sequence[str]) -> str | None:
    """Return the text output of a git command, or ``None`` if it exits non-zero."""
    output = session_snapshot.run_git(repo=repo, args=args, check=False)
    return None if output is None else output.decode("utf-8", errors="replace")


def check_repository(*, repo: Path) -> None:
    """Refuse a folder that is not a repository, a shallow clone or a partial clone.

    Raises:
        AuditError: If the folder is not a git repository, or its history is incomplete
            (a shallow or partial clone).
    """
    shallow = git_ok(repo=repo, args=["rev-parse", "--is-shallow-repository"])
    if shallow is None:
        message = "not a git repository"
        raise AuditError(message)
    if shallow.strip() == "true":
        message = "the repository is shallow, so its history is incomplete"
        raise AuditError(message)
    promisors = git_ok(
        repo=repo,
        args=["config", "--type=bool", "--get-regexp", r"^remote\..*\.promisor$"],
    )
    partial = git_ok(repo=repo, args=["config", "--get", "extensions.partialClone"])
    if partial is not None or any(
        line.endswith(" true") for line in (promisors or "").splitlines()
    ):
        message = "the repository is a partial clone, so its history is incomplete"
        raise AuditError(message)


def head_id(*, repo: Path) -> str | None:
    """Return the short id of ``HEAD``, or ``None`` if it is unborn."""
    text = git_ok(repo=repo, args=["rev-parse", "-q", "--verify", "--short=12", "HEAD"])
    return text.strip() if text else None


def log_arguments(*, repo: Path) -> list[str]:
    """Return the arguments of the streamed ``git log`` command."""
    revisions = ["HEAD"] if head_id(repo=repo) else []
    return [
        *PINS,
        "log",
        "--branches",
        "--tags",
        "--remotes",
        *revisions,
        "--diff-merges=dense-combined",
        "-p",
        *DIFF_FLAGS,
        "--encoding=UTF-8",
        "--format=%x00C%x20%h%n%B%x00M",
        "--",
    ]


def history_events(*, repo: Path) -> Iterator[Event]:
    """Yield the events of every commit that a branch, tag or remote ref reaches."""
    arguments = log_arguments(repo=repo)
    with session_snapshot.stream_git(
        repo=repo, args=arguments, isolate_config=True
    ) as lines:
        yield from parse_stream(lines=lines)


def staged_events(*, repo: Path, message: bytes) -> Iterator[Event]:
    """Yield the events of the staged changes as one more commit, ``STAGED``."""
    # The same record shape as the log: header line, message, NUL M, blank line.
    head = f"\x00C {STAGED}\n".encode() + message.replace(b"\x00", b" ") + b"\x00M\n\n"
    arguments = [*PINS, "diff", "--cached", *DIFF_FLAGS, "--"]
    with session_snapshot.stream_git(
        repo=repo, args=arguments, isolate_config=True
    ) as lines:
        yield from parse_stream(lines=itertools.chain(io.BytesIO(head), lines))


def message_of_tag(*, text: str) -> tuple[dict[str, str], str]:
    """Split the text of a tag object into its header fields and its message."""
    header, _, body = text.partition("\n\n")
    fields = dict(line.split(" ", 1) for line in header.splitlines() if " " in line)
    return fields, body


def check_refs(*, repo: Path) -> list[Finding]:
    """Check every ref ends at a commit and scan the messages of every tag on a chain.

    Raises:
        AuditError: If a ref ends at an object that is not a commit.
    """
    output = session_snapshot.run_git(
        repo=repo,
        args=["for-each-ref", "refs/heads", "refs/tags", "refs/remotes", REF_FORMAT],
    )
    findings: dict[Finding, None] = {}
    seen: set[str] = set()
    for record in parse_ref_records(raw=output or b""):
        if record.object_type == "tag" and record.object_id not in seen:
            seen.add(record.object_id)
            for finding in walk_tag(repo=repo, record=record, seen=seen):
                findings[finding] = None
        elif record.object_type not in ("commit", "tag"):
            raise not_a_commit(object_id=record.object_id)
    return list(findings)


def not_a_commit(*, object_id: str) -> AuditError:
    """Return the hard-stop error that names only the object id."""
    return AuditError(f"a ref ends at object {object_id[:12]}, which is not a commit")


def walk_tag(*, repo: Path, record: RefRecord, seen: set[str]) -> Iterator[Finding]:
    """Yield the message findings of a chain of tags and check where it ends.

    Raises:
        AuditError: If the chain ends at an object that is not a commit.
    """
    yield from tag_message_findings(
        tag_id=record.object_id[:12], message=record.contents
    )
    fields, _body = message_of_tag(text=git_text_of(repo=repo, tag_id=record.object_id))
    while fields.get("type") == "tag":
        target = fields.get("object", "")
        if target in seen:
            return
        seen.add(target)
        fields, body = message_of_tag(text=git_text_of(repo=repo, tag_id=target))
        yield from tag_message_findings(tag_id=target[:12], message=body)
    if fields.get("type") != "commit":
        raise not_a_commit(object_id=fields.get("object", ""))


def git_text_of(*, repo: Path, tag_id: str) -> str:
    """Return the text of a tag object."""
    return session_snapshot.git_text(repo=repo, args=["cat-file", "tag", tag_id])


# ------------------------------------------------------------------------------ CLI


def default_repo() -> Path:
    """Return the project root found from this file's own path."""
    return session_snapshot.default_repo()


def parse_arguments(*, argv: Sequence[str] | None) -> argparse.Namespace:
    """Parse the command line (exit status 2 on a bad argument)."""
    parser = argparse.ArgumentParser(
        prog="python -m tools.history_audit",
        description="Read-only audit of the git history before publication.",
    )
    parser.add_argument("--repo", type=Path, default=default_repo(), help="repository")
    parser.add_argument("--data", type=Path, default=None, help="audit data file")
    parser.add_argument("--allow-stale", action="store_true", help="stale is not fatal")
    parser.add_argument("--staged", action="store_true", help="audit the staged commit")
    parser.add_argument("--message", type=Path, default=None, help="staged message")
    parser.add_argument(
        "--reveal-paths", action="store_true", help="owner terminal only"
    )
    arguments = parser.parse_args(argv)
    if arguments.message is not None and not arguments.staged:
        parser.error("--message needs --staged")
    return arguments


def read_message(*, arguments: argparse.Namespace) -> bytes:
    """Return the proposed commit message of a staged run (empty without a file).

    Raises:
        UsageError: If the message file cannot be read.
    """
    if arguments.message is None:
        return b""
    try:
        return arguments.message.read_bytes()
    except OSError as error:
        message = "cannot read the message file"
        raise UsageError(message) from error


def exempt_paths(*, arguments: argparse.Namespace, data_path: Path) -> frozenset[str]:
    """Return the repository-relative paths of the data file that hold private terms."""
    exempt = {DEFAULT_DATA}
    try:
        relative = data_path.resolve().relative_to(arguments.repo.resolve())
    except ValueError:
        return frozenset(exempt)
    return frozenset(exempt | {relative.as_posix()})


def audit(*, arguments: argparse.Namespace) -> tuple[list[str], int]:
    """Run the audit and return the report lines and the exit status."""
    repo = arguments.repo
    data_path = arguments.data or repo / DEFAULT_DATA
    data = load_data_file(path=data_path)
    message = read_message(arguments=arguments) if arguments.staged else b""
    check_repository(repo=repo)
    findings = check_refs(repo=repo)
    count = [0]
    events: Iterable[Event] = counted(events=history_events(repo=repo), count=count)
    if arguments.staged:
        events = itertools.chain(events, staged_events(repo=repo, message=message))
    exempt = exempt_paths(arguments=arguments, data_path=data_path)
    findings += collect_findings(events=events, terms=data.terms, exempt_paths=exempt)
    result = apply_entries(findings=findings, entries=data.entries)
    return render_report(
        result=result,
        commits=count[0],
        head=head_id(repo=repo) or "none",
        terms=data.terms,
        allow_stale=arguments.allow_stale,
        reveal=arguments.reveal_paths,
    )


def counted(*, events: Iterable[Event], count: list[int]) -> Iterator[Event]:
    """Yield ``events`` and count the commit starts in ``count[0]``."""
    for event in events:
        if isinstance(event, CommitStart):
            count[0] += 1
        yield event


def main(*, argv: Sequence[str] | None = None) -> int:
    """Run the audit; return the exit status (0, 1 or 2)."""
    try:
        arguments = parse_arguments(argv=argv)
    except SystemExit as error:
        return error.code if isinstance(error.code, int) else 2
    try:
        lines, status = audit(arguments=arguments)
    except UsageError as error:
        sys.stderr.write(f"history_audit: {error}\n")
        return 2
    except (AuditError, session_snapshot.SnapshotError, OSError) as error:
        sys.stderr.write(f"history_audit: {' '.join(str(error).split())}\n")
        return 1
    sys.stdout.write("\n".join(lines) + "\n")
    return status


if __name__ == "__main__":
    raise SystemExit(main(argv=None))
