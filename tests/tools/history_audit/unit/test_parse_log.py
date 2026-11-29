"""Unit tests: the parser of the streamed ``git log -p`` and ``for-each-ref`` text.

The streams are made up here byte by byte. A record starts with a line ``NUL C <id>``,
the message ends at the first NUL (``NUL M``), then the diff follows.
"""

import io

import pytest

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
    assert parse(record("m1", "")) == [
        audit.CommitStart(commit="m1"),
        audit.Message(text=""),
    ]


@pytest.mark.unit
def test_a_message_without_a_trailing_newline_still_ends_at_the_marker() -> None:
    data = NUL + b"C abc\nno newline" + NUL + b"M\n\n" + SIMPLE

    events = parse(data)

    assert events[1] == audit.Message(text="no newline")
    assert audit.PathTouched(path="x.txt") in events


@pytest.mark.unit
def test_several_records_in_a_row_are_separated() -> None:
    data = record("one", "a\n", SIMPLE) + record("two", "b\n")

    commits = [e.commit for e in parse(data) if isinstance(e, audit.CommitStart)]

    assert commits == ["one", "two"]


@pytest.mark.unit
def test_a_content_line_beginning_with_plus_plus_is_added_text() -> None:
    diff = b"diff --git a/p b/p\n--- a/p\n+++ b/p\n@@ -0,0 +1 @@\n+++plus\n"

    events = parse(record("a", "", diff))

    assert audit.AddedLine(text="++plus") in events


@pytest.mark.unit
def test_removed_context_and_marker_lines_are_not_added_text() -> None:
    diff = (
        b"diff --git a/p b/p\n--- a/p\n+++ b/p\n@@ -1,3 +1,2 @@\n"
        b" context\n--- removed that looks like a header\n"
        b"\n\\ No newline at end of file\n+kept\n"
    )

    events = parse(record("a", "", diff))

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
    diff = header + b"\nindex 1..2 100644\n"

    assert parse(record("a", "", diff))[2:] == [audit.PathTouched(path=path)]


@pytest.mark.unit
def test_a_path_with_unequal_halves_is_taken_from_the_plus_header() -> None:
    diff = b"diff --git a/old b/new\n--- a/old\n+++ b/new\t\n@@ -0,0 +1 @@\n+x\n"

    events = parse(record("a", "", diff))

    assert audit.PathTouched(path="new") in events


@pytest.mark.unit
def test_a_deleted_file_a_mode_change_and_an_empty_file_give_only_the_path() -> None:
    diff = (
        b"diff --git a/.env b/.env\ndeleted file mode 100644\nindex 1..0\n"
        b"--- a/.env\n+++ /dev/null\n@@ -1 +0,0 @@\n-secret\n"
        b"diff --git a/run b/run\nold mode 100644\nnew mode 100755\n"
        b"diff --git a/empty b/empty\nnew file mode 100644\nindex 0..e69de29\n"
    )

    events = parse(record("a", "", diff))

    assert events[2:] == [
        audit.PathTouched(path=".env"),
        audit.PathTouched(path="run"),
        audit.PathTouched(path="empty"),
    ]


@pytest.mark.unit
def test_a_record_marker_inside_a_binary_hunk_line_does_not_start_a_record() -> None:
    diff = (
        b"diff --git a/b.bin b/b.bin\n--- a/b.bin\n+++ b/b.bin\n@@ -0,0 +1 @@\n"
        b"+abc" + NUL + b"C 123456789012 tail\n"
    )

    events = parse(record("a", "", diff))

    assert [e for e in events if isinstance(e, audit.CommitStart)] == [
        audit.CommitStart(commit="a")
    ]
    added = [e for e in events if isinstance(e, audit.AddedLine)]
    assert len(added) == 1
    assert "tail" in added[0].text


@pytest.mark.unit
@pytest.mark.parametrize("separator", ["\r", "\x0c", chr(0x2028), "\x1c"])
def test_only_a_newline_splits_a_line(separator: str) -> None:
    hostile = f"+a{separator}diff --git a/p b/p".encode()
    diff = b"diff --git a/p b/p\n--- a/p\n+++ b/p\n@@ -0,0 +1 @@\n" + hostile + b"\n"

    events = parse(record("a", "", diff))

    assert [e for e in events if isinstance(e, audit.PathTouched)] == [
        audit.PathTouched(path="p")
    ]
    assert len([e for e in events if isinstance(e, audit.AddedLine)]) == 1


