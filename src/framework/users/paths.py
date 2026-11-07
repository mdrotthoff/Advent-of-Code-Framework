"""Locate the runtime data folder and point the upstream aocd library at it.

All runtime data (tokens, cached inputs, answers, account details) lives in the
gitignored ``aoc-data/`` folder at the project root (FR-017). aocd reads its data and
config directories once, at import, and copies one of them by value into two other
modules, so redirecting it means setting the environment variables *and* patching every
module that already holds a copy.
"""

import os
import sys
from pathlib import Path

from framework.users.redaction import attach_to_aocd_loggers

DATA_DIR_NAME = "aoc-data"
PROJECT_MARKER = "pyproject.toml"
PRIVATE_DIR_MODE = 0o700
ENV_DATA_DIR = "AOCD_DIR"
ENV_CONFIG_DIR = "AOCD_CONFIG_DIR"
AOCD_MODULE_CONSTANTS = {
    "aocd.models": ("AOCD_DATA_DIR", "AOCD_CONFIG_DIR"),
    "aocd.cookies": ("AOCD_CONFIG_DIR",),
    "aocd.runner": ("AOCD_CONFIG_DIR",),
}


def find_project_root(*, start: Path) -> Path:
    """Find the nearest directory at or above ``start`` that holds ``pyproject.toml``.

    Args:
        start: The directory (or file) to start searching from.

    Returns:
        The nearest ancestor directory containing ``pyproject.toml``.

    Raises:
        FileNotFoundError: If no ancestor contains ``pyproject.toml``.
    """
    resolved = start.resolve()
    for candidate in (resolved, *resolved.parents):
        if (candidate / PROJECT_MARKER).is_file():
            return candidate
    message = f"No {PROJECT_MARKER} found at or above {start}"
    raise FileNotFoundError(message)


def resolve_data_dir(*, data_dir: Path | None = None) -> Path:
    """Return the runtime data folder.

    Args:
        data_dir: An explicit folder (used by tests); when omitted, the ``aoc-data``
            folder in the project root is used.

    Returns:
        The folder path; it is not created.
    """
    if data_dir is not None:
        return data_dir
    return find_project_root(start=Path(__file__)) / DATA_DIR_NAME


def ensure_private_dir(*, path: Path) -> Path:
    """Create ``path`` owner-only (mode 0700), or tighten it if it is looser.

    Args:
        path: The directory to create or tighten; missing parents are created.

    Returns:
        ``path``, for chaining.
    """
    path.mkdir(mode=PRIVATE_DIR_MODE, parents=True, exist_ok=True)
    path.chmod(PRIVATE_DIR_MODE)
    return path


def _patch_imported_aocd(*, directory: Path) -> None:
    """Point each already-imported aocd module and its user-id memo at ``directory``."""
    for module_name, constants in AOCD_MODULE_CONSTANTS.items():
        module = sys.modules.get(module_name)
        if module is None:
            continue
        for constant in constants:
            setattr(module, constant, directory)
    models = sys.modules.get("aocd.models")
    if models is not None:
        # aocd keeps a class-level token-to-account memo; reset it so the memo file is
        # re-read from the new directory.
        setattr(models.User, "_token2id", None)  # noqa: B010


def configure_aocd(*, data_dir: Path | None = None, create: bool = True) -> Path:
    """Redirect aocd's data and config directories to the runtime data folder.

    Sets ``AOCD_DIR`` and ``AOCD_CONFIG_DIR`` (effective for a later ``import aocd``),
    patches the constants of every aocd module already imported, resets aocd's user-id
    memo, and attaches the token redaction filter to the aocd loggers. Safe to call
    repeatedly.

    Args:
        data_dir: An explicit folder (used by tests); defaults to ``aoc-data`` in the
            project root.
        create: Create the folder owner-only when true. Pass ``False`` to only point
            aocd at it, so merely importing the package creates nothing.

    Returns:
        The configured folder.
    """
    directory = resolve_data_dir(data_dir=data_dir)
    if create:
        ensure_private_dir(path=directory)
    os.environ[ENV_DATA_DIR] = str(directory)
    os.environ[ENV_CONFIG_DIR] = str(directory)
    _patch_imported_aocd(directory=directory)
    attach_to_aocd_loggers()
    return directory


def data_dir() -> Path:
    """Return the currently configured runtime data folder.

    Returns:
        The folder named by ``AOCD_DIR`` when it is set, otherwise the default folder.
    """
    configured = os.environ.get(ENV_DATA_DIR)
    return Path(configured) if configured else resolve_data_dir()
