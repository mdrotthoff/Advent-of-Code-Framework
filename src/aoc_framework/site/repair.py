"""Repair ``config.json`` on request (feature 006, FR-007 to FR-010).

:func:`repair_settings` is explicit and owner-invoked: nothing in the framework calls it
(a test guards that). It brings a missing, incomplete, unusable or damaged
``config.json`` to a good state under the shared lock, owner-only and all at once, keeps
a new backup of a whole file that was damaged, and reports key and file names, never a
value. A dry run only reads: it takes no lock and creates nothing.
"""

# Standard libraries
import json
import logging
import os
from collections.abc import Callable, Iterator
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import cast

# Third-party packages
# None
# Local application
from aoc_framework.private_files import (
    PRIVATE_FILE_MODE,
    ensure_private_dir,
    fsync_directory,
    write_private_atomic,
)
from aoc_framework.site import settings
from aoc_framework.site.identity import is_valid_contact
from aoc_framework.users import paths
from aoc_framework.users.store import LOCK_FILENAME, exclusive_lock

logger = logging.getLogger(__name__)

CONFIG_FILENAME = settings.CONFIG_FILENAME
BACKUP_INFIX = ".damaged-"
STAMP_FORMAT = "%Y%m%dT%H%M%SZ"
CREATED = "created"
ADDED = "added"
REPLACED = "replaced"
BACKED_UP = "backed_up"


@dataclass(frozen=True)
class RepairAction:
    """One thing a repair did, or would do in a dry run.

    Attributes:
        kind: ``created``, ``added``, ``replaced`` or ``backed_up``.
        subject: The key name, the settings file name, or the backup file name; never
            a value.
    """

    kind: str
    subject: str


@dataclass(frozen=True)
class RepairReport:
    """What a repair or a dry run found or did.

    Attributes:
        dry_run: Whether nothing was written (the actions are what would be done).
        actions: The actions, in the order they happen; empty for a good file.
    """

    dry_run: bool
    actions: tuple[RepairAction, ...]

    # Properties
    @property
    def changed(self) -> bool:
        """Tell whether the settings file was (or, in a dry run, would be) changed."""
        return bool(self.actions)


@dataclass(frozen=True)
class _Plan:
    """What to do with one reading of ``config.json``."""

    raw: bytes | None  # the bytes read; ``None`` when there is no file
    backup: bool  # the whole file is damaged and must be kept first
    actions: tuple[RepairAction, ...]  # the actions that follow the backup
    text: str | None  # the new contents, or ``None`` when the file is good


def _seconds_ok(value: object) -> bool:
    """Tell whether ``value`` is a usable number of seconds."""
    return settings.is_valid_seconds(value=value)


def _contact_ok(value: object) -> bool:
    """Tell whether ``value`` is a usable contact address (empty means none)."""
    return isinstance(value, str) and is_valid_contact(address=value)


CHECKS: dict[str, Callable[[object], bool]] = {
    "contact_email": _contact_ok,
    "default_wait_limit": _seconds_ok,
    "request_gap": _seconds_ok,
}


def _read(path: Path) -> bytes | None:
    """Return the bytes of ``path``, or ``None`` when it does not exist."""
    try:
        return path.read_bytes()
    except FileNotFoundError:
        return None


def _decode(raw: bytes) -> dict[str, object] | None:
    """Return the JSON object in ``raw``, or ``None`` when it is anything else."""
    try:
        data = json.loads(raw.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError):
        return None
    return cast("dict[str, object]", data) if isinstance(data, dict) else None


def _plan(raw: bytes | None) -> _Plan:
    """Decide what a repair does with the bytes of ``config.json``."""
    defaults = settings.default_values()
    if raw is None:
        text = settings.config_text(data=defaults)
        action = RepairAction(kind=CREATED, subject=CONFIG_FILENAME)
        return _Plan(raw=raw, backup=False, actions=(action,), text=text)
    data = _decode(raw=raw)
    if data is None:
        text = settings.config_text(data=defaults)
        action = RepairAction(kind=REPLACED, subject=CONFIG_FILENAME)
        return _Plan(raw=raw, backup=True, actions=(action,), text=text)
    actions: list[RepairAction] = []
    for key in sorted(CHECKS):
        if key not in data:
            actions.append(RepairAction(kind=ADDED, subject=key))
        elif not CHECKS[key](data[key]):
            actions.append(RepairAction(kind=REPLACED, subject=key))
        else:
            continue
        data[key] = defaults[key]
    text = settings.config_text(data=data) if actions else None
    return _Plan(raw=raw, backup=False, actions=tuple(actions), text=text)