@pytest.mark.unit
def test_non_utf8_content_is_decoded_with_replacement() -> None:
    diff = b"diff --git a/p b/p\n@@ -0,0 +1 @@\n+\xff\xfe abc\n"

    events = parse(record("a", "", diff))

    added = [e for e in events if isinstance(e, audit.AddedLine)]
    assert added[0].text.endswith(" abc")
    assert "�" in added[0].text


@pytest.mark.unit
def test_a_very_long_line_is_one_added_line() -> None:
    diff = b"diff --git a/p b/p\n@@ -0,0 +1 @@\n+" + b"x" * 200_000 + b"\n"

    added = [e for e in parse(record("a", "", diff)) if isinstance(e, audit.AddedLine)]

    assert len(added) == 1
    assert len(added[0].text) == 200_000


COMBINED = (
    b"diff --cc f.txt\nindex 1,2..3\n--- a/f.txt\n+++ b/f.txt\n"
    b"@@@ -1,2 -1,2 +1,4 @@@\n  context\n++RESOLUTION\n +from one\n+ from two\n"
    b" -removed in two\n"
)


@pytest.mark.unit
def test_a_combined_hunk_counts_only_lines_added_against_every_parent() -> None:
    events = parse(record("m", "", COMBINED))

    assert [e for e in events if isinstance(e, audit.AddedLine)] == [
        audit.AddedLine(text="RESOLUTION")
    ]


@pytest.mark.unit
def test_an_octopus_hunk_uses_three_prefix_columns() -> None:
    diff = (
        b"diff --cc f\n--- a/f\n+++ b/f\n@@@@ -1 -1 -1 +1,2 @@@@\n"
        b"+++NEW\n++ two parents only\n"
    )

    added = [e for e in parse(record("m", "", diff)) if isinstance(e, audit.AddedLine)]

    assert added == [audit.AddedLine(text="NEW")]


@pytest.mark.unit
def test_the_parser_is_lazy() -> None:
    result = audit.parse_stream(lines=io.BytesIO(record("a", "x\n", SIMPLE)))

    assert iter(result) is result
    assert next(result) == audit.CommitStart(commit="a")


@pytest.mark.unit
def test_the_staged_diff_has_no_record_header_but_the_same_shape() -> None:
    header = NUL + b"C STAGED\n" + b"note\n" + NUL + b"M\n\n"

    events = parse(header + SIMPLE)

    assert events[0] == audit.CommitStart(commit="STAGED")
    assert audit.AddedLine(text="two") in events


def refs(*items: tuple[str, str, str]) -> bytes:
    """Return ``for-each-ref`` output for ``(id, type, contents)`` items."""
    return b"".join(
        f"{oid}\0{kind}\0{text}\0\0\n".encode() for oid, kind, text in items
    )


@pytest.mark.unit
def test_ref_records_are_split_with_multiline_contents() -> None:
    raw = refs(
        ("c" * 40, "commit", "a subject\nsecond line\n"),
        ("d" * 40, "tag", "release\n\nnotes\n"),
        ("e" * 40, "commit", ""),
    )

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
    assert audit.parse_ref_records(raw=b"") == []


@pytest.mark.unit
def test_an_octal_escape_in_a_quoted_name_is_decoded() -> None:
    diff = b'diff --git "a/tab\\011x" "b/tab\\011x"\nindex 1..2 100644\n'

    assert parse(record("a", "", diff))[2:] == [audit.PathTouched(path="tab\tx")]


@pytest.mark.unit
def test_an_unclear_header_with_an_index_line_still_finds_the_plus_path() -> None:
    diff = b"diff --git a/old b/new\nindex 1..2 100644\n--- a/old\n+++ b/new\n"

    assert parse(record("a", "", diff))[2:] == [audit.PathTouched(path="new")]


@pytest.mark.unit
def test_an_unclear_header_for_a_deleted_file_uses_the_minus_path() -> None:
    diff = b"diff --git a/old b/new\n--- a/old\n+++ /dev/null\n"

    assert parse(record("a", "", diff))[2:] == [audit.PathTouched(path="old")]


@pytest.mark.unit
def test_an_unclear_header_with_no_path_lines_is_reported_raw_at_the_end() -> None:
    diff = b"diff --git a/old b/new\nindex 1..2 100644\n"

    assert parse(record("a", "", diff))[2:] == [audit.PathTouched(path="a/old b/new")]


@pytest.mark.unit
def test_an_unclear_header_with_no_path_at_all_gives_no_path() -> None:
    diff = b"diff --git a/old b/new\n--- /dev/null\n+++ /dev/null\n"

    assert parse(record("a", "", diff))[2:] == []
