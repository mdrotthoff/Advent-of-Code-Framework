"""Choose the runtime data folder and point the upstream aocd library at it.

All runtime data (tokens, cached inputs, answers, account details) lives in one private
data folder (FR-017). It is chosen, in this order, by an explicit argument to
:func:`configure_aocd`, by the environment variable ``AOC_FRAMEWORK_DATA_DIR`` (an
absolute path), or, when the source is a checkout, by the ``aoc-data/`` folder beside
the project file; with none of them the operation that needs the folder stops with
:class:`DataFolderNotFoundError` and creates nothing. A raw ``AOCD_DIR`` left by
another aocd installation is never read.

aocd reads its data and config directories once, at import, and copies one of them by
value into two other modules, so redirecting it means setting the environment
variables *and* patching every module that already holds a copy.
"""

# Standard libraries
import contextlib
import json
import os
import stat
import sys
import tomllib
from pathlib import Path

# Third-party packages
# None
# Local application
from aoc_framework import _about
from aoc_framework.private_files import ensure_private_dir, ensure_private_tree
from aoc_framework.users.accounts import FILENAME as ACCOUNTS_FILE
from aoc_framework.users.errors import (
    REJECTION_REASONS,
    DataFolderNotFoundError,
    DataFolderRejectedError,
    UserError,
)
from aoc_framework.users.redaction import attach_to_aocd_loggers
from aoc_framework.users.store_core import ACCOUNTS_FILENAME as LEGACY_ACCOUNTS_FILE
from aoc_framework.users.store_core import LOCK_FILENAME
from aoc_framework.users.store_core import TOKENS_FILENAME as LEGACY_TOKENS_FILE

DATA_DIR_NAME = "aoc-data"
PROJECT_MARKER = "pyproject.toml"
ENV_FRAMEWORK_DATA_DIR = "AOC_FRAMEWORK_DATA_DIR"
ENV_DATA_DIR = "AOCD_DIR"  # set for aocd's sake; never read back
ENV_CONFIG_DIR = "AOCD_CONFIG_DIR"
CONFIG_FILENAME = "config.json"
MEMO_FILENAME = "token2id.json"  # aocd's own token-to-account memo
MARKER_FILES = frozenset(
    {
        ACCOUNTS_FILE,
        CONFIG_FILENAME,
        LEGACY_TOKENS_FILE,
        LEGACY_ACCOUNTS_FILE,
        MEMO_FILENAME,
        LOCK_FILENAME,
    }
)
AOCD_MODULE_CONSTANTS = {
    "aocd.models": ("AOCD_DATA_DIR", "AOCD_CONFIG_DIR"),
    "aocd.cookies": ("AOCD_CONFIG_DIR",),
    "aocd.runner": ("AOCD_CONFIG_DIR",),
}
PACKAGE_DIR = Path(__file__).resolve().parents[1]
CHECKOUT_DEPTH = 3
(
    NOT_ABSOLUTE,
    INSIDE_PACKAGE,
    CANNOT_EXAMINE,
    NOT_A_DIRECTORY,
    NOT_OWNED,
    NOT_WRITABLE,
    NOT_A_DATA_FOLDER,
    DIFFERENT_FOLDER,
) = (reason for reason, _fix in REJECTION_REASONS)

# The explicit folder chosen by configure_aocd(data_dir=...); nothing else sets it.
_CONFIGURED: Path | None = None


def find_checkout_root(start: Path | None = None) -> Path | None:
    """Return the repository root when the source is a checkout, else ``None``.

    The module path must be ``<root>/src/aoc_framework/users/paths.py`` and
    ``<root>/pyproject.toml`` must describe this distribution, so an installed copy, a
    copy dropped into another project, or a virtual environment never finds a foreign
    project file. An unreadable or unparsable project file means "not a checkout".

    Args:
        start: The module path to examine (symlinks are resolved); this file when
            omitted.

    Returns:
        The root, or ``None``.
    """
    module = (start if start is not None else Path(__file__)).resolve()
    if len(module.parents) <= CHECKOUT_DEPTH:
        return None
    if module.parents[1].name != "aoc_framework" or module.parents[2].name != "src":
        return None
    root = module.parents[3]
    try:
        text = (root / PROJECT_MARKER).read_text(encoding="utf-8")
        project = tomllib.loads(text).get("project")
    except (OSError, UnicodeDecodeError, tomllib.TOMLDecodeError):
        return None
    if isinstance(project, dict) and project.get("name") == _about.NAME:
        return root
    return None


def _reject(source: str, value: str, reason: str) -> DataFolderRejectedError:
    """Build the refusal for ``value`` chosen through ``source``."""
    return DataFolderRejectedError(source=source, folder=value, reason=reason)


