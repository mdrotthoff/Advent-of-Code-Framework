"""Small helpers for starting a snap-packaged or script-launched Firefox.

Firefox installed as a snap puts a trap on the ``PATH``: ``firefox`` is a shell-script
launcher outside the snap folder, while the snap itself can only read profile folders
under its own ``common`` folder (UAT-21). The functions here recognise a snap program
and a launcher script, summarise a start failure into one line, and define the error
a browser session raises when its window is gone. They use no browser library, so they
can be tested with plain files.
"""

# Standard libraries
from collections.abc import Callable
from pathlib import Path

# Third-party packages
# None

# Local application
# None

SNAP_ROOT = Path("/snap")
SNAPD = Path("/usr/lib/snapd/snapd")  # where /snap/bin/<program> links resolve to
SNAP_FIREFOX_BINARY = Path("/snap/firefox/current/usr/lib/firefox/firefox")
LAUNCHER_HEADER = b"#!"
START_FAILURE_LIMIT = 200

type Which = Callable[[str], str | None]


class BrowserGoneError(Exception):
    """Raised by a driver session when its browser window is no longer there."""

    # Initialization
    def __init__(self, message: str) -> None:
        """Keep the message; the parameter is named so that callers can name it.

        Args:
            message: What the driver reported.
        """
        super().__init__(message)


def is_launcher_script(path: Path) -> bool:
    """Say whether ``path`` is a script (starts with ``#!``) rather than a program.

    Args:
        path: The file to inspect.

    Returns:
        ``True`` for a script; ``False`` for anything else, including a file that
        is missing or cannot be read.
    """
    try:
        with path.open("rb") as handle:
            return handle.read(len(LAUNCHER_HEADER)) == LAUNCHER_HEADER
    except OSError:
        return False


def is_snap_executable(
    path: Path, snap_root: Path | None = None, snapd: Path | None = None
) -> bool:
    """Say whether ``path`` belongs to a snap package.

    Links such as ``/snap/bin/geckodriver`` resolve either into the snap folder or
    to the ``snapd`` launcher, so the resolved path is compared with both.

    Args:
        path: The program to inspect (links are followed).
        snap_root: The snap folder; defaults to ``/snap``.
        snapd: The snap launcher; defaults to ``/usr/lib/snapd/snapd``.

    Returns:
        ``True`` when the program is a snap.
    """
    root = SNAP_ROOT if snap_root is None else snap_root
    launcher = SNAPD if snapd is None else snapd
    resolved = path.resolve()
    return resolved == launcher.resolve() or root.resolve() in resolved.parents


def summarize_start_failure(text: str, limit: int = START_FAILURE_LIMIT) -> str:
    """Reduce the text of a browser start failure to one short line (issue #3).

    Firefox's own error output can be long and span several lines. The words are
    joined into one line with single spaces so the error message stays short; the
    full text is not lost, because the caller keeps the start log in the profile
    until the profile is deleted.

    Args:
        text: The text of Firefox's error.
        limit: The longest summary to return, counting a trailing ``...``.

    Returns:
        A single line of at most ``limit`` characters; ``unknown error`` when the text
        holds nothing readable.
    """
    summary = " ".join(text.split())
    if not summary:
        return "unknown error"
    if len(summary) > limit:
        return summary[: limit - len("...")] + "..."
    return summary
