"""Framework for interacting with the Advent of Code site.

The public names are exported lazily (PEP 562): each is imported from its module on
first access. That keeps ``import aoc_framework.site`` free of aocd and of every module
that needs the aocd gateway. The gateway imports only ``aoc_framework.site.policy``
(and through it ``gate``), which import nothing from ``aoc_framework.users`` or from
the other site modules at import time (they are imported inside the functions that
need them), so the gateway can install the request policy without an import cycle
(research R-08).
"""

from __future__ import annotations

# Standard libraries
import importlib
from typing import TYPE_CHECKING

# Third-party packages
# None

# Local application
# None

if TYPE_CHECKING:
    from aoc_framework.site.errors import (
        InvalidSettingError,
        ProjectIdentityError,
        PuzzleNotUnlockedError,
        SettingsFileDamagedError,
        SiteError,
        SubmissionRejectedError,
        SubmissionRequestError,
        SubmissionTooSoonError,
    )
    from aoc_framework.site.gate import RequestGate
    from aoc_framework.site.repair import RepairAction, RepairReport, repair_settings
    from aoc_framework.site.settings import (
        SiteSettings,
        clear_wait_limit,
        current_settings,
        reload_settings,
        set_contact_email,
        set_default_wait_limit,
        set_request_gap,
        set_wait_limit,
        wait_limit_for,
    )
    from aoc_framework.site.submission import SubmitKind, SubmitResult
    from aoc_framework.site.unlock import (
        is_unlocked,
        opening_moment,
        require_unlocked,
        time_until_unlock,
    )

_EXPORTS: dict[str, str] = {
    "SubmitKind": "aoc_framework.site.submission",
    "SubmitResult": "aoc_framework.site.submission",
    "is_unlocked": "aoc_framework.site.unlock",
    "opening_moment": "aoc_framework.site.unlock",
    "require_unlocked": "aoc_framework.site.unlock",
    "time_until_unlock": "aoc_framework.site.unlock",
    "RequestGate": "aoc_framework.site.gate",
    "RepairAction": "aoc_framework.site.repair",
    "RepairReport": "aoc_framework.site.repair",
    "repair_settings": "aoc_framework.site.repair",
    "InvalidSettingError": "aoc_framework.site.errors",
    "ProjectIdentityError": "aoc_framework.site.errors",
    "PuzzleNotUnlockedError": "aoc_framework.site.errors",
    "SettingsFileDamagedError": "aoc_framework.site.errors",
    "SiteError": "aoc_framework.site.errors",
    "SubmissionRejectedError": "aoc_framework.site.errors",
    "SubmissionRequestError": "aoc_framework.site.errors",
    "SubmissionTooSoonError": "aoc_framework.site.errors",
    "SiteSettings": "aoc_framework.site.settings",
    "clear_wait_limit": "aoc_framework.site.settings",
    "current_settings": "aoc_framework.site.settings",
    "reload_settings": "aoc_framework.site.settings",
    "set_contact_email": "aoc_framework.site.settings",
    "set_default_wait_limit": "aoc_framework.site.settings",
    "set_request_gap": "aoc_framework.site.settings",
    "set_wait_limit": "aoc_framework.site.settings",
    "wait_limit_for": "aoc_framework.site.settings",
}

__all__ = [
    "InvalidSettingError",
    "ProjectIdentityError",
    "PuzzleNotUnlockedError",
    "RepairAction",
    "RepairReport",
    "RequestGate",
    "SettingsFileDamagedError",
    "SiteError",
    "SiteSettings",
    "SubmissionRejectedError",
    "SubmissionRequestError",
    "SubmissionTooSoonError",
    "SubmitKind",
    "SubmitResult",
    "clear_wait_limit",
    "current_settings",
    "is_unlocked",
    "opening_moment",
    "reload_settings",
    "repair_settings",
    "require_unlocked",
    "set_contact_email",
    "set_default_wait_limit",
    "set_request_gap",
    "set_wait_limit",
    "time_until_unlock",
    "wait_limit_for",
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
