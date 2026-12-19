"""Unit tests for owner-only folders and all-or-nothing file writes (FR-015)."""

# Standard libraries
import os
import stat
from pathlib import Path

# Third-party packages
import pytest

# Local application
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
    """Show that the private folder and file modes are owner-only."""
    # Act / Assert
    assert PRIVATE_DIR_MODE == 0o700
    assert PRIVATE_FILE_MODE == 0o600


@pytest.mark.unit
def test_ensure_private_dir_creates_an_owner_only_folder_and_returns_it(
    tmp_path: Path,
) -> None:
    """Show that a missing folder is created owner-only and returned."""
    # Arrange
    folder = tmp_path / "a" / "b"

    # Act / Assert
    assert ensure_private_dir(path=folder) == folder
    assert folder.is_dir()
    assert mode_of(folder) == PRIVATE_DIR_MODE


@pytest.mark.unit
def test_ensure_private_dir_tightens_a_looser_folder(tmp_path: Path) -> None:
    """Show that an existing looser folder is tightened to owner-only."""
    # Arrange
    folder = tmp_path / "loose"
    folder.mkdir(mode=0o755)
    folder.chmod(0o755)

    # Act
    ensure_private_dir(path=folder)

    # Assert
    assert mode_of(folder) == PRIVATE_DIR_MODE


@pytest.mark.unit
def test_write_private_atomic_creates_an_owner_only_file(tmp_path: Path) -> None:
    """Show that a new file is written owner-only with nothing else left behind."""
    # Arrange
    path = tmp_path / "new.txt"

    # Act
    written = write_private_atomic(path=path, text=NEW)

    # Assert
    assert written == len(NEW)
    assert path.read_text(encoding="utf-8") == NEW
    assert mode_of(path) == PRIVATE_FILE_MODE
    assert names(tmp_path) == ["new.txt"]


@pytest.mark.unit
def test_write_private_atomic_round_trips_non_ascii_text(tmp_path: Path) -> None:
    """Show that non-ASCII text is written and read back unchanged."""
    # Arrange
    path = tmp_path / "text.txt"
    text = "café ☃ \U0001f384"

    # Act / Assert
    assert write_private_atomic(path=path, text=text) == len(text)
    assert path.read_text(encoding="utf-8") == text


@pytest.mark.unit
def test_write_private_atomic_replaces_an_existing_file(target: Path) -> None:
    """Show that an existing file is replaced and no temporary file remains."""
    # Act
    write_private_atomic(path=target, text=NEW)

    # Assert
    assert target.read_text(encoding="utf-8") == NEW
    assert mode_of(target) == PRIVATE_FILE_MODE
    assert names(target.parent) == ["target.txt"]


@pytest.mark.unit
def test_write_private_atomic_creates_a_missing_parent_owner_only(
    tmp_path: Path,
) -> None:
    """Show that a missing parent folder is created owner-only."""
    # Arrange
    path = tmp_path / "year" / "file.txt"

    # Act
    write_private_atomic(path=path, text=NEW)

    # Assert
    assert path.read_text(encoding="utf-8") == NEW
    assert mode_of(path.parent) == PRIVATE_DIR_MODE


@pytest.mark.unit
def test_write_private_atomic_honours_encoding_and_errors(tmp_path: Path) -> None:
    """Show that the encoding and the error handler are honoured."""
    # Arrange
    latin = tmp_path / "latin.txt"
    ascii_file = tmp_path / "ascii.txt"

    # Act
    write_private_atomic(path=latin, text="é", encoding="latin-1")
    write_private_atomic(path=ascii_file, text="é", encoding="ascii", errors="replace")

    # Assert
    assert latin.read_bytes() == b"\xe9"
    assert ascii_file.read_bytes() == b"?"


