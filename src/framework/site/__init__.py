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
    from framework.site.gate import RequestGate
    from framework.site.settings import (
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
    from framework.site.submission import SubmitKind, SubmitResult
    from framework.site.unlock import (
        is_unlocked,
        opening_moment,
        require_unlocked,
        time_until_unlock,
    )

_EXPORTS: dict[str, str] = {
    "SubmitKind": "framework.site.submission",
    "SubmitResult": "framework.site.submission",
    "is_unlocked": "framework.site.unlock",
    "opening_moment": "framework.site.unlock",
    "require_unlocked": "framework.site.unlock",
    "time_until_unlock": "framework.site.unlock",
    "RequestGate": "framework.site.gate",
    "InvalidSettingError": "framework.site.errors",
    "ProjectIdentityError": "framework.site.errors",
    "PuzzleNotUnlockedError": "framework.site.errors",
    "SettingsFileDamagedError": "framework.site.errors",
    "SiteError": "framework.site.errors",
    "SubmissionRejectedError": "framework.site.errors",
    "SubmissionRequestError": "framework.site.errors",
    "SubmissionTooSoonError": "framework.site.errors",
    "SiteSettings": "framework.site.settings",
    "clear_wait_limit": "framework.site.settings",
    "current_settings": "framework.site.settings",
    "reload_settings": "framework.site.settings",
    "set_contact_email": "framework.site.settings",
    "set_default_wait_limit": "framework.site.settings",
    "set_request_gap": "framework.site.settings",
    "set_wait_limit": "framework.site.settings",
    "wait_limit_for": "framework.site.settings",
}

__all__ = [
    "InvalidSettingError",
    "ProjectIdentityError",
    "PuzzleNotUnlockedError",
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