def _absolute(value: str, source: str) -> Path:
    """Return ``value`` as a resolved absolute path, or refuse it.

    Raises:
        DataFolderRejectedError: If ``value`` is empty, relative or unresolvable.
    """
    text = value.strip() if source == ENV_FRAMEWORK_DATA_DIR else value
    if not text or not Path(text).is_absolute():
        raise _reject(source=source, value=value, reason=NOT_ABSOLUTE)
    try:
        return Path(text).resolve()
    except (OSError, ValueError, RuntimeError) as error:
        reason = f"{CANNOT_EXAMINE} ({type(error).__name__})"
        raise _reject(source=source, value=value, reason=reason) from error


def _is_data_folder(folder: Path, repairing: bool = False) -> bool:
    """Tell whether ``folder`` is empty or holds only trustworthy framework files.

    A data folder holds at least one of the files the framework itself writes; each
    such file must be a regular file owned by the user (never a symlink), and
    ``config.json`` must be a JSON object, unless the folder is chosen for a repair
    (``repairing``), which is exactly for a ``config.json`` that is not. No token field
    is ever read.
    """
    names = os.listdir(folder)  # noqa: PTH208  # a name list is all that is needed
    if not names:
        return True
    markers = [name for name in names if name in MARKER_FILES]
    for name in markers:
        info = (folder / name).lstat()
        if not stat.S_ISREG(info.st_mode) or info.st_uid != os.getuid():
            return False
        if (
            name == CONFIG_FILENAME
            and not repairing
            and not _is_json_object(path=folder / name)
        ):
            return False
    return bool(markers)


def _is_json_object(path: Path) -> bool:
    """Tell whether ``path`` holds a JSON object."""
    try:
        return isinstance(json.loads(path.read_text(encoding="utf-8")), dict)
    except (OSError, UnicodeDecodeError, ValueError):
        return False


def _check_folder(
    folder: Path, source: str, value: str, repairing: bool = False
) -> None:
    """Refuse a chosen folder that cannot be used; create and change nothing.

    Raises:
        DataFolderRejectedError: If the folder cannot be used; the reason says why.
    """
    if folder == PACKAGE_DIR or PACKAGE_DIR in folder.parents:
        raise _reject(source=source, value=value, reason=INSIDE_PACKAGE)
    try:
        info = folder.stat()
    except FileNotFoundError:
        return  # a missing folder is created owner-only when it is first needed
    except (OSError, ValueError) as error:
        reason = f"{CANNOT_EXAMINE} ({error.__class__.__name__})"
        raise _reject(source=source, value=value, reason=reason) from error
    if not stat.S_ISDIR(info.st_mode):
        raise _reject(source=source, value=value, reason=NOT_A_DIRECTORY)
    if info.st_uid != os.getuid():
        raise _reject(source=source, value=value, reason=NOT_OWNED)
    if not os.access(folder, os.W_OK | os.X_OK):
        raise _reject(source=source, value=value, reason=NOT_WRITABLE)
    try:
        usable = _is_data_folder(folder=folder, repairing=repairing)
    except OSError as error:
        reason = f"{CANNOT_EXAMINE} ({error.__class__.__name__})"
        raise _reject(source=source, value=value, reason=reason) from error
    if not usable:
        raise _reject(source=source, value=value, reason=NOT_A_DATA_FOLDER)


def _chosen(value: str, source: str, repairing: bool = False) -> Path:
    """Return the folder named by an argument or the variable, after the checks."""
    folder = _absolute(value=value, source=source)
    _check_folder(folder=folder, source=source, value=value, repairing=repairing)
    return folder


def resolve_data_dir(data_dir: Path | None = None, repairing: bool = False) -> Path:
    """Return the runtime data folder; nothing is created.

    Args:
        data_dir: An explicit folder; when omitted, the variable
            ``AOC_FRAMEWORK_DATA_DIR`` (an absolute path; an empty value is ignored),
            then the ``aoc-data`` folder of a checkout. The record of an earlier
            :func:`configure_aocd` is not consulted (see :func:`data_dir`).
        repairing: Choose the folder for ``repair_settings``: the check that
            ``config.json`` is a JSON object is skipped, every other check stays.

    Returns:
        The folder path.

    Raises:
        DataFolderRejectedError: If the argument or the variable cannot be used.
        DataFolderNotFoundError: If no folder can be chosen.
    """
    if data_dir is not None:
        return _chosen(value=str(data_dir), source="argument", repairing=repairing)
    variable = os.environ.get(ENV_FRAMEWORK_DATA_DIR, "")
    if variable.strip():
        return _chosen(
            value=variable, source=ENV_FRAMEWORK_DATA_DIR, repairing=repairing
        )
    root = find_checkout_root()
    if root is not None:
        return root / DATA_DIR_NAME
    raise DataFolderNotFoundError


def _align_aocd(directory: Path) -> None:
    """Point the imported aocd modules at ``directory``, changing only what differs.

    aocd keeps a class-level token-to-account memo; it is reset only when a constant
    changes, so the memo that a caller already primed is not thrown away.
    """
    changed = False
    for module_name, constants in AOCD_MODULE_CONSTANTS.items():
        module = sys.modules.get(module_name)
        if module is None:
            continue
        for constant in constants:
            if getattr(module, constant, None) != directory:
                setattr(module, constant, directory)
                changed = True
    models = sys.modules.get("aocd.models")
    if changed and models is not None:
        # By name: the memo is a private name of aocd; None makes aocd load it again.
        setattr(models.User, "_token2id", None)  # noqa: B010  # private aocd name


