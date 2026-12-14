"""Unit tests: the parser of the streamed ``git log -p`` and ``for-each-ref`` text.

The streams are made up here byte by byte. A record starts with a line ``NUL C <id>``,
the message ends at the first NUL (``NUL M``), then the diff follows.
"""

# Standard libraries
import io

# Third-party packages
import pytest

# Local application
from tools import history_audit as audit

NUL = b"\x00"


def record(commit: str, message: str, diff: bytes = b"") -> bytes:
    """Return one record of the log stream, with the blank line before the diff."""
    return (
        NUL + b"C " + commit.encode() + b"\n" + message.encode() + NUL + b"M\n\n" + diff
    )


def parse(data: bytes) -> list[object]:
    """Return the events of ``data`` read line by line, as the tool reads a pipe."""
    return list(audit.parse_stream(lines=io.BytesIO(data)))


SIMPLE = (
    b"diff --git a/x.txt b/x.txt\nindex 1..2 100644\n--- a/x.txt\n+++ b/x.txt\n"
    b"@@ -0,0 +1,2 @@\n+one\n+two\n"
)


@pytest.mark.unit
def test_a_record_gives_a_commit_a_message_and_the_diff_events() -> None:
    """Show that a record gives a commit a message and the diff events."""
    # Act / Assert
    assert parse(record("abc123abc123", "subject\n\nbody\n", SIMPLE)) == [
        audit.CommitStart(commit="abc123abc123"),
        audit.Message(text="subject\n\nbody\n"),
        audit.PathTouched(path="x.txt"),
        audit.AddedLine(text="one"),
        audit.AddedLine(text="two"),
    ]


@pytest.mark.unit
def test_an_empty_message_and_a_clean_merge_give_only_the_commit_and_the_message() -> (
    None
):
    """Show that an empty message and a clean merge give only the commit and message."""
    # Act / Assert
    assert parse(record("m1", "")) == [
        audit.CommitStart(commit="m1"),
        audit.Message(text=""),
    ]


@pytest.mark.unit
def test_a_message_without_a_trailing_newline_still_ends_at_the_marker() -> None:
    """Show that a message without a trailing newline still ends at the marker."""
    # Arrange
    data = NUL + b"C abc\nno newline" + NUL + b"M\n\n" + SIMPLE

    # Act
    events = parse(data)

    # Assert
    assert events[1] == audit.Message(text="no newline")
    assert audit.PathTouched(path="x.txt") in events


@pytest.mark.unit
def test_several_records_in_a_row_are_separated() -> None:
    """Show that several records in a row are separated."""
    # Arrange
    data = record("one", "a\n", SIMPLE) + record("two", "b\n")

    # Act
    commits = [e.commit for e in parse(data) if isinstance(e, audit.CommitStart)]

    # Assert
    assert commits == ["one", "two"]


@pytest.mark.unit
def test_a_content_line_beginning_with_plus_plus_is_added_text() -> None:
    """Show that a content line beginning with plus plus is added text."""
    # Arrange
    diff = b"diff --git a/p b/p\n--- a/p\n+++ b/p\n@@ -0,0 +1 @@\n+++plus\n"

    # Act
    events = parse(record("a", "", diff))

    # Assert
    assert audit.AddedLine(text="++plus") in events


@pytest.mark.unit
def test_removed_context_and_marker_lines_are_not_added_text() -> None:
    """Show that removed context and marker lines are not added text."""
    # Arrange
    diff = (
        b"diff --git a/p b/p\n--- a/p\n+++ b/p\n@@ -1,3 +1,2 @@\n"
        b" context\n--- removed that looks like a header\n"
        b"\n\\ No newline at end of file\n+kept\n"
    )

    # Act
    events = parse(record("a", "", diff))

    # Assert
    assert [e for e in events if isinstance(e, audit.AddedLine)] == [
        audit.AddedLine(text="kept")
    ]


@pytest.mark.unit
@pytest.mark.parametrize(
    ("header", "path"),
    [
        (b"diff --git a/sp ace.txt b/sp ace.txt", "sp ace.txt"),
        (b"diff --git a/d b/e b/d b/e", "d b/e"),
        (b'diff --git "a/q\\"uote.txt" "b/q\\"uote.txt"', 'q"uote.txt'),
        (b'diff --git "a/new\\nline.txt" "b/new\\nline.txt"', "new\nline.txt"),
        (b'diff --git "a/tab\\there" "b/tab\\there"', "tab\there"),
        (b"diff --git a/caf\xc3\xa9.txt b/caf\xc3\xa9.txt", "café.txt"),
        (b"diff --cc merged.txt", "merged.txt"),
        (b'diff --cc "a b\\"c"', 'a b"c'),
    ],
)
def test_the_path_of_a_diff_header_is_read_exactly(header: bytes, path: str) -> None:
    """Show that the path of a diff header is read exactly."""
    # Arrange
    diff = header + b"\nindex 1..2 100644\n"

    # Act / Assert
    assert parse(record("a", "", diff))[2:] == [audit.PathTouched(path=path)]


