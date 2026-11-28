"""Unit tests for owner-only folders and all-or-nothing file writes (FR-015)."""

import os
import stat
from pathlib import Path

import pytest

from aoc_framework import private_files
from aoc_framework.private_files import (
    PRIVATE_DIR_MODE,
    PRIVATE_FILE_MODE,
    PrivatePath,
    ensure_private_dir,
    fsync_directory,
    private_path,
    write_private_atomic,
)

OLD = "old content"
NEW = "new content"


def mode_of(path: Path) -> int:
    """Return the permission bits of ``path``."""
    return stat.S_IMODE(path.stat().st_mode)


def names(folder: Path) -> list[str]:
    """Return the file names in ``folder``, hidden temporary files included."""
    return sorted(item.name for item in folder.iterdir())


def failing_replace(_self: Path, _destination: object) -> Path:
    """Stand in for ``Path.replace`` when the disk is full."""
    message = "disk full"
    raise OSError(message)


def failing_fsync(_descriptor: int) -> None:
    """Stand in for ``os.fsync`` when the disk fails."""
    message = "i/o error"
    raise OSError(message)


@pytest.fixture
def target(tmp_path: Path) -> Path:
    """Return a file that already holds the old content."""
    path = tmp_path / "target.txt"
    path.write_text(OLD, encoding="utf-8")
    return path


@pytest.mark.unit
def test_the_modes_are_owner_only() -> None:
    assert PRIVATE_DIR_MODE == 0o700
    assert PRIVATE_FILE_MODE == 0o600


@pytest.mark.unit
def test_ensure_private_dir_creates_an_owner_only_folder_and_returns_it(
    tmp_path: Path,
) -> None:
    folder = tmp_path / "a" / "b"

    assert ensure_private_dir(path=folder) == folder
    assert folder.is_dir()
    assert mode_of(folder) == PRIVATE_DIR_MODE


@pytest.mark.unit
def test_ensure_private_dir_tightens_a_looser_folder(tmp_path: Path) -> None:
    folder = tmp_path / "loose"
    folder.mkdir(mode=0o755)
    folder.chmod(0o755)

    ensure_private_dir(path=folder)

    assert mode_of(folder) == PRIVATE_DIR_MODE


@pytest.mark.unit
def test_write_private_atomic_creates_an_owner_only_file(tmp_path: Path) -> None:
    path = tmp_path / "new.txt"

    written = write_private_atomic(path=path, text=NEW)

    assert written == len(NEW)
    assert path.read_text(encoding="utf-8") == NEW
    assert mode_of(path) == PRIVATE_FILE_MODE
    assert names(tmp_path) == ["new.txt"]


@pytest.mark.unit
def test_write_private_atomic_round_trips_non_ascii_text(tmp_path: Path) -> None:
    path = tmp_path / "text.txt"
    text = "café ☃ \U0001f384"

    assert write_private_atomic(path=path, text=text) == len(text)
    assert path.read_text(encoding="utf-8") == text


@pytest.mark.unit
def test_write_private_atomic_replaces_an_existing_file(target: Path) -> None:
    write_private_atomic(path=target, text=NEW)

    assert target.read_text(encoding="utf-8") == NEW
    assert mode_of(target) == PRIVATE_FILE_MODE
    assert names(target.parent) == ["target.txt"]


@pytest.mark.unit
def test_write_private_atomic_creates_a_missing_parent_owner_only(
    tmp_path: Path,
) -> None:
    path = tmp_path / "year" / "file.txt"

    write_private_atomic(path=path, text=NEW)

    assert path.read_text(encoding="utf-8") == NEW
    assert mode_of(path.parent) == PRIVATE_DIR_MODE


@pytest.mark.unit
def test_write_private_atomic_honours_encoding_and_errors(tmp_path: Path) -> None:
    latin = tmp_path / "latin.txt"
    ascii_file = tmp_path / "ascii.txt"

    write_private_atomic(path=latin, text="é", encoding="latin-1")
    write_private_atomic(path=ascii_file, text="é", encoding="ascii", errors="replace")

    assert latin.read_bytes() == b"\xe9"
    assert ascii_file.read_bytes() == b"?"


@pytest.mark.unit
def test_a_failed_rename_keeps_the_old_file_and_leaves_no_temporary_file(
    target: Path, monkeypatch: pytest.MonkeyPatch
) -> None:

    monkeypatch.setattr(Path, "replace", failing_replace)

    with pytest.raises(OSError, match="disk full"):
        write_private_atomic(path=target, text=NEW)

    assert target.read_text(encoding="utf-8") == OLD
    assert names(target.parent) == ["target.txt"]


