"""Unit tests for the user model: puzzles, cache folder, secrecy (FR-002, FR-003)."""

from __future__ import annotations

# Standard libraries
import inspect
from typing import TYPE_CHECKING

# Third-party packages
import pytest

# Local application
from aoc_framework.cache.errors import InvalidPuzzleDateError
from aoc_framework.cache.puzzle import CachedPuzzle
from aoc_framework.users._aocd import Puzzle
from aoc_framework.users.errors import (
    AccountAlreadyRegisteredError,
    AccountNotRecordedError,
    DamagedTokenFileError,
    ExpiredTokenError,
    VerificationUnavailableError,
)
from aoc_framework.users.models import AocUser
from aoc_framework.users.store import AccountStore

if TYPE_CHECKING:
    from pathlib import Path

    from tests.support.fake_owner import OwnerFake

TOKEN = "0123456789abcdef"
OWNER = "github.octocat.123456"


def make_user(*, directory: Path, owner_of: OwnerFake) -> tuple[AocUser, AccountStore]:
    """Build a user over a real account store in ``directory``."""
    accounts = AccountStore(directory=directory)
    user = AocUser(name="alex", token=TOKEN, accounts=accounts, owner_of=owner_of)
    return user, accounts


@pytest.mark.unit
def test_repr_shows_only_the_name(
    configured_data_dir: Path, fake_owner_of: OwnerFake
) -> None:
    """Show that repr shows only the name."""
    # Act
    user, _accounts = make_user(directory=configured_data_dir, owner_of=fake_owner_of)

    # Assert
    assert repr(user) == "AocUser(name='alex')"
    assert TOKEN not in repr(user)
    assert TOKEN not in str(user)


@pytest.mark.unit
def test_puzzle_records_the_account_once_and_builds_the_cache_path(
    configured_data_dir: Path, fake_owner_of: OwnerFake
) -> None:
    """Show that puzzle records the account once and builds the cache path."""
    # Arrange
    fake_owner_of.owners[TOKEN] = OWNER

    # Act
    user, accounts = make_user(directory=configured_data_dir, owner_of=fake_owner_of)

    # Assert
    assert user.account is None

    first = user.puzzle(year=2025, day=1)
    second = user.puzzle(year=2025, day=2)

    assert isinstance(first, CachedPuzzle)
    assert isinstance(first, Puzzle)
    assert (
        first.input_data_path
        == configured_data_dir / "123456" / "2025" / "2025_01_input.txt"
    )
    assert (
        second.input_data_path
        == configured_data_dir / "123456" / "2025" / "2025_02_input.txt"
    )
    assert fake_owner_of.calls == [TOKEN]
    assert accounts.get(name="alex") == {
        "provider": "github",
        "account_name": "octocat",
        "account_id": "123456",
    }
    assert user.account is not None
    assert user.account.account_id == "123456"


