"""Owner-only folders and all-or-nothing file writes (FR-015).

Everything this project keeps in ``aoc-data/`` is private to its owner. This module
holds the two small building blocks for that, shared by the user store
(:mod:`aoc_framework.users.store`) and the page cache (:mod:`aoc_framework.cache`):

* :func:`ensure_private_dir` creates a folder readable by its owner only, and
  :func:`ensure_private_tree` does so for every level of a nested path;
* :func:`write_private_atomic` replaces a file all-or-nothing (a temporary owner-only
  file in the same folder, flushed to disk and renamed over the target), so a crash or a
  simultaneous write never leaves a partial file.

:class:`PrivatePath` is a path whose ``write_text`` is :func:`write_private_atomic`. The
upstream aocd library writes its answers, solved pages, and submit record with
``write_text`` on the paths it holds, so handing it ``PrivatePath`` objects makes those
writes atomic and owner-only without overriding any of its methods.
"""

# Standard libraries
import contextlib
import os
import tempfile
from pathlib import Path

# Third-party packages
# None

# Local application
# None

PRIVATE_DIR_MODE = 0o700
PRIVATE_FILE_MODE = 0o600
DEFAULT_ENCODING = "utf-8"
DEFAULT_ERRORS = "strict"
PLAIN_NEWLINES = (None, "", "\n")


def ensure_private_dir(path: Path) -> Path:
    """Create ``path`` owner-only (mode 0700), or tighten it if it is looser.

    Args:
        path: The directory to create or tighten; missing parents are created.

    Returns:
        ``path``, for chaining.
    """
    path.mkdir(mode=PRIVATE_DIR_MODE, parents=True, exist_ok=True)
    path.chmod(PRIVATE_DIR_MODE)
    return path


def ensure_private_tree(root: Path, path: Path) -> Path:
    """Make every folder from just below ``root`` down to ``path`` owner-only.

    ``mkdir(parents=True)`` gives the intermediate folders the default mode, so each
    level is created and tightened on its own. ``root`` itself is left as it is.

    Args:
        root: An existing folder that is not changed.
        path: The deepest folder wanted; it must be ``root`` or below it.

    Returns:
        ``path``, for chaining.

    Raises:
        ValueError: If ``path`` is not inside ``root``; nothing is created.
    """
    if root != path and root not in path.parents:
        msg = f"{path} is not inside {root}"
        raise ValueError(msg)
    for level in reversed([*path.parents, path]):
        if root in level.parents:
            ensure_private_dir(path=level)
    return path


def fsync_directory(path: Path) -> None:
    """Flush a directory entry to disk so a rename survives a crash.

    Args:
        path: The directory whose entry changed.
    """
    descriptor = os.open(path, os.O_RDONLY)
    try:
        os.fsync(descriptor)
    finally:
        os.close(descriptor)


def write_private_atomic(
    path: Path,
    text: str,
    encoding: str = DEFAULT_ENCODING,
    errors: str = DEFAULT_ERRORS,
) -> int:
    """Replace ``path`` with ``text`` all-or-nothing, readable by its owner only.

    The new contents go to a temporary owner-only file in the same folder, are flushed
    to disk, and are then renamed over the target, so the target is always either the
    old file or the complete new one. The folder is created or tightened to owner-only,
    and synced after the rename. On any failure the temporary file is removed and the
    old file is left as it was.

    Args:
        path: The file to write.
        text: The new contents.
        encoding: How to encode ``text``.
        errors: How to handle characters ``encoding`` cannot represent.

    Returns:
        The number of characters written.

    Raises:
        OSError: If the folder, the temporary file, the rename or a flush fails; the
            error is re-raised after the temporary file is removed.
        UnicodeError: If ``text`` cannot be encoded with ``errors`` as given.
    """
    folder = ensure_private_dir(path=path.parent)
    descriptor, temporary = tempfile.mkstemp(
        dir=folder, prefix=f".{path.name}.", suffix=".tmp"
    )
    try:
        with os.fdopen(descriptor, "wb") as handle:
            handle.write(text.encode(encoding, errors))
            handle.flush()
            os.fsync(handle.fileno())
        Path(temporary).replace(path)
    except BaseException:
        # The temporary file may already be gone; the original error is what counts.
        with contextlib.suppress(FileNotFoundError):
            Path(temporary).unlink()
        raise
    fsync_directory(path=folder)
    return len(text)


class PrivatePath(Path):
    """A path whose ``write_text`` is an all-or-nothing, owner-only write.

    It behaves like any other :class:`~pathlib.Path`; only ``write_text`` differs, and
    paths derived from it (``/``, ``parent``, ``with_name``) are ``PrivatePath`` too.
    """

    # Public methods
    def write_text(
        self,
        data: str,
        encoding: str | None = None,
        errors: str | None = None,
        newline: str | None = None,
    ) -> int:
        """Write ``data`` with :func:`write_private_atomic`.

        Args:
            data: The text to write.
            encoding: How to encode it; UTF-8 when omitted.
            errors: How to handle unencodable characters; strict when omitted.
            newline: ``None``, the empty string, or a lone line feed leave newlines
                alone; any other value replaces each line feed.

        Returns:
            The number of characters written.
        """
        text = data if newline in PLAIN_NEWLINES else data.replace("\n", str(newline))
        return write_private_atomic(
            path=Path(self),
            text=text,
            encoding=encoding or DEFAULT_ENCODING,
            errors=errors or DEFAULT_ERRORS,
        )


def private_path(path: Path) -> PrivatePath:
    """Return ``path`` as a :class:`PrivatePath`.

    ``PrivatePath`` derives from :class:`~pathlib.Path`, which takes no keyword
    arguments, so this function is how the project builds one with the argument named.

    Args:
        path: The path to wrap.

    Returns:
        A ``PrivatePath`` for the same location.
    """
    build = PrivatePath  # a pathlib.Path subclass cannot take keywords
    return build(path)
