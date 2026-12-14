"""Unit tests: the parameter order of the public API of ``aoc_framework.site``.

Every exported function, constructor and public method has its ordered parameter
names pinned by a table (FR-002); changing an order is a deliberate edit of it.
"""

from __future__ import annotations

# Standard libraries
import inspect
from typing import TYPE_CHECKING

# Third-party packages
import pytest

# Local application
# None

if TYPE_CHECKING:
    from types import ModuleType

PACKAGE = "site"
MINIMUM_ENTRIES = 23

EXPECTED_SIGNATURES: dict[str, tuple[str, ...]] = {
    "aoc_framework.site.errors.InvalidSettingError": ("setting", "value"),
    "aoc_framework.site.errors.ProjectIdentityError": ("source", "reason"),
    "aoc_framework.site.errors.PuzzleNotUnlockedError": ("year", "day", "remaining"),
    "aoc_framework.site.errors.SettingsFileDamagedError": ("path",),
    "aoc_framework.site.errors.SiteError": ("message", "details"),
    "aoc_framework.site.errors.SubmissionRejectedError": ("reason",),
    "aoc_framework.site.errors.SubmissionRequestError": ("status", "reason"),
    "aoc_framework.site.errors.SubmissionTooSoonError": ("remaining", "limit"),
    "aoc_framework.site.gate.RequestGate": ("gap_provider", "clock", "sleeper"),
    "aoc_framework.site.gate.RequestGate.wait": (),
    "aoc_framework.site.repair.RepairAction": ("kind", "subject"),
    "aoc_framework.site.repair.RepairReport": ("dry_run", "actions"),
    "aoc_framework.site.repair.repair_settings": ("dry_run",),
    "aoc_framework.site.settings.SiteSettings": (
        "request_gap",
        "default_wait_limit",
        "contact_email",
    ),
    "aoc_framework.site.settings.clear_wait_limit": ("name",),
    "aoc_framework.site.settings.current_settings": (),
    "aoc_framework.site.settings.reload_settings": (),
    "aoc_framework.site.settings.set_contact_email": ("address",),
    "aoc_framework.site.settings.set_default_wait_limit": ("seconds",),
    "aoc_framework.site.settings.set_request_gap": ("seconds",),
    "aoc_framework.site.settings.set_wait_limit": ("name", "seconds"),
    "aoc_framework.site.settings.wait_limit_for": ("name",),
    "aoc_framework.site.submission.SubmitResult": (
        "kind",
        "part",
        "message",
        "previous",
        "second_star",
        "stars_missing",
    ),
    "aoc_framework.site.unlock.is_unlocked": ("year", "day", "now"),
    "aoc_framework.site.unlock.opening_moment": ("year", "day"),
    "aoc_framework.site.unlock.require_unlocked": ("year", "day", "now"),
    "aoc_framework.site.unlock.time_until_unlock": ("year", "day", "now"),
}


@pytest.mark.unit
def test_every_public_callable_has_its_parameters_pinned(surface: ModuleType) -> None:
    """Show that every public callable has its parameters pinned."""
    # Act
    entries = surface.public_entries(package=PACKAGE)

    # Assert
    assert surface.compare_tables(expected=EXPECTED_SIGNATURES, entries=entries) == []
    assert len(entries) >= MINIMUM_ENTRIES


@pytest.mark.unit
def test_no_public_callable_has_a_keyword_only_parameter(surface: ModuleType) -> None:
    """Show that no public callable has a keyword only parameter."""
    # Act / Assert
    for entry in surface.public_entries(package=PACKAGE):
        signature = surface.signature_of(target=entry.target)
        kinds = {parameter.kind for parameter in signature.parameters.values()}
        assert inspect.Parameter.KEYWORD_ONLY not in kinds, entry.key


@pytest.mark.unit
def test_the_docstring_lists_the_parameters_in_signature_order(
    surface: ModuleType,
) -> None:
    """Show that the docstring lists the parameters in signature order."""
    # Act
    problems = [
        problem
        for entry in surface.public_entries(package=PACKAGE)
        if (problem := surface.order_problem(entry=entry)) is not None
    ]

    # Assert
    assert problems == []


@pytest.mark.unit
@pytest.mark.parametrize(
    ("change", "message"),
    [
        ("reorder", "expected"),
        ("rename", "expected"),
        ("drop", "no entry in the table"),
        ("stale", "stale table entry"),
    ],
)
def test_a_changed_table_is_reported_naming_the_key(
    surface: ModuleType, change: str, message: str
) -> None:
    """Show that a changed table is reported naming the key."""
    # Arrange
    entries = surface.public_entries(package=PACKAGE)
    changed = dict(EXPECTED_SIGNATURES)
    key = next(entry.key for entry in entries if len(entry.parameters) >= 2)
    if change == "reorder":
        changed[key] = tuple(reversed(changed[key]))
    elif change == "rename":
        changed[key] = ("renamed", *changed[key][1:])
    elif change == "drop":
        del changed[key]
    else:
        changed["aoc_framework.gone.removed"] = ("a",)
        key = "aoc_framework.gone.removed"

    # Act
    problems = surface.compare_tables(expected=changed, entries=entries)

    # Assert
    assert len(problems) == 1
    assert problems[0].startswith(key)
    assert message in problems[0]
