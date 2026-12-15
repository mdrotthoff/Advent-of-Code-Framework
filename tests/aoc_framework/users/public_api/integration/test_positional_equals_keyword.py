"""Integration tests: positional calls give the keyword result, ``aoc_framework.users``.

Every exported function, constructor and public method with parameters is called once
by keyword and once by position in the documented order, each time from a fresh data
folder, and the two results must be equal (FR-002, SC-001). The positional call is made
through an alias, the documented form, so the call-site guard stays green. The browser,
the prompt, the owner lookup and the clock are the fakes of the users tests.
"""

from __future__ import annotations

# Standard libraries
from types import SimpleNamespace
from typing import TYPE_CHECKING, Any

# Third-party packages
import pytest

# Local application
from aoc_framework.users import (
    AccountDetails,
    AlignResult,
    AocUser,
    Registration,
    UserSummary,
    align_user_name,
    check_token,
    configure_aocd,
    derive_name,
    enter_token,
    get_user,
    guard_dead_token,
    list_users,
    plain_firefox_factory,
    refresh_token,
    remove_user,
    sign_in,
)
from aoc_framework.users.errors import UserError
from aoc_framework.users.registration import Outcome
from aoc_framework.users.store import AccountStore

if TYPE_CHECKING:
    from collections.abc import Callable
    from pathlib import Path
    from types import ModuleType

    from tests.support.fake_owner import OwnerFake
    from tests.support.users_cli import FakeDriverFactory, FakeSleep

PACKAGE = "users"
TOKEN = "n3wn3wn3wn3wn3wn"
NEW_TOKEN = "0th3r0th3r0th3r"
OCTOCAT = "github.octocat.111"
NAME = "github-octocat"
DETAILS = AccountDetails(provider="github", account_name="octocat", account_id="111")
RECORD = {"provider": "github", "account_name": "octocat", "account_id": "111"}

type Call = Callable[..., Any]
type Recipe = Callable[[Call], object]


def key_of(item: object) -> str:
    """Return the table key of a function, a class or a method."""
    return f"{item.__module__}.{item.__qualname__}"  # type: ignore[attr-defined]  # functions and classes have these names


def constructing(cls: type, **kwargs: object) -> Recipe:
    """Return a recipe that builds ``cls`` from ``kwargs``."""

    def recipe(call: Call) -> object:
        return call(cls, **kwargs)

    return recipe


@pytest.fixture
def kit(
    configured_data_dir: Path,
    terminal: None,
    fake_driver_factory: FakeDriverFactory,
    fake_sleep: FakeSleep,
    fake_owner_of: OwnerFake,
) -> SimpleNamespace:
    """Bundle the fakes: a terminal, a fresh folder, the site and the browser."""
    assert terminal is None
    fake_owner_of.owners[TOKEN] = OCTOCAT
    fake_owner_of.owners[NEW_TOKEN] = OCTOCAT
    return SimpleNamespace(
        folder=configured_data_dir,
        factory=fake_driver_factory,
        sleep=fake_sleep,
        owner_of=fake_owner_of,
    )


def registered(*, kit: SimpleNamespace) -> None:
    """Create the verified user ``github-octocat`` the way the owner would."""
    result = enter_token(prompt=lambda _text: TOKEN, owner_of=kit.owner_of)
    assert result.name == NAME


def error_recipes(
    *, error_cases: list[tuple[type[UserError], dict[str, object], list[str]]]
) -> dict[str, Recipe]:
    """Return a recipe for every error class of the shared table."""
    found = {
        key_of(cls): constructing(cls, **kwargs)
        for cls, kwargs, _ in error_cases
        if kwargs  # an error with no parameter has nothing to pass by position
    }
    found[key_of(UserError)] = constructing(
        UserError, message="something went wrong", details={"key": "value"}
    )
    return found


def operation_recipes(*, kit: SimpleNamespace) -> dict[str, Recipe]:
    """Return the recipes of the functions that register, refresh and sign in."""

    def sign_in_recipe(call: Call) -> object:
        kit.factory.sign_in(token=TOKEN)
        return call(
            sign_in,
            login_timeout=5.0,
            poll_interval=0.1,
            driver_factory=kit.factory,
            sleep=kit.sleep,
            owner_of=kit.owner_of,
        )

    def refresh_recipe(call: Call) -> object:
        registered(kit=kit)
        kit.factory.sign_in(token=NEW_TOKEN)
        return call(
            refresh_token,
            name=NAME,
            allow_owner_change=False,
            login_timeout=5.0,
            poll_interval=0.1,
            driver_factory=kit.factory,
            sleep=kit.sleep,
            owner_of=kit.owner_of,
        )

    def enter_recipe(call: Call) -> object:
        return call(enter_token, prompt=lambda _text: TOKEN, owner_of=kit.owner_of)

    return {
        key_of(sign_in): sign_in_recipe,
        key_of(refresh_token): refresh_recipe,
        key_of(enter_token): enter_recipe,
    }


