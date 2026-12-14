"""Unit tests: the four kinds of finding and how events become findings.

Every string that matches a scan pattern is built at run time, never written as a
literal, so this file never matches itself.
"""

# Standard libraries
# None

# Third-party packages
import pytest

# Local application
from tools import history_audit as audit

HEX64 = "0123456789abcdef" * 4
COOKIE = "session=" + "ab" * 10
GITLAB = "gl" + "pat-" + "x" * 12
LOCK_ENTRY = 'hash = "sha256:' + HEX64 + '"'
TERMS = ("acme-secret-host", "jane q example", "jqexample")


@pytest.mark.unit
@pytest.mark.parametrize(
    "path",
    [
        "aoc-data/x",
        "a/aoc-data/x.json",
        "local/x",
        "a/local/x",
        ".env",
        ".env.local",
        "sub/.env",
        "accounts.json",
        "sub/tokens.json",
        "a/b/users.json",
    ],
)
def test_a_secret_bearing_path_is_recognised(path: str) -> None:
    """Show that a secret bearing path is recognised."""
    # Act / Assert
    assert audit.is_secret_path(path=path)


@pytest.mark.unit
@pytest.mark.parametrize(
    "path",
    [
        ".env.example",
        "src/aoc_framework/local.py",
        "docs/local-notes.md",
        "src/aoc_framework/cache/puzzle.py",
        "README.md",
        "accounts.json.txt",
    ],
)
def test_a_path_that_only_looks_secret_is_not(path: str) -> None:
    """Show that a path that only looks secret is not."""
    # Act / Assert
    assert not audit.is_secret_path(path=path)


@pytest.mark.unit
@pytest.mark.parametrize(
    "path",
    [
        "src/aoc/y2025/day_01.py",
        "src/aoc/y2030/day_25.py",
        "input",
        "input.txt",
        "input_2.txt",
        "a/b.input",
        "x.in",
        "puzzle_input_3.dat",
        "a/b/day01.txt",
        "a/b/c/input_1.txt",
        "page.html",
        "a/page.html",
        "src/page.html",
    ],
)
def test_puzzle_material_is_recognised_by_its_path(path: str) -> None:
    """Show that puzzle material is recognised by its path."""
    # Act / Assert
    assert audit.is_puzzle_path(path=path)


@pytest.mark.unit
@pytest.mark.parametrize(
    "path",
    [
        "src/aoc_framework/cache/puzzle.py",
        "src/aoc_framework/cache/examples.py",
        "src/aoc/common/util.py",
        "src/aoc/y2025/helpers.py",
        "docs/x.html",
        "docs/a/x.html",
        "tests/x.html",
        "specs/x.html",
        "inputs/readme.md",
        "daily.txt",
    ],
)
def test_a_path_that_only_sounds_like_puzzle_material_is_not(path: str) -> None:
    """Show that a path that only sounds like puzzle material is not."""
    # Act / Assert
    assert not audit.is_puzzle_path(path=path)


@pytest.mark.unit
@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("see ACME-Secret-Host here", True),
        ("Jane Q Example", True),
        ("jqexample", True),
        ("jane\nq example", False),
        ("a different term", False),
        ("", False),
    ],
)
def test_a_private_term_is_a_case_insensitive_substring_of_one_line(
    text: str, expected: bool
) -> None:
    """Show that a private term is a case insensitive substring of one line."""
    # Act / Assert
    assert audit.has_private_term(text=text, terms=TERMS) is expected


def events(*items: audit.Event) -> list[audit.Event]:
    """Return the items as a list (a readable way to write an event stream)."""
    return list(items)


def findings_of(
    stream: list[audit.Event], *, exempt: frozenset[str] = frozenset()
) -> list:
    """Return the findings that ``collect_findings`` yields for ``stream``."""
    return list(audit.collect_findings(events=stream, terms=TERMS, exempt_paths=exempt))


@pytest.mark.unit
def test_a_token_in_an_added_line_is_a_finding_of_its_path() -> None:
    """Show that a token in an added line is a finding of its path."""
    # Arrange
    stream = events(
        audit.CommitStart(commit="abc"),
        audit.PathTouched(path="a/b.txt"),
        audit.AddedLine(text="x " + COOKIE),
    )

    # Act / Assert
    assert findings_of(stream) == [
        audit.Finding(commit="abc", kind=audit.TOKEN, path="a/b.txt")
    ]


@pytest.mark.unit
def test_a_lock_file_entry_is_not_a_token_and_a_bare_hash_is() -> None:
    """Show that a lock file entry is not a token and a bare hash is."""
    # Arrange
    stream = events(
        audit.CommitStart(commit="abc"),
        audit.PathTouched(path="uv.lock"),
        audit.AddedLine(text=LOCK_ENTRY),
        audit.AddedLine(text="sha256:" + HEX64),
    )

    # Act / Assert
    assert findings_of(stream) == [
        audit.Finding(commit="abc", kind=audit.TOKEN, path="uv.lock")
    ]


