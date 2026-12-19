"""Unit tests for the shared example store: format, merging, rebuilding (FR-005)."""

# Standard libraries
import json
import logging
import stat
from pathlib import Path
from unittest.mock import patch

# Third-party packages
import pytest
from hypothesis import given
from hypothesis import strategies as st

# Local application
from aoc_framework.cache import examples as examples_module
from aoc_framework.cache.examples import (
    Entry,
    SharedExamples,
    empty_examples,
    from_examples,
    merge_parts,
    read_shared_examples,
    replace_parts,
    to_examples,
    write_shared_examples,
)
from aoc_framework.users._aocd import Example

DIR_MODE = 0o700
FILE_MODE = 0o600


def mode_of(path: Path) -> int:
    """Return the permission bits of ``path``."""
    return stat.S_IMODE(path.stat().st_mode)


def entry(text: str, answer: str | None = None) -> Entry:
    """Return one stored example entry."""
    return {"input_data": text, "answer": answer}


def data(**parts: list[Entry]) -> SharedExamples:
    """Return a shared-examples value with the given parts."""
    return {"version": 1, "parts": parts}


@pytest.fixture
def shared_file(tmp_path: Path) -> Path:
    """Return the path of a shared example file under a fake data folder."""
    return tmp_path / "examples" / "2016" / "2016_06_examples.json"


def write_raw(path: Path, content: str | bytes) -> None:
    """Write ``content`` exactly, creating the folder."""
    path.parent.mkdir(parents=True, exist_ok=True)
    if isinstance(content, bytes):
        path.write_bytes(content)
    else:
        path.write_text(content, encoding="utf-8")


@pytest.mark.unit
def test_a_missing_file_reads_as_none_without_a_warning(
    shared_file: Path, caplog: pytest.LogCaptureFixture
) -> None:
    """Show that a missing file reads as none without a warning."""
    # Act / Assert
    with caplog.at_level(logging.WARNING):
        assert read_shared_examples(path=shared_file) is None
    assert not caplog.records


DAMAGED = {
    "not utf-8": b"\xff\xfe\x00",
    "not json": "{ nope",
    "not an object": "[1]",
    "wrong version": json.dumps(dict(data(a=[entry("x")])) | {"version": 2}),
    "version is a bool": json.dumps(dict(data(a=[entry("x")])) | {"version": True}),
    "version is text": json.dumps(dict(data(a=[entry("x")])) | {"version": "1"}),
    "no parts": json.dumps({"version": 1}),
    "parts not an object": json.dumps({"version": 1, "parts": []}),
    "unknown part": json.dumps(data(c=[entry("x")])),
    "part not a list": json.dumps({"version": 1, "parts": {"a": {}}}),
    "entry not an object": json.dumps({"version": 1, "parts": {"a": ["x"]}}),
    "entry without input": json.dumps(
        {"version": 1, "parts": {"a": [{"answer": "1"}]}}
    ),
    "input not text": json.dumps(
        {"version": 1, "parts": {"a": [{"input_data": 3, "answer": None}]}}
    ),
    "answer not text": json.dumps(
        {"version": 1, "parts": {"a": [{"input_data": "x", "answer": 3}]}}
    ),
    "answer missing": json.dumps({"version": 1, "parts": {"a": [{"input_data": "x"}]}}),
}


@pytest.mark.unit
@pytest.mark.parametrize("name", sorted(DAMAGED))
def test_a_damaged_file_reads_as_none_with_a_warning_that_quotes_no_content(
    shared_file: Path, caplog: pytest.LogCaptureFixture, name: str
) -> None:
    """Show that a damaged file reads as none with a warning that quotes no content."""
    # Arrange
    write_raw(shared_file, DAMAGED[name])

    # Act
    with caplog.at_level(logging.WARNING):
        assert read_shared_examples(path=shared_file) is None

    # Assert
    messages = [record.getMessage() for record in caplog.records]
    assert any(shared_file.name in message for message in messages)
    assert not any("nope" in message or "input_data" in message for message in messages)


@pytest.mark.unit
def test_a_valid_file_reads_back(shared_file: Path) -> None:
    """Show that a valid file reads back."""
    # Arrange
    value = data(a=[entry("in", "1")], b=[entry("in", None)])
    write_raw(shared_file, json.dumps(value))

    # Act / Assert
    assert read_shared_examples(path=shared_file) == value


@pytest.mark.unit
def test_merge_adds_a_part_that_is_not_stored_and_never_replaces_one() -> None:
    """Show that `merge` adds a part that is not stored and never replaces one."""
    # Arrange
    stored = data(a=[entry("old", "1")])
    extracted = data(a=[entry("new", "9")], b=[entry("b-in", "2")])

    # Act
    merged = merge_parts(stored=stored, extracted=extracted)

    # Assert
    assert merged == data(a=[entry("old", "1")], b=[entry("b-in", "2")])
    assert stored == data(a=[entry("old", "1")])  # the input is not changed