@pytest.mark.unit
def test_a_failed_rename_keeps_the_old_file_and_leaves_no_temporary_file(
    target: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Show that a failed rename keeps the old file and leaves no temporary file."""
    # Arrange
    monkeypatch.setattr(Path, "replace", failing_replace)

    # Act / Assert
    with pytest.raises(OSError, match="disk full"):
        write_private_atomic(path=target, text=NEW)

    assert target.read_text(encoding="utf-8") == OLD
    assert names(target.parent) == ["target.txt"]


@pytest.mark.unit
def test_a_failed_flush_keeps_the_old_file_and_leaves_no_temporary_file(
    target: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Show that a failed flush keeps the old file and leaves no temporary file."""
    # Arrange
    monkeypatch.setattr(os, "fsync", failing_fsync)

    # Act / Assert
    with pytest.raises(OSError, match="i/o error"):
        write_private_atomic(path=target, text=NEW)

    assert target.read_text(encoding="utf-8") == OLD
    assert names(target.parent) == ["target.txt"]


@pytest.mark.unit
def test_the_folder_is_synced_once_after_the_rename(
    target: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Show that the folder is synced once, after the rename."""
    # Arrange
    events: list[str] = []
    real_replace = Path.replace

    def replace(self: Path, destination: Path) -> Path:
        events.append("replace")
        return real_replace(self, destination)

    def record(*, path: Path) -> None:
        events.append(f"sync {path.name}")

    monkeypatch.setattr(Path, "replace", replace)
    monkeypatch.setattr(private_files, "fsync_directory", record)

    # Act
    write_private_atomic(path=target, text=NEW)

    # Assert
    assert events == ["replace", f"sync {target.parent.name}"]


@pytest.mark.unit
def test_the_folder_is_not_synced_when_the_rename_fails(
    target: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Show that the folder is not synced when the rename fails."""
    # Arrange
    synced: list[Path] = []

    monkeypatch.setattr(Path, "replace", failing_replace)
    monkeypatch.setattr(
        private_files, "fsync_directory", lambda *, path: synced.append(path)
    )

    # Act / Assert
    with pytest.raises(OSError, match="disk full"):
        write_private_atomic(path=target, text=NEW)

    assert synced == []


@pytest.mark.unit
def test_fsync_directory_syncs_a_real_folder(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Show that a real folder is synced exactly once."""
    # Arrange
    synced: list[int] = []
    real_fsync = os.fsync
    monkeypatch.setattr(
        os,
        "fsync",
        lambda descriptor: (synced.append(descriptor), real_fsync(descriptor)),
    )

    # Act
    fsync_directory(path=tmp_path)

    # Assert
    assert len(synced) == 1


@pytest.mark.unit
def test_fsync_directory_reports_a_missing_folder(tmp_path: Path) -> None:
    """Show that syncing a missing folder reports it."""
    # Act / Assert
    with pytest.raises(FileNotFoundError):
        fsync_directory(path=tmp_path / "missing")


@pytest.mark.unit
def test_private_path_write_text_is_an_atomic_owner_only_write(tmp_path: Path) -> None:
    """Show that writing through a private path is atomic and owner-only."""
    # Arrange
    path = private_path(path=tmp_path / "page.html")

    # Act
    written = path.write_text(NEW, encoding="utf-8")

    # Assert
    assert written == len(NEW)
    assert path.read_text(encoding="utf-8") == NEW
    assert mode_of(path) == PRIVATE_FILE_MODE


@pytest.mark.unit
def test_private_path_write_text_keeps_the_old_file_when_it_fails(
    target: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Show that a failed write through a private path keeps the old file."""
    # Arrange
    monkeypatch.setattr(Path, "replace", failing_replace)

    # Act / Assert
    with pytest.raises(OSError, match="disk full"):
        private_path(path=target).write_text(NEW)

    assert target.read_text(encoding="utf-8") == OLD
    assert names(target.parent) == ["target.txt"]


@pytest.mark.unit
def test_private_path_write_text_defaults_to_utf8(tmp_path: Path) -> None:
    """Show that a private path writes UTF-8 by default."""
    # Arrange
    path = private_path(path=tmp_path / "u.txt")

    # Act
    path.write_text("☃")

    # Assert
    assert path.read_bytes() == "☃".encode()


@pytest.mark.unit
def test_private_path_write_text_treats_an_empty_encoding_and_errors_as_omitted(
    tmp_path: Path,
) -> None:
    """Show that an empty encoding and error handler fall back to the defaults."""
    # Arrange
    path = private_path(path=tmp_path / "empty.txt")

    # Act
    path.write_text("☃", encoding="", errors="")

    # Assert
    assert path.read_bytes() == "☃".encode()


@pytest.mark.unit
def test_private_path_write_text_honours_encoding_and_errors(tmp_path: Path) -> None:
    """Show that a private path honours the encoding and the error handler."""
    # Arrange
    latin = private_path(path=tmp_path / "latin.txt")
    ascii_file = private_path(path=tmp_path / "ascii.txt")

    # Act
    latin.write_text("é", encoding="latin-1")
    ascii_file.write_text("é", encoding="ascii", errors="replace")

    # Assert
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
    """Show that a private path applies the newline rule of the argument."""
    # Arrange
    path = private_path(path=tmp_path / "n.txt")

    # Act
    path.write_text("a\nb", newline=newline)

    # Assert
    assert path.read_bytes() == expected


@pytest.mark.unit
def test_private_path_behaves_like_a_path_and_derived_paths_keep_the_type(
    tmp_path: Path,
) -> None:
    """Show that a private path is a path and its derived paths keep the type."""
    # Arrange
    base = private_path(path=tmp_path)

    # Act
    child = base / "x.txt"
    child.write_text(NEW)

    # Assert
    assert isinstance(base, Path)
    assert isinstance(child, PrivatePath)
    assert isinstance(child.parent, PrivatePath)
    assert isinstance(child.with_name("y.txt"), PrivatePath)
    assert child.is_file()
    assert child.exists()
    assert child.read_text() == NEW