def _point_aocd_at(directory: Path) -> None:
    """Set aocd's environment variables, align imported modules, filter its logs."""
    os.environ[ENV_DATA_DIR] = str(directory)
    os.environ[ENV_CONFIG_DIR] = str(directory)
    _align_aocd(directory=directory)
    attach_to_aocd_loggers()


def _nearest_existing(path: Path) -> Path:
    """Return ``path`` or its nearest ancestor that exists."""
    return next(candidate for candidate in (path, *path.parents) if candidate.exists())


def _create_private(directory: Path, source: str, value: str) -> None:
    """Create ``directory`` owner-only (or tighten an existing one) and verify it.

    Missing parents are made owner-only too; the leaf is created with ``mkdir`` that
    must not already exist, then opened without following links and checked to be a
    real directory owned by the user, so a folder planted in between is refused.

    Raises:
        DataFolderRejectedError: If the leaf is not a real directory or is not yours.
    """
    if directory.exists():
        ensure_private_dir(path=directory)
        return
    ensure_private_tree(
        root=_nearest_existing(path=directory.parent), path=directory.parent
    )
    # A folder that appeared meanwhile is verified just below like our own.
    with contextlib.suppress(FileExistsError):
        directory.mkdir(mode=0o700)
    try:
        descriptor = os.open(directory, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
    except OSError as error:
        reason = f"{NOT_A_DIRECTORY} ({error.__class__.__name__})"
        raise _reject(source=source, value=value, reason=reason) from error
    try:
        if os.fstat(descriptor).st_uid != os.getuid():
            raise _reject(source=source, value=value, reason=NOT_OWNED)
    finally:
        os.close(descriptor)
    ensure_private_dir(path=directory)


def configure_aocd(data_dir: Path | None = None, create: bool = True) -> Path:
    """Choose the runtime data folder and redirect aocd to it.

    Sets ``AOCD_DIR`` and ``AOCD_CONFIG_DIR`` (effective for a later ``import aocd``),
    patches the constants of every aocd module already imported, and attaches the
    token redaction filter to the aocd loggers. An explicit ``data_dir`` is recorded;
    configure it before the first use, because objects built earlier keep the folder
    they were built with. The same folder again is harmless.

    Args:
        data_dir: An explicit absolute folder; without one, the record, then the
            variable, then the checkout default.
        create: Create a missing folder owner-only when true. Pass ``False`` to only
            point aocd at it.

    Returns:
        The configured folder.

    Raises:
        DataFolderRejectedError: If the folder cannot be used, or a different folder
            was already configured.
        DataFolderNotFoundError: If no folder can be chosen.
    """
    global _CONFIGURED  # noqa: PLW0603  # the one process-wide record
    if data_dir is not None:
        directory = _chosen(value=str(data_dir), source="argument")
        if _CONFIGURED is not None and not _same_folder(
            first=_CONFIGURED, second=directory
        ):
            raise _reject(
                source="argument", value=str(data_dir), reason=DIFFERENT_FOLDER
            )
        _CONFIGURED = directory
    else:
        directory = _CONFIGURED if _CONFIGURED is not None else resolve_data_dir()
    if create:
        _create_private(directory=directory, source="argument", value=str(directory))
    _point_aocd_at(directory=directory)
    return directory


def _same_folder(first: Path, second: Path) -> bool:
    """Tell whether two paths name the same folder."""
    if first == second:
        return True
    try:
        return first.samefile(second)
    except OSError:
        return False


def _configure_if_chosen() -> None:
    """Point aocd at the folder that is already determined, quietly (import time).

    Runs the same resolution and checks as :func:`resolve_data_dir`; when no folder is
    chosen or one is refused, nothing is changed: no environment variable, no aocd
    constant, no record, no folder. Never raises.
    """
    try:
        directory = _CONFIGURED if _CONFIGURED is not None else resolve_data_dir()
    except UserError:
        return  # no folder chosen, or one refused: change nothing (never raises)
    _point_aocd_at(directory=directory)


def data_dir(repairing: bool = False) -> Path:
    """Return the runtime data folder and make sure aocd points at it.

    Args:
        repairing: Choose the folder for ``repair_settings`` (see
            :func:`resolve_data_dir`).

    Returns:
        The explicit folder of :func:`configure_aocd` when one was configured,
        otherwise the choice of :func:`resolve_data_dir`, made again on every call;
        a raw ``AOCD_DIR`` is ignored.

    Raises:
        DataFolderRejectedError: If the variable names a folder that cannot be used.
        DataFolderNotFoundError: If no folder can be chosen.
    """
    directory = (
        _CONFIGURED
        if _CONFIGURED is not None
        else resolve_data_dir(repairing=repairing)
    )
    _align_aocd(directory=directory)
    return directory