@pytest.mark.unit
def test_a_finding_is_reported_once_per_commit_kind_and_path() -> None:
    """Show that a finding is reported once per commit kind and path."""
    # Arrange
    stream = events(
        audit.CommitStart(commit="abc"),
        audit.PathTouched(path="a.txt"),
        audit.AddedLine(text=COOKIE),
        audit.AddedLine(text=GITLAB),
        audit.AddedLine(text=COOKIE),
    )

    # Act / Assert
    assert findings_of(stream) == [
        audit.Finding(commit="abc", kind=audit.TOKEN, path="a.txt")
    ]


@pytest.mark.unit
def test_the_same_secret_in_two_commits_is_two_findings() -> None:
    """Show that the same secret in two commits is two findings."""
    # Arrange
    stream = events(
        audit.CommitStart(commit="one"),
        audit.PathTouched(path="a.txt"),
        audit.AddedLine(text=COOKIE),
        audit.CommitStart(commit="two"),
        audit.PathTouched(path="a.txt"),
        audit.AddedLine(text=COOKIE),
    )

    # Act / Assert
    assert [item.commit for item in findings_of(stream)] == ["one", "two"]


@pytest.mark.unit
def test_a_secret_path_and_puzzle_path_are_findings_even_without_added_lines() -> None:
    """Show that a secret path and puzzle path are findings even without added lines."""
    # Arrange
    stream = events(
        audit.CommitStart(commit="abc"),
        audit.PathTouched(path="sub/.env"),
        audit.PathTouched(path="src/aoc/y2025/day_01.py"),
        audit.PathTouched(path="README.md"),
    )

    # Act / Assert
    assert findings_of(stream) == [
        audit.Finding(commit="abc", kind=audit.SECRET, path="sub/.env"),
        audit.Finding(commit="abc", kind=audit.PUZZLE, path="src/aoc/y2025/day_01.py"),
    ]


@pytest.mark.unit
def test_a_private_term_is_found_in_an_added_line_and_in_a_path() -> None:
    """Show that a private term is found in an added line and in a path."""
    # Arrange
    stream = events(
        audit.CommitStart(commit="abc"),
        audit.PathTouched(path="docs/notes.md"),
        audit.AddedLine(text="written by Jane Q Example"),
        audit.PathTouched(path="docs/jqexample-notes.md"),
    )

    # Act / Assert
    assert findings_of(stream) == [
        audit.Finding(commit="abc", kind=audit.PRIVATE, path="docs/notes.md"),
        audit.Finding(commit="abc", kind=audit.PRIVATE, path="docs/jqexample-notes.md"),
    ]


@pytest.mark.unit
def test_the_data_files_own_path_is_exempt_for_private_terms_only() -> None:
    """Show that the data files own path is exempt for private terms only."""
    # Arrange
    own = "tools/history_audit.toml"
    stream = events(
        audit.CommitStart(commit="abc"),
        audit.PathTouched(path=own),
        audit.AddedLine(text="text = 'jqexample'"),
        audit.AddedLine(text=COOKIE),
    )

    # Act / Assert
    assert findings_of(stream, exempt=frozenset({own})) == [
        audit.Finding(commit="abc", kind=audit.TOKEN, path=own)
    ]


@pytest.mark.unit
def test_a_token_in_a_commit_message_is_a_path_less_finding() -> None:
    """Show that a token in a commit message is a path less finding."""
    # Arrange
    stream = events(
        audit.CommitStart(commit="abc"),
        audit.Message(text="fix\n\n" + GITLAB + "\n"),
    )

    # Act / Assert
    assert findings_of(stream) == [
        audit.Finding(commit="abc", kind=audit.TOKEN, path=None, where="message")
    ]


@pytest.mark.unit
def test_a_private_term_in_a_message_is_not_a_finding() -> None:
    """Show that a private term in a message is not a finding."""
    # Arrange
    stream = events(
        audit.CommitStart(commit="abc"),
        audit.Message(text="thanks Jane Q Example and acme-secret-host\n"),
    )

    # Act / Assert
    assert findings_of(stream) == []


@pytest.mark.unit
def test_a_tag_message_finding_carries_the_tag_id() -> None:
    """Show that a tag message finding carries the tag id."""
    # Act
    found = list(
        audit.tag_message_findings(tag_id="beef01", message="release\n" + COOKIE)
    )

    # Assert
    assert found == [
        audit.Finding(commit="beef01", kind=audit.TOKEN, path=None, where="tag message")
    ]
    assert list(audit.tag_message_findings(tag_id="beef01", message="fine")) == []
