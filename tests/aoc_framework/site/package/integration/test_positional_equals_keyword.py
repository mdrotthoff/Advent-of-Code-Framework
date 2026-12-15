"""Integration tests: positional calls give the keyword result, ``aoc_framework.site``.

Every exported function and constructor with parameters is called once by keyword and
once by position in the documented order, each time from a fresh data folder, and the
two results must be equal (FR-002, SC-001). The positional call is made through an
alias, the documented form, so the call-site guard stays green.
"""

from __future__ import annotations

# Standard libraries
import datetime as dt
from typing import TYPE_CHECKING, Any

# Third-party packages
import pytest

# Local application
from aoc_framework.site import (
    InvalidSettingError,
    ProjectIdentityError,
    PuzzleNotUnlockedError,
    RepairAction,
    RepairReport,
    RequestGate,
    SettingsFileDamagedError,
    SiteError,
    SiteSettings,
    SubmissionRejectedError,
    SubmissionRequestError,
    SubmissionTooSoonError,
    SubmitKind,
    SubmitResult,
    clear_wait_limit,
    current_settings,
    is_unlocked,
    opening_moment,
    repair_settings,
    require_unlocked,
    set_contact_email,
    set_default_wait_limit,
    set_request_gap,
    set_wait_limit,
    time_until_unlock,
    wait_limit_for,
)
from aoc_framework.site.settings import reset_settings_cache
from aoc_framework.users.store import TokenStore

if TYPE_CHECKING:
    from collections.abc import Callable
    from pathlib import Path
    from types import ModuleType

PACKAGE = "site"
NOW = dt.datetime(2025, 12, 1, 12, 0, tzinfo=dt.UTC)

type Call = Callable[..., Any]
type Recipe = Callable[[Call], object]


def key_of(item: object) -> str:
    """Return the table key of a function or a class."""
    return f"{item.__module__}.{item.__qualname__}"  # type: ignore[attr-defined]  # functions and classes have these names


def constructing(cls: type, **kwargs: object) -> Recipe:
    """Return a recipe that builds ``cls`` from ``kwargs``."""

    def recipe(call: Call) -> object:
        return call(cls, **kwargs)

    return recipe


def calling(function: Callable[..., object], **kwargs: object) -> Recipe:
    """Return a recipe that calls ``function`` and returns what it returned."""

    def recipe(call: Call) -> object:
        return call(function, **kwargs)

    return recipe


def changing(
    function: Callable[..., object], observe: Callable[[], object], **kwargs: object
) -> Recipe:
    """Return a recipe that calls ``function`` and returns what ``observe`` sees."""

    def recipe(call: Call) -> object:
        call(function, **kwargs)
        return observe()

    return recipe


def build_recipes(
    *, folder: Path, write_account: Callable[..., Path]
) -> dict[str, Recipe]:
    """Return the recipe of every exported callable with parameters."""

    def account_state() -> tuple[object, ...]:
        TokenStore(directory=folder).add(name="alice")
        write_account(folder, "alice", "111", wait_limit=50)
        return ()

    def with_account(recipe: Recipe) -> Recipe:
        def prepared(call: Call) -> object:
            account_state()
            return recipe(call)

        return prepared

    def gate(call: Call) -> object:
        built = call(
            RequestGate, gap_provider=lambda: 0.0, clock=lambda: 0.0, sleeper=print
        )
        built.wait()
        return type(built).__name__

    return {
        key_of(InvalidSettingError): constructing(
            InvalidSettingError, setting="request_gap", value=-1
        ),
        key_of(ProjectIdentityError): constructing(
            ProjectIdentityError, source="aoc_framework._about", reason="bad name"
        ),
        key_of(PuzzleNotUnlockedError): constructing(
            PuzzleNotUnlockedError, year=2025, day=1, remaining=dt.timedelta(hours=3)
        ),
        key_of(SettingsFileDamagedError): constructing(
            SettingsFileDamagedError, path="config.json"
        ),
        key_of(SiteError): constructing(
            SiteError, message="something went wrong", details={"key": "value"}
        ),
        key_of(SubmissionRejectedError): constructing(
            SubmissionRejectedError, reason="not an answer"
        ),
        key_of(SubmissionRequestError): constructing(
            SubmissionRequestError, status=500, reason="server error"
        ),
        key_of(SubmissionTooSoonError): constructing(
            SubmissionTooSoonError, remaining=300, limit=120
        ),
        key_of(RepairAction): constructing(
            RepairAction, kind="added", subject="request_gap"
        ),
        key_of(RepairReport): constructing(RepairReport, dry_run=True, actions=()),
        key_of(repair_settings): calling(repair_settings, dry_run=False),
        key_of(RequestGate): gate,
        key_of(SiteSettings): constructing(
            SiteSettings,
            request_gap=2.0,
            default_wait_limit=120.0,
            contact_email="me@example.org",
        ),
        key_of(SubmitResult): constructing(
            SubmitResult,
            kind=SubmitKind.CORRECT,
            part="a",
            message="That's the right answer!",
            previous=None,
            second_star=None,
            stars_missing=None,
        ),
        key_of(set_request_gap): changing(
            set_request_gap, current_settings, seconds=3.5
        ),
        key_of(set_default_wait_limit): changing(
            set_default_wait_limit, current_settings, seconds=45
        ),
        key_of(set_contact_email): changing(
            set_contact_email, current_settings, address="me@example.org"
        ),
        key_of(set_wait_limit): with_account(
            changing(
                set_wait_limit,
                lambda: wait_limit_for(name="alice"),
                name="alice",
                seconds=75,
            )
        ),
        key_of(clear_wait_limit): with_account(
            changing(
                clear_wait_limit, lambda: wait_limit_for(name="alice"), name="alice"
            )
        ),
        key_of(wait_limit_for): with_account(calling(wait_limit_for, name="alice")),
        key_of(opening_moment): calling(opening_moment, year=2025, day=1),
        key_of(time_until_unlock): calling(
            time_until_unlock, year=2025, day=2, now=NOW
        ),
        key_of(is_unlocked): calling(is_unlocked, year=2025, day=2, now=NOW),
        key_of(require_unlocked): calling(require_unlocked, year=2025, day=1, now=NOW),
    }


@pytest.mark.integration
def test_every_site_callable_gives_the_same_result_by_position(
    surface: ModuleType, configured_data_dir: Path, write_account: Callable[..., Path]
) -> None:
    """Show that every site callable gives the same result by position."""
    # Arrange
    entries = {entry.key: entry for entry in surface.public_entries(package=PACKAGE)}
    folder = configured_data_dir
    recipes = build_recipes(folder=folder, write_account=write_account)

    # Act / Assert
    needed = {key for key, entry in entries.items() if entry.parameters}
    assert needed - set(recipes) == set(), "a public callable has no recipe"
    assert set(recipes) - needed == set(), "a recipe has no public callable"

    for key, recipe in sorted(recipes.items()):
        results = []
        for style in ("keyword", "positional"):
            surface.clear_folder(folder=folder)
            reset_settings_cache()
            results.append(surface.normalise(value=recipe(surface.caller(style=style))))
        assert results[0] == results[1], f"{key}: {results}"
