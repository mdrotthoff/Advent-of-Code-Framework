"""Framework for interacting with the Advent of Code site.

The public names are exported lazily (PEP 562): each is imported from its module on
first access. That keeps ``import framework.site`` free of aocd and of every module
that needs the aocd gateway. The gateway imports only ``framework.site.policy`` (and
through it ``gate``), which import nothing from ``framework.users`` or from the other
site modules at import time (they are imported inside the functions that need them),
so the gateway can install the request policy without an import cycle (research R-08).
"""

import importlib
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from framework.site.errors import (
        InvalidSettingError,
        ProjectIdentityError,
        PuzzleNotUnlockedError,
        SettingsFileDamagedError,
        SiteError,
        SubmissionRejectedError,
        SubmissionRequestError,
        SubmissionTooSoonError,
    )

_EXPORTS: dict[str, str] = {
    "InvalidSettingError": "framework.site.errors",
    "ProjectIdentityError": "framework.site.errors",
    "PuzzleNotUnlockedError": "framework.site.errors",
    "SettingsFileDamagedError": "framework.site.errors",
    "SiteError": "framework.site.errors",
    "SubmissionRejectedError": "framework.site.errors",
    "SubmissionRequestError": "framework.site.errors",
    "SubmissionTooSoonError": "framework.site.errors",
}

__all__ = [
    "InvalidSettingError",
    "ProjectIdentityError",
    "PuzzleNotUnlockedError",
    "SettingsFileDamagedError",
    "SiteError",
    "SubmissionRejectedError",
    "SubmissionRequestError",
    "SubmissionTooSoonError",
]


def __getattr__(name: str) -> object:
    """Import an exported name from its module the first time it is used.

    Args:
        name: The attribute being looked up on the package.

    Returns:
        The exported object.

    Raises:
        AttributeError: If ``name`` is not an exported name.
    """
    module = _EXPORTS.get(name)
    if module is None:
        message = f"module {__name__!r} has no attribute {name!r}"
        raise AttributeError(message)
    value = getattr(importlib.import_module(module), name)
    globals()[name] = value
    return value


def __dir__() -> list[str]:
    """List the exported names together with the module's own attributes."""
    return sorted({*globals(), *_EXPORTS})