@pytest.mark.unit
def test_a_failed_flush_keeps_the_old_file_and_leaves_no_temporary_file(
    target: Path, monkeypatch: pytest.MonkeyPatch
) -> None:

    monkeypatch.setattr(os, "fsync", failing_fsync)

    with pytest.raises(OSError, match="i/o error"):
        write_private_atomic(path=target, text=NEW)

    assert target.read_text(encoding="utf-8") == OLD
    assert names(target.parent) == ["target.txt"]


@pytest.mark.unit
def test_the_folder_is_synced_once_after_the_rename(
    target: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    events: list[str] = []
    real_replace = Path.replace

    def replace(self: Path, destination: Path) -> Path:
        events.append("replace")
        return real_replace(self, destination)

    def record(*, path: Path) -> None:
        events.append(f"sync {path.name}")

    monkeypatch.setattr(Path, "replace", replace)
    monkeypatch.setattr(private_files, "fsync_directory", record)

    write_private_atomic(path=target, text=NEW)

    assert events == ["replace", f"sync {target.parent.name}"]


@pytest.mark.unit
def test_the_folder_is_not_synced_when_the_rename_fails(
    target: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    synced: list[Path] = []

    monkeypatch.setattr(Path, "replace", failing_replace)
    monkeypatch.setattr(
        private_files, "fsync_directory", lambda *, path: synced.append(path)
    )

    with pytest.raises(OSError, match="disk full"):
        write_private_atomic(path=target, text=NEW)

    assert synced == []


@pytest.mark.unit
def test_fsync_directory_syncs_a_real_folder(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    synced: list[int] = []
    real_fsync = os.fsync
    monkeypatch.setattr(
        os,
        "fsync",
        lambda descriptor: (synced.append(descriptor), real_fsync(descriptor)),
    )

    fsync_directory(path=tmp_path)

    assert len(synced) == 1


@pytest.mark.unit
def test_fsync_directory_reports_a_missing_folder(tmp_path: Path) -> None:
    with pytest.raises(FileNotFoundError):
        fsync_directory(path=tmp_path / "missing")


@pytest.mark.unit
def test_private_path_write_text_is_an_atomic_owner_only_write(tmp_path: Path) -> None:
    path = private_path(path=tmp_path / "page.html")

    written = path.write_text(NEW, encoding="utf-8")

    assert written == len(NEW)
    assert path.read_text(encoding="utf-8") == NEW
    assert mode_of(path) == PRIVATE_FILE_MODE


@pytest.mark.unit
def test_private_path_write_text_keeps_the_old_file_when_it_fails(
    target: Path, monkeypatch: pytest.MonkeyPatch
) -> None:

    monkeypatch.setattr(Path, "replace", failing_replace)

    with pytest.raises(OSError, match="disk full"):
        private_path(path=target).write_text(NEW)

    assert target.read_text(encoding="utf-8") == OLD
    assert names(target.parent) == ["target.txt"]


@pytest.mark.unit
def test_private_path_write_text_defaults_to_utf8(tmp_path: Path) -> None:
    path = private_path(path=tmp_path / "u.txt")

    path.write_text("☃")

    assert path.read_bytes() == "☃".encode()


@pytest.mark.unit
def test_private_path_write_text_honours_encoding_and_errors(tmp_path: Path) -> None:
    latin = private_path(path=tmp_path / "latin.txt")
    ascii_file = private_path(path=tmp_path / "ascii.txt")

    latin.write_text("é", encoding="latin-1")
    ascii_file.write_text("é", encoding="ascii", errors="replace")

    assert latin.read_bytes() == b"\xe9"
    assert ascii_file.read_bytes() == b"?"


@pytest.mark.unit
@pytest.mark.parametrize(
    ("newline", "expected"),
    [(None, b"a\nb"), ("", b"a\nb"), ("\n", b"a\nb"), ("\r\n", b"a\r\nb")],
)
def test_private_path_write_text_applies_the_newline_rule(
    tmp_path: Path, newline: str | None, expected: bytes
) -> None:
    path = private_path(path=tmp_path / "n.txt")

    path.write_text("a\nb", newline=newline)

    assert path.read_bytes() == expected


@pytest.mark.unit
def test_private_path_behaves_like_a_path_and_derived_paths_keep_the_type(
    tmp_path: Path,
) -> None:
    base = private_path(path=tmp_path)
    child = base / "x.txt"
    child.write_text(NEW)

    assert isinstance(base, Path)
    assert isinstance(child, PrivatePath)
    assert isinstance(child.parent, PrivatePath)
    assert isinstance(child.with_name("y.txt"), PrivatePath)
    assert child.is_file()
    assert child.exists()
    assert child.read_text() == NEW