@pytest.mark.unit
def test_puzzle_does_not_let_aocd_look_the_owner_up_or_write_its_memo_file(
    configured_data_dir: Path, fake_owner_of: OwnerFake, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Show that puzzle does not let aocd look the owner up or write its memo file."""

    # Arrange
    def forbidden(*_arguments: object) -> str:
        message = "aocd must not look the owner up"
        raise AssertionError(message)

    monkeypatch.setattr("aocd.models.get_owner", forbidden)
    monkeypatch.setattr("aocd.utils.get_owner", forbidden)
    fake_owner_of.owners[TOKEN] = OWNER
    user, _accounts = make_user(directory=configured_data_dir, owner_of=fake_owner_of)

    # Act
    puzzle = user.puzzle(year=2025, day=1)

    # Assert
    assert puzzle.user.id == "123456"
    assert not (configured_data_dir / "token2id.json").exists()


@pytest.mark.unit
def test_the_puzzle_carries_this_users_token_and_ignores_the_environment(
    configured_data_dir: Path,
    fake_owner_of: OwnerFake,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Show that the puzzle carries this users token and ignores the environment."""
    # Arrange
    monkeypatch.setenv("AOC_SESSION", "ambient-session-value")
    fake_owner_of.owners[TOKEN] = OWNER
    user, _accounts = make_user(directory=configured_data_dir, owner_of=fake_owner_of)

    # Act
    puzzle = user.puzzle(year=2025, day=1)

    # Assert
    assert puzzle.user.token == TOKEN


@pytest.mark.unit
def test_the_puzzle_knows_its_users_local_name_and_the_signature_is_unchanged(
    configured_data_dir: Path, fake_owner_of: OwnerFake
) -> None:
    """Show that the puzzle knows its user's local name; the signature is unchanged."""
    # Arrange
    fake_owner_of.owners[TOKEN] = OWNER
    user, _accounts = make_user(directory=configured_data_dir, owner_of=fake_owner_of)

    # Act
    puzzle = user.puzzle(year=2025, day=1)

    # Assert
    assert isinstance(puzzle, CachedPuzzle)
    assert puzzle.user_name == user.name
    parameters = inspect.signature(type(user).puzzle).parameters
    assert [(p.name, p.kind) for p in parameters.values()] == [
        ("self", inspect.Parameter.POSITIONAL_OR_KEYWORD),
        ("year", inspect.Parameter.POSITIONAL_OR_KEYWORD),
        ("day", inspect.Parameter.POSITIONAL_OR_KEYWORD),
    ]


@pytest.mark.unit
def test_aocds_default_user_is_never_called(
    configured_data_dir: Path, fake_owner_of: OwnerFake, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Show that aocds default user is never called."""

    # Arrange
    def forbidden() -> None:
        message = "aocd.models.default_user must not be called"
        raise AssertionError(message)

    monkeypatch.setattr("aocd.models.default_user", forbidden)
    fake_owner_of.owners[TOKEN] = OWNER

    user, _accounts = make_user(directory=configured_data_dir, owner_of=fake_owner_of)

    # Act / Assert
    assert user.puzzle(year=2025, day=1).year == 2025


@pytest.mark.unit
def test_a_dead_token_raises_an_expired_token_error(
    configured_data_dir: Path, fake_owner_of: OwnerFake
) -> None:
    """Show that a dead token raises an expired token error."""
    # Arrange
    user, accounts = make_user(directory=configured_data_dir, owner_of=fake_owner_of)

    # Act / Assert
    with pytest.raises(ExpiredTokenError):
        user.puzzle(year=2025, day=1)

    assert accounts.get(name="alex") is None


@pytest.mark.unit
def test_an_unreachable_site_records_nothing(
    configured_data_dir: Path, fake_owner_of: OwnerFake
) -> None:
    """Show that an unreachable site records nothing."""
    # Arrange
    fake_owner_of.failure = OSError("down")
    user, accounts = make_user(directory=configured_data_dir, owner_of=fake_owner_of)

    # Act / Assert
    with pytest.raises(VerificationUnavailableError):
        user.puzzle(year=2025, day=1)

    assert accounts.get(name="alex") is None
    assert not accounts.path.exists()


@pytest.mark.unit
def test_an_undeterminable_account_is_not_recorded(
    configured_data_dir: Path, fake_owner_of: OwnerFake
) -> None:
    """Show that an undeterminable account is not recorded."""
    # Arrange
    fake_owner_of.owners[TOKEN] = "unknown.unknown.0"
    user, accounts = make_user(directory=configured_data_dir, owner_of=fake_owner_of)

    # Act / Assert
    with pytest.raises(AccountNotRecordedError):
        user.puzzle(year=2025, day=1)

    assert not accounts.path.exists()


@pytest.mark.unit
def test_data_dir_needs_a_recorded_account(
    configured_data_dir: Path, fake_owner_of: OwnerFake
) -> None:
    """Show that data dir needs a recorded account."""
    # Arrange
    fake_owner_of.owners[TOKEN] = OWNER
    user, _accounts = make_user(directory=configured_data_dir, owner_of=fake_owner_of)

    # Act / Assert
    with pytest.raises(AccountNotRecordedError):
        _ = user.data_dir

    user.puzzle(year=2025, day=1)

    assert user.data_dir == configured_data_dir / "123456"


@pytest.mark.unit
def test_expired_error_names_the_user_and_masks_the_token(
    configured_data_dir: Path, fake_owner_of: OwnerFake
) -> None:
    """Show that expired error names the user and masks the token."""
    # Arrange
    user, _accounts = make_user(directory=configured_data_dir, owner_of=fake_owner_of)

    # Act
    error = user.expired_error()

    # Assert
    assert isinstance(error, ExpiredTokenError)
    assert "alex" in str(error)
    assert "...cdef" in str(error)
    assert TOKEN not in str(error)


@pytest.mark.unit
def test_a_puzzle_of_an_invalid_date_raises_after_the_account_is_recorded(
    configured_data_dir: Path, fake_owner_of: OwnerFake
) -> None:
    """Show that building the puzzle fails on a bad date once the account is known."""
    # Arrange
    fake_owner_of.owners[TOKEN] = OWNER
    user, accounts = make_user(directory=configured_data_dir, owner_of=fake_owner_of)

    # Act / Assert
    with pytest.raises(InvalidPuzzleDateError):
        user.puzzle(year=1999, day=1)

    assert accounts.get(name="alex") is not None


@pytest.mark.unit
def test_an_account_held_by_another_user_stops_the_puzzle_and_records_nothing(
    configured_data_dir: Path, fake_owner_of: OwnerFake
) -> None:
    """Show that an account held by another local user stops the first puzzle."""
    # Arrange
    fake_owner_of.owners[TOKEN] = OWNER
    user, accounts = make_user(directory=configured_data_dir, owner_of=fake_owner_of)
    accounts.record_verified(
        name="sam",
        record={
            "provider": "github",
            "account_name": "octocat",
            "account_id": "123456",
        },
    )

    # Act / Assert
    with pytest.raises(AccountAlreadyRegisteredError):
        user.puzzle(year=2025, day=1)

    assert accounts.get(name="alex") is None
    assert not (configured_data_dir / "123456" / "2025").exists()


@pytest.mark.unit
def test_a_damaged_accounts_file_stops_the_account_and_the_data_folder(
    configured_data_dir: Path, fake_owner_of: OwnerFake
) -> None:
    """Show that a damaged accounts file reaches the caller and is left alone."""
    # Arrange
    user, _accounts = make_user(directory=configured_data_dir, owner_of=fake_owner_of)
    path = configured_data_dir / "accounts.json"
    path.write_bytes(b"{broken")

    # Act / Assert
    with pytest.raises(DamagedTokenFileError):
        user.account  # the property read is the call under test
    with pytest.raises(DamagedTokenFileError):
        user.data_dir  # the property read is the call under test

    assert path.read_bytes() == b"{broken"