@pytest.mark.unit
def test_replace_replaces_exactly_the_supplied_parts() -> None:
    """Show that `replace` replaces exactly the supplied parts."""
    # Arrange
    stored = data(a=[entry("old-a", "1")], b=[entry("old-b", "2")])

    # Act
    replaced = replace_parts(stored=stored, extracted=data(b=[entry("new-b", "3")]))

    # Assert
    assert replaced == data(a=[entry("old-a", "1")], b=[entry("new-b", "3")])


@pytest.mark.unit
def test_from_examples_splits_by_part_drops_extra_and_keeps_answerless_under_a() -> (
    None
):
    """Show that `from_examples` splits by part and keeps answerless ones under A."""
    # Arrange
    examples = [
        Example("one", "1", "2", {"k": "v"}),
        Example("two", "3", None),
        Example("three", None, "4"),
        Example("four", None, None),
    ]

    # Act / Assert
    assert from_examples(examples=examples) == data(
        a=[entry("one", "1"), entry("two", "3"), entry("four", None)],
        b=[entry("one", "2"), entry("three", "4")],
    )


@pytest.mark.unit
def test_from_no_examples_supplies_no_part() -> None:
    """Show that `from_examples` of no examples supplies no part."""
    # Act / Assert
    assert from_examples(examples=[]) == empty_examples()
    assert empty_examples() == {"version": 1, "parts": {}}


@pytest.mark.unit
def test_to_examples_joins_the_same_input_in_first_seen_order() -> None:
    """Show that `to_examples` joins the same input in first-seen order."""
    # Arrange
    stored = data(
        a=[entry("one", "1"), entry("two", "3"), entry("four", None)],
        b=[entry("three", "4"), entry("one", "2")],
    )

    # Act / Assert
    assert to_examples(data=stored) == [
        Example("one", "1", "2", None),
        Example("two", "3", None, None),
        Example("four", None, None, None),
        Example("three", None, "4", None),
    ]


@pytest.mark.unit
def test_to_examples_of_nothing_is_empty() -> None:
    """Show that `to_examples` of nothing is empty."""
    # Act / Assert
    assert to_examples(data=empty_examples()) == []


@pytest.mark.unit
def test_write_makes_a_private_sorted_file_with_a_newline_and_private_folders(
    tmp_path: Path,
) -> None:
    """Show that `write` makes a private sorted file with a newline."""
    # Arrange
    path = tmp_path / "examples" / "2016" / "2016_06_examples.json"
    value = data(b=[entry("in", "2")], a=[entry("in", "1")])

    # Act
    write_shared_examples(root=tmp_path, path=path, data=value)

    # Assert
    text = path.read_text(encoding="utf-8")
    assert text.endswith("}\n")
    assert text.index('"a"') < text.index('"b"')
    assert json.loads(text) == value
    assert mode_of(path) == FILE_MODE
    assert mode_of(path.parent) == DIR_MODE
    assert mode_of(path.parent.parent) == DIR_MODE


@pytest.mark.unit
def test_a_failed_write_leaves_the_old_file(tmp_path: Path) -> None:
    """Show that a failed write leaves the old file."""
    # Arrange
    path = tmp_path / "examples" / "2016" / "2016_06_examples.json"
    write_shared_examples(root=tmp_path, path=path, data=data(a=[entry("old", "1")]))
    before = path.read_bytes()

    # Act / Assert
    with (
        patch.object(Path, "replace", side_effect=OSError("disk full")),
        pytest.raises(OSError, match="disk full"),
    ):
        write_shared_examples(
            root=tmp_path, path=path, data=data(a=[entry("new", "2")])
        )

    assert path.read_bytes() == before
    assert [p.name for p in path.parent.iterdir()] == [path.name]


@pytest.mark.unit
def test_a_folder_that_cannot_be_made_private_raises_and_writes_nothing(
    tmp_path: Path,
) -> None:
    """Show that a failure to make the folders private reaches the caller."""
    # Arrange
    path = tmp_path / "examples" / "2016" / "2016_06_examples.json"

    # Act / Assert
    with (
        patch.object(examples_module, "ensure_private_tree", side_effect=OSError("no")),
        pytest.raises(OSError, match="no"),
    ):
        write_shared_examples(root=tmp_path, path=path, data=data(a=[entry("x", "1")]))

    assert not path.exists()


texts = st.text(max_size=30)
answers = st.none() | texts
entries = st.lists(st.builds(entry, texts, answers), max_size=5)


@pytest.mark.unit
@given(a=entries, b=entries)
def test_what_is_written_reads_back_identically(a: list[Entry], b: list[Entry]) -> None:
    """Show that what is written reads back identically."""
    import tempfile  # noqa: PLC0415  # a fresh folder for every generated example

    # Act / Assert
    with tempfile.TemporaryDirectory() as folder:
        root = Path(folder)
        path = root / "examples" / "2016" / "2016_06_examples.json"
        value = data(a=a, b=b)

        write_shared_examples(root=root, path=path, data=value)

        assert read_shared_examples(path=path) == value
