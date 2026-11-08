"""Finding a Firefox and a geckodriver that work together for the assisted login.

Firefox installed as a snap puts two traps on the ``PATH``: ``firefox`` is a
shell-script launcher that geckodriver refuses as a browser binary, and ``geckodriver``
is confined by AppArmor, which refuses signals from other confined programs such as a
VS Code terminal (profile ``vscode``). A login started from there cannot stop it
afterwards, so a process is left behind (issue #1). The functions here recognise both
cases. They use no browser library, so they can be tested with plain files;
``default_driver_factory`` in :mod:`framework.users.acquire` is the only code that
talks to Selenium.
"""

import re
import shutil
from collections.abc import Callable
from pathlib import Path

SNAP_ROOT = Path("/snap")
SNAPD = Path("/usr/lib/snapd/snapd")  # where /snap/bin/<program> links resolve to
SNAP_FIREFOX_BINARY = Path("/snap/firefox/current/usr/lib/firefox/firefox")
LAUNCHER_HEADER = b"#!"
START_FAILURE_LIMIT = 200
# Selenium Manager reports failures as a Python-style dictionary inside the error text.
# A regular expression is used on purpose: the text comes from Selenium and may be
# malformed, which would make ``ast.literal_eval`` fail.
MANAGER_MESSAGE = re.compile(
    r"""['"]message['"]:\s*(?P<quote>['"])(?P<text>.*?)(?P=quote)""", re.DOTALL
)

type Which = Callable[[str], str | None]


class BrowserGoneError(Exception):
    """Raised by a driver session when its browser window is no longer there."""


def is_launcher_script(*, path: Path) -> bool:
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
    *, path: Path, snap_root: Path | None = None, snapd: Path | None = None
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


def snap_driver_in_path(
    *,
    which: Which = shutil.which,
    snap_root: Path | None = None,
    snapd: Path | None = None,
) -> bool:
    """Say whether the ``geckodriver`` found on the ``PATH`` is a snap.

    Args:
        which: Finds a program on the ``PATH`` (replaced in tests).
        snap_root: The snap folder; defaults to ``/snap``.
        snapd: The snap launcher; defaults to ``/usr/lib/snapd/snapd``.

    Returns:
        ``True`` when a snap geckodriver would be used; from a confined terminal it
        may be left running after a login.
    """
    found = which("geckodriver")
    return found is not None and is_snap_executable(
        path=Path(found), snap_root=snap_root, snapd=snapd
    )


def resolve_firefox_binary(
    *,
    binary: Path | None,
    which: Which = shutil.which,
    snap_binary: Path | None = None,
) -> Path | None:
    """Choose the Firefox program geckodriver should start.

    An explicit ``binary`` wins. Otherwise the ``firefox`` on the ``PATH`` is used
    unless it is a launcher script, in which case the real snap binary is used when it
    exists. ``None`` means "no better choice": Selenium decides.

    Args:
        binary: The browser the owner asked for, if any.
        which: Finds a program on the ``PATH`` (replaced in tests).
        snap_binary: The real snap Firefox; defaults to the standard snap location.

    Returns:
        The program to start, or ``None``.
    """
    if binary is not None:
        return binary
    snap = SNAP_FIREFOX_BINARY if snap_binary is None else snap_binary
    found = which("firefox")
    if found is None or is_launcher_script(path=Path(found)):
        return snap if snap.is_file() else None
    return Path(found)


def driver_manager_arguments(*, firefox: Path | None) -> list[str]:
    """Build the Selenium Manager request for a regular geckodriver.

    ``--skip-driver-in-path`` ignores the snap driver on the ``PATH``; the browser
    itself is never downloaded and no usage statistics are sent.

    Args:
        firefox: The browser binary the driver must match, if known.

    Returns:
        The command-line arguments for Selenium Manager.
    """
    arguments = [
        "--browser",
        "firefox",
        "--driver",
        "geckodriver",
        "--skip-driver-in-path",
        "--avoid-browser-download",
        "--avoid-stats",
    ]
    if firefox is not None:
        arguments += ["--browser-path", str(firefox)]
    return arguments


def summarize_start_failure(*, text: str, limit: int = START_FAILURE_LIMIT) -> str:
    """Reduce the text of a browser start failure to one short line (issue #3).

    Selenium's own text can be a long block: the whole Selenium Manager command line,
    a dictionary, and a stack trace. The useful part is the cause, so this keeps the
    ``message`` entry of a Selenium Manager result when there is one, and otherwise the
    first line before any stack trace. The full text is not lost: the caller keeps it on
    the exception chain.

    Args:
        text: The text of Selenium's error.
        limit: The longest summary to return, counting a trailing ``...``.

    Returns:
        A single line of at most ``limit`` characters; ``unknown error`` when the text
        holds nothing readable.
    """
    found = MANAGER_MESSAGE.search(text)
    if found is not None:
        candidate = found["text"]
    else:
        head = text.split("Stacktrace:", 1)[0].strip().removeprefix("Message:")
        candidate = next((line for line in head.splitlines() if line.strip()), "")
    summary = " ".join(candidate.split())
    if not summary:
        return "unknown error"
    if len(summary) > limit:
        return summary[: limit - len("...")] + "..."
    return summary
