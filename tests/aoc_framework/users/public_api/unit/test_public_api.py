"""Unit tests: the parameter order of the public API of ``aoc_framework.users``.

Every exported function, constructor and public method has its ordered parameter
names pinned by a table (FR-002); changing an order is a deliberate edit of it.
The other tests keep the rules of the public API: no implicit default user, the
errors are exported, and the functions that create unverified entries stay internal.
"""

from __future__ import annotations

# Standard libraries
import inspect
from typing import TYPE_CHECKING

# Third-party packages
import pytest

# Local application
from aoc_framework import users
from aoc_framework.users import errors

if TYPE_CHECKING:
    from types import ModuleType

PACKAGE = "users"
MINIMUM_ENTRIES = 40

EXPECTED_SIGNATURES: dict[str, tuple[str, ...]] = {
    "aoc_framework.users.acquire.refresh_token": (
        "name",
        "allow_owner_change",
        "login_timeout",
        "poll_interval",
        "driver_factory",
        "sleep",
        "owner_of",
    ),
    "aoc_framework.users.acquire.sign_in": (
        "login_timeout",
        "poll_interval",
        "driver_factory",
        "sleep",
        "owner_of",
    ),
    "aoc_framework.users.errors.AccountAlreadyRegisteredError": ("name", "existing"),
    "aoc_framework.users.errors.AccountMismatchError": ("name", "recorded", "found"),
    "aoc_framework.users.errors.AccountNotRecordedError": ("name",),
    "aoc_framework.users.errors.BrowserClosedError": ("name",),
    "aoc_framework.users.errors.BrowserStartError": ("detail",),
    "aoc_framework.users.errors.DamagedTokenFileError": ("path",),
    "aoc_framework.users.errors.DataFolderNotFoundError": (),
    "aoc_framework.users.errors.DataFolderRejectedError": (
        "source",
        "folder",
        "reason",
    ),
    "aoc_framework.users.errors.DuplicateTokenError": ("name", "other"),
    "aoc_framework.users.errors.ExpiredTokenError": ("name", "token"),
    "aoc_framework.users.errors.InvalidUserNameError": ("name", "reason"),
    "aoc_framework.users.errors.LockTimeoutError": ("path", "seconds"),
    "aoc_framework.users.errors.LoginTimeoutError": ("name", "seconds"),
    "aoc_framework.users.errors.MissingTokenError": ("name",),
    "aoc_framework.users.errors.NameInUseError": ("name",),
    "aoc_framework.users.errors.NameNotDerivableError": ("provider",),
    "aoc_framework.users.errors.NeedsSignInError": ("name",),
    "aoc_framework.users.errors.NoDisplayError": ("operation",),
    "aoc_framework.users.errors.NoTokenEnteredError": (),
    "aoc_framework.users.errors.NotInteractiveError": ("operation",),
    "aoc_framework.users.errors.UnknownUserError": ("name", "known"),
    "aoc_framework.users.errors.UserError": ("message", "details"),
    "aoc_framework.users.errors.UserExistsError": ("name",),
    "aoc_framework.users.errors.VerificationUnavailableError": ("name",),
    "aoc_framework.users.manual.enter_token": ("prompt", "owner_of"),
    "aoc_framework.users.models.AccountDetails": (
        "provider",
        "account_name",
        "account_id",
    ),
    "aoc_framework.users.models.AccountDetails.describe": (),
    "aoc_framework.users.models.AccountDetails.from_record": ("record",),
    "aoc_framework.users.models.AccountDetails.parse": ("owner",),
    "aoc_framework.users.models.AccountDetails.to_record": (),
    "aoc_framework.users.models.AocUser": ("name", "token", "accounts", "owner_of"),
    "aoc_framework.users.models.AocUser.expired_error": (),
    "aoc_framework.users.models.AocUser.puzzle": ("year", "day"),
    "aoc_framework.users.naming.derive_name": ("details", "taken"),
    "aoc_framework.users.paths.configure_aocd": ("data_dir", "create"),
    "aoc_framework.users.plain_browser.plain_firefox_factory": (
        "firefox",
        "profile_parent",
        "grace_seconds",
        "terminate_wait_seconds",
        "popen",
        "sleep",
        "which",
        "monotonic",
        "start_failure_seconds",
    ),
    "aoc_framework.users.registration.AlignResult": ("old", "new", "changed"),
    "aoc_framework.users.registration.Registration": ("name", "account", "outcome"),
    "aoc_framework.users.registry.UserSummary": (
        "name",
        "account",
        "needs_sign_in",
        "matches_account",
    ),
    "aoc_framework.users.registry.align_user_name": ("name",),
    "aoc_framework.users.registry.check_token": (
        "name",
        "owner_of",
        "allow_owner_change",
    ),
    "aoc_framework.users.registry.get_user": ("name", "owner_of"),
    "aoc_framework.users.registry.guard_dead_token": ("user",),
    "aoc_framework.users.registry.list_users": (),
    "aoc_framework.users.registry.remove_user": ("name", "purge_data"),
}
FUNCTIONS = sorted(
    name for name in users.__all__ if inspect.isfunction(getattr(users, name))
)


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


def signature_of(function_name: str) -> inspect.Signature:
    """Return a public function's signature."""
    return inspect.signature(getattr(users, function_name))


@pytest.mark.unit
@pytest.mark.parametrize("function_name", FUNCTIONS)
def test_no_public_function_has_an_implicit_default_user(function_name: str) -> None:
    """Show that no public function has an implicit default user."""
    # Arrange
    parameters = signature_of(function_name).parameters

    # Act / Assert
    for required in ("name", "user"):
        if required in parameters:
            assert parameters[required].default is inspect.Parameter.empty


@pytest.mark.unit
def test_every_user_error_is_exported() -> None:
    """Show that every user error is exported."""
    # Act
    declared = {
        name
        for name, value in vars(errors).items()
        if inspect.isclass(value) and issubclass(value, errors.UserError)
    }

    # Assert
    assert declared <= set(users.__all__)
    assert all(getattr(users, name) is getattr(errors, name) for name in declared)


@pytest.mark.unit
def test_all_names_resolve_and_the_expected_types_are_exported() -> None:
    """Show that all names resolve and the expected types are exported."""
    # Act / Assert
    assert all(hasattr(users, name) for name in users.__all__)
    assert {"AocUser", "AccountDetails", "UserSummary"} <= set(users.__all__)
    assert set(FUNCTIONS) <= set(users.__all__)


@pytest.mark.unit
@pytest.mark.parametrize("name", ["add_user", "replace_token"])
def test_the_functions_that_create_unverified_entries_are_not_public(name: str) -> None:
    """Show that the functions that create unverified entries are not public."""
    # Act / Assert
    assert not hasattr(users, name)
    assert name not in users.__all__


@pytest.mark.unit
@pytest.mark.parametrize("name", ["add_user", "replace_token"])
def test_they_stay_internal_functions_of_the_registry(name: str) -> None:
    """Show that they stay internal functions of the registry."""
    # Arrange
    from aoc_framework.users import registry  # noqa: PLC0415  # the module under check

    # Act
    function = getattr(registry, name)

    # Assert
    assert inspect.isfunction(function)
    assert "internal" in (function.__doc__ or "").lower()


@pytest.mark.unit
def test_every_public_function_is_covered_by_the_parameter_table() -> None:
    """Show that every public function is covered by the parameter table."""
    # Act
    public_functions = {
        name for name in users.__all__ if inspect.isfunction(getattr(users, name))
    }

    # Assert
    assert public_functions == set(FUNCTIONS)