@pytest.mark.unit
def test_a_path_with_unequal_halves_is_taken_from_the_plus_header() -> None:
    """Show that a path with unequal halves is taken from the plus header."""
    # Arrange
    diff = b"diff --git a/old b/new\n--- a/old\n+++ b/new\t\n@@ -0,0 +1 @@\n+x\n"

    # Act
    events = parse(record("a", "", diff))

    # Assert
    assert audit.PathTouched(path="new") in events


@pytest.mark.unit
def test_a_deleted_file_a_mode_change_and_an_empty_file_give_only_the_path() -> None:
    """Show that a deleted file a mode change and an empty file give only the path."""
    # Arrange
    diff = (
        b"diff --git a/.env b/.env\ndeleted file mode 100644\nindex 1..0\n"
        b"--- a/.env\n+++ /dev/null\n@@ -1 +0,0 @@\n-secret\n"
        b"diff --git a/run b/run\nold mode 100644\nnew mode 100755\n"
        b"diff --git a/empty b/empty\nnew file mode 100644\nindex 0..e69de29\n"
    )

    # Act
    events = parse(record("a", "", diff))

    # Assert
    assert events[2:] == [
        audit.PathTouched(path=".env"),
        audit.PathTouched(path="run"),
        audit.PathTouched(path="empty"),
    ]


@pytest.mark.unit
def test_a_record_marker_inside_a_binary_hunk_line_does_not_start_a_record() -> None:
    """Show that a record marker inside a binary hunk line does not start a record."""
    # Arrange
    diff = (
        b"diff --git a/b.bin b/b.bin\n--- a/b.bin\n+++ b/b.bin\n@@ -0,0 +1 @@\n"
        b"+abc" + NUL + b"C 123456789012 tail\n"
    )

    # Act
    events = parse(record("a", "", diff))

    # Assert
    assert [e for e in events if isinstance(e, audit.CommitStart)] == [
        audit.CommitStart(commit="a")
    ]
    added = [e for e in events if isinstance(e, audit.AddedLine)]
    assert len(added) == 1
    assert "tail" in added[0].text


@pytest.mark.unit
@pytest.mark.parametrize("separator", ["\r", "\x0c", chr(0x2028), "\x1c"])
def test_only_a_newline_splits_a_line(separator: str) -> None:
    """Show that only a newline splits a line."""
    # Arrange
    hostile = f"+a{separator}diff --git a/p b/p".encode()
    diff = b"diff --git a/p b/p\n--- a/p\n+++ b/p\n@@ -0,0 +1 @@\n" + hostile + b"\n"

    # Act
    events = parse(record("a", "", diff))

    # Assert
    assert [e for e in events if isinstance(e, audit.PathTouched)] == [
        audit.PathTouched(path="p")
    ]
    assert len([e for e in events if isinstance(e, audit.AddedLine)]) == 1


@pytest.mark.unit
def test_non_utf8_content_is_decoded_with_replacement() -> None:
    """Show that non utf8 content is decoded with replacement."""
    # Arrange
    diff = b"diff --git a/p b/p\n@@ -0,0 +1 @@\n+\xff\xfe abc\n"

    events = parse(record("a", "", diff))

    # Act
    added = [e for e in events if isinstance(e, audit.AddedLine)]

    # Assert
    assert added[0].text.endswith(" abc")
    assert "�" in added[0].text


@pytest.mark.unit
def test_a_very_long_line_is_one_added_line() -> None:
    """Show that a very long line is one added line."""
    # Arrange
    diff = b"diff --git a/p b/p\n@@ -0,0 +1 @@\n+" + b"x" * 200_000 + b"\n"

    # Act
    added = [e for e in parse(record("a", "", diff)) if isinstance(e, audit.AddedLine)]

    # Assert
    assert len(added) == 1
    assert len(added[0].text) == 200_000


COMBINED = (
    b"diff --cc f.txt\nindex 1,2..3\n--- a/f.txt\n+++ b/f.txt\n"
    b"@@@ -1,2 -1,2 +1,4 @@@\n  context\n++RESOLUTION\n +from one\n+ from two\n"
    b" -removed in two\n"
)


@pytest.mark.unit
def test_a_combined_hunk_counts_only_lines_added_against_every_parent() -> None:
    """Show that a combined hunk counts only lines added against every parent."""
    # Act
    events = parse(record("m", "", COMBINED))

    # Assert
    assert [e for e in events if isinstance(e, audit.AddedLine)] == [
        audit.AddedLine(text="RESOLUTION")
    ]