def registry_recipes(*, kit: SimpleNamespace) -> dict[str, Recipe]:
    """Return the recipes of the functions that look at or change registered users."""

    def get_recipe(call: Call) -> object:
        registered(kit=kit)
        return call(get_user, name=NAME, owner_of=kit.owner_of).name

    def check_recipe(call: Call) -> object:
        registered(kit=kit)
        return call(
            check_token, name=NAME, owner_of=kit.owner_of, allow_owner_change=False
        )

    def remove_recipe(call: Call) -> object:
        registered(kit=kit)
        call(remove_user, name=NAME, purge_data=False)
        return [summary.name for summary in list_users()]

    def align_recipe(call: Call) -> object:
        registered(kit=kit)
        return call(align_user_name, name=NAME)

    def guard_recipe(call: Call) -> object:
        registered(kit=kit)
        user = get_user(name=NAME, owner_of=kit.owner_of)
        with call(guard_dead_token, user=user):
            pass
        return "guarded"

    return {
        key_of(get_user): get_recipe,
        key_of(check_token): check_recipe,
        key_of(remove_user): remove_recipe,
        key_of(align_user_name): align_recipe,
        key_of(guard_dead_token): guard_recipe,
    }


def value_recipes(*, kit: SimpleNamespace) -> dict[str, Recipe]:
    """Return the recipes of the plain functions, data classes and methods."""

    def user_recipe(call: Call) -> object:
        user = call(
            AocUser,
            name="alex",
            token=TOKEN,
            accounts=AccountStore(directory=kit.folder),
            owner_of=kit.owner_of,
        )
        return (user.name, repr(user))

    def puzzle_recipe(call: Call) -> object:
        registered(kit=kit)
        user = get_user(name=NAME, owner_of=kit.owner_of)
        puzzle = call(user.puzzle, year=2016, day=6)
        return (puzzle.year, puzzle.day, puzzle.user_name)

    def factory_recipe(call: Call) -> object:
        session = call(
            plain_firefox_factory,
            firefox=kit.folder / "firefox",
            profile_parent=kit.folder,
            grace_seconds=1.0,
            terminate_wait_seconds=1.0,
            popen=lambda *_args, **_kwargs: None,
            sleep=lambda _seconds: None,
            which=lambda _name: None,
            monotonic=lambda: 0.0,
            start_failure_seconds=1.0,
        )
        return type(session).__name__

    return {
        key_of(AccountDetails): constructing(
            AccountDetails, provider="github", account_name="octocat", account_id="111"
        ),
        f"{key_of(AccountDetails)}.from_record": lambda call: call(
            AccountDetails.from_record, record=RECORD
        ),
        f"{key_of(AccountDetails)}.parse": lambda call: call(
            AccountDetails.parse, owner=OCTOCAT
        ),
        key_of(AocUser): user_recipe,
        f"{key_of(AocUser)}.puzzle": puzzle_recipe,
        key_of(derive_name): lambda call: call(derive_name, details=DETAILS, taken=()),
        key_of(configure_aocd): lambda call: call(
            configure_aocd, data_dir=kit.folder, create=True
        ),
        key_of(plain_firefox_factory): factory_recipe,
        key_of(AlignResult): constructing(
            AlignResult, old="octocat", new=NAME, changed=True
        ),
        key_of(Registration): constructing(
            Registration, name=NAME, account=DETAILS, outcome=Outcome.CREATED
        ),
        key_of(UserSummary): constructing(
            UserSummary,
            name=NAME,
            account=DETAILS,
            needs_sign_in=False,
            matches_account=True,
        ),
    }


@pytest.mark.integration
def test_every_users_callable_gives_the_same_result_by_position(
    surface: ModuleType,
    kit: SimpleNamespace,
    error_cases: list[tuple[type[UserError], dict[str, object], list[str]]],
) -> None:
    """Show that every users callable gives the same result by position."""
    # Arrange
    entries = {entry.key: entry for entry in surface.public_entries(package=PACKAGE)}
    recipes = {
        **error_recipes(error_cases=error_cases),
        **operation_recipes(kit=kit),
        **registry_recipes(kit=kit),
        **value_recipes(kit=kit),
    }

    # Act
    needed = {key for key, entry in entries.items() if entry.parameters}

    # Assert
    assert needed - set(recipes) == set(), "a public callable has no recipe"
    assert set(recipes) - needed == set(), "a recipe has no public callable"

    for key, recipe in sorted(recipes.items()):
        results = []
        for style in ("keyword", "positional"):
            surface.clear_folder(folder=kit.folder)
            results.append(surface.normalise(value=recipe(surface.caller(style=style))))
        assert results[0] == results[1], f"{key}: {results}"