def _backup_names(stamp: str) -> Iterator[str]:
    """Yield the candidate names of a backup: the plain one, then ``-2``, ``-3`` ..."""
    base = f"{CONFIG_FILENAME}{BACKUP_INFIX}{stamp}"
    yield base
    number = 2
    while True:
        yield f"{base}-{number}"
        number += 1


def _stamp() -> str:
    """Return the current UTC time in the form used in backup names."""
    return datetime.now(UTC).strftime(STAMP_FORMAT)


def _free_backup_name(directory: Path) -> str:
    """Return the name a backup would get now, creating nothing (dry run)."""
    return next(
        name
        for name in _backup_names(stamp=_stamp())
        if not os.path.lexists(directory / name)
    )


def _write_backup(directory: Path, content: bytes) -> str:
    """Write ``content`` to a new owner-only backup file and return its name.

    The file is created with ``O_EXCL``, so an existing backup is never overwritten, and
    flushed to disk before the settings file is replaced.

    Raises:
        AssertionError: Never raised: the name generator never ends (A1-P12).
    """
    flags = os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW
    for name in _backup_names(stamp=_stamp()):
        try:
            descriptor = os.open(directory / name, flags, PRIVATE_FILE_MODE)
        except FileExistsError:
            continue  # O_EXCL refused an existing name: try the next one
        with os.fdopen(descriptor, "wb") as handle:
            os.fchmod(handle.fileno(), PRIVATE_FILE_MODE)
            handle.write(content)
            handle.flush()
            os.fsync(handle.fileno())
        fsync_directory(path=directory)
        return name
    raise AssertionError  # pragma: no cover  # the name generator never ends


def _report(plan: _Plan, backup_name: str | None, dry_run: bool) -> RepairReport:
    """Build the report: the backup (if any) first, then the plan's actions."""
    actions = plan.actions
    if backup_name is not None:
        actions = (RepairAction(kind=BACKED_UP, subject=backup_name), *actions)
    return RepairReport(dry_run=dry_run, actions=actions)


def repair_settings(dry_run: bool = False) -> RepairReport:
    """Bring ``config.json`` to a good state; explicit and owner-invoked only.

    A missing file is created with the defaults; a whole file that is damaged (empty,
    not UTF-8, not JSON, not an object) is kept as a new backup next to it and replaced
    by the defaults; in an object, a missing key is added and an unusable value is
    replaced by its default (without a backup). Valid values and unknown keys are kept.
    Backups are never overwritten or deleted by the framework.

    Args:
        dry_run: Only read and report what would be done: no lock, no folder, no lock
            file, no backup, no write, no reload. The report is advisory.

    Returns:
        The actions, by key or file name and never by value; empty when the file is
        good.

    Raises:
        DataFolderNotFoundError: If no data folder can be chosen.
        DataFolderRejectedError: If the chosen folder cannot be used.
        LockTimeoutError: If the shared lock could not be taken in time.
        OSError: If ``config.json`` exists but cannot be read, or a write fails.
    """
    directory = paths.data_dir(repairing=True)
    path = directory / CONFIG_FILENAME
    if dry_run:
        plan = _plan(raw=_read(path=path))
        name = _free_backup_name(directory=directory) if plan.backup else None
        return _report(plan=plan, backup_name=name, dry_run=True)
    ensure_private_dir(path=directory)
    with exclusive_lock(
        path=directory / LOCK_FILENAME, settings=settings.LOCK_SETTINGS
    ):
        plan = _plan(raw=_read(path=path))
        name = None
        if plan.backup and plan.raw is not None:
            name = _write_backup(directory=directory, content=plan.raw)
        if plan.text is not None:
            write_private_atomic(path=path, text=plan.text)
    report = _report(plan=plan, backup_name=name, dry_run=False)
    if report.changed:
        logger.info(
            "repaired %s: %s",
            CONFIG_FILENAME,
            ", ".join(f"{action.kind} {action.subject}" for action in report.actions),
        )
        settings.reload_settings()
    return report