@pytest.mark.unit
def test_an_octopus_hunk_uses_three_prefix_columns() -> None:
    """Show that an octopus hunk uses three prefix columns."""
    # Arrange
    diff = (
        b"diff --cc f\n--- a/f\n+++ b/f\n@@@@ -1 -1 -1 +1,2 @@@@\n"
        b"+++NEW\n++ two parents only\n"
    )

    # Act
    added = [e for e in parse(record("m", "", diff)) if isinstance(e, audit.AddedLine)]

    # Assert
    assert added == [audit.AddedLine(text="NEW")]


@pytest.mark.unit
def test_the_parser_is_lazy() -> None:
    """Show that the parser is lazy."""
    # Act
    result = audit.parse_stream(lines=io.BytesIO(record("a", "x\n", SIMPLE)))

    # Assert
    assert iter(result) is result
    assert next(result) == audit.CommitStart(commit="a")


@pytest.mark.unit
def test_the_staged_diff_has_no_record_header_but_the_same_shape() -> None:
    """Show that the staged diff has no record header but the same shape."""
    # Arrange
    header = NUL + b"C STAGED\n" + b"note\n" + NUL + b"M\n\n"

    # Act
    events = parse(header + SIMPLE)

    # Assert
    assert events[0] == audit.CommitStart(commit="STAGED")
    assert audit.AddedLine(text="two") in events


def refs(*items: tuple[str, str, str]) -> bytes:
    """Return ``for-each-ref`` output for ``(id, type, contents)`` items."""
    return b"".join(
        f"{oid}\0{kind}\0{text}\0\0\n".encode() for oid, kind, text in items
    )


@pytest.mark.unit
def test_ref_records_are_split_with_multiline_contents() -> None:
    """Show that ref records are split with multiline contents."""
    # Arrange
    raw = refs(
        ("c" * 40, "commit", "a subject\nsecond line\n"),
        ("d" * 40, "tag", "release\n\nnotes\n"),
        ("e" * 40, "commit", ""),
    )

    # Act / Assert
    assert audit.parse_ref_records(raw=raw) == [
        audit.RefRecord(
            object_id="c" * 40,
            object_type="commit",
            contents="a subject\nsecond line\n",
        ),
        audit.RefRecord(
            object_id="d" * 40, object_type="tag", contents="release\n\nnotes\n"
        ),
        audit.RefRecord(object_id="e" * 40, object_type="commit", contents=""),
    ]


@pytest.mark.unit
def test_no_refs_gives_no_records() -> None:
    """Show that no refs gives no records."""
    # Act / Assert
    assert audit.parse_ref_records(raw=b"") == []


@pytest.mark.unit
def test_an_octal_escape_in_a_quoted_name_is_decoded() -> None:
    """Show that an octal escape in a quoted name is decoded."""
    # Arrange
    diff = b'diff --git "a/tab\\011x" "b/tab\\011x"\nindex 1..2 100644\n'

    # Act / Assert
    assert parse(record("a", "", diff))[2:] == [audit.PathTouched(path="tab\tx")]


@pytest.mark.unit
def test_an_unclear_header_with_an_index_line_still_finds_the_plus_path() -> None:
    """Show that an unclear header with an index line still finds the plus path."""
    # Arrange
    diff = b"diff --git a/old b/new\nindex 1..2 100644\n--- a/old\n+++ b/new\n"

    # Act / Assert
    assert parse(record("a", "", diff))[2:] == [audit.PathTouched(path="new")]


@pytest.mark.unit
def test_an_unclear_header_for_a_deleted_file_uses_the_minus_path() -> None:
    """Show that an unclear header for a deleted file uses the minus path."""
    # Arrange
    diff = b"diff --git a/old b/new\n--- a/old\n+++ /dev/null\n"

    # Act / Assert
    assert parse(record("a", "", diff))[2:] == [audit.PathTouched(path="old")]


@pytest.mark.unit
def test_an_unclear_header_with_no_path_lines_is_reported_raw_at_the_end() -> None:
    """Show that an unclear header with no path lines is reported raw at the end."""
    # Arrange
    diff = b"diff --git a/old b/new\nindex 1..2 100644\n"

    # Act / Assert
    assert parse(record("a", "", diff))[2:] == [audit.PathTouched(path="a/old b/new")]


@pytest.mark.unit
def test_an_unclear_header_with_no_path_at_all_gives_no_path() -> None:
    """Show that an unclear header with no path at all gives no path."""
    # Arrange
    diff = b"diff --git a/old b/new\n--- /dev/null\n+++ /dev/null\n"

    # Act / Assert
    assert parse(record("a", "", diff))[2:] == []
