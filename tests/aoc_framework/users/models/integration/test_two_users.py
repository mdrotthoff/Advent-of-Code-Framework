"""Integration tests: two users, one loopback server, separate data (FR-001, SC-001)."""

from __future__ import annotations

# Standard libraries
from typing import TYPE_CHECKING

# Third-party packages
import pytest

# Local application
from aoc_framework.users import registry
from aoc_framework.users.errors import ExpiredTokenError
from aoc_framework.users.registry import add_user, get_user

if TYPE_CHECKING:
    from pathlib import Path

    from tests.support.fake_owner import LoopbackAdvent, OwnerFake


ALEX_TOKEN = "aaaa1111aaaa1111"
SAM_TOKEN = "bbbb2222bbbb2222"


@pytest.fixture
def two_users(
    configured_data_dir: Path, fake_owner_of: OwnerFake, loopback_advent: LoopbackAdvent
) -> Path:
    """Register alex and sam, known to the fake owner lookup and the loopback site.

    Returns:
        The configured temporary data folder (so the fixture depends on it).
    """
    add_user(name="alex", token=ALEX_TOKEN)
    add_user(name="sam", token=SAM_TOKEN)
    fake_owner_of.owners[ALEX_TOKEN] = "github.octocat.111"
    fake_owner_of.owners[SAM_TOKEN] = "google.sam.222"
    loopback_advent.inputs[ALEX_TOKEN] = "alex-input\n"
    loopback_advent.inputs[SAM_TOKEN] = "sam-input\n"
    return configured_data_dir


@pytest.mark.integration
@pytest.mark.usefixtures("two_users")
def test_two_users_get_separate_cached_inputs_for_the_same_puzzle(
    configured_data_dir: Path, fake_owner_of: OwnerFake
) -> None:
    """Show that two users get separate cached inputs for the same puzzle."""
    # Arrange
    alex = get_user(name="alex", owner_of=fake_owner_of)
    sam = get_user(name="sam", owner_of=fake_owner_of)

    alex_input = alex.puzzle(year=2025, day=1).input_data

    # Act
    sam_input = sam.puzzle(year=2025, day=1).input_data

    # Assert
    assert alex_input == "alex-input"
    assert sam_input == "sam-input"
    assert (configured_data_dir / "111" / "2025" / "2025_01_input.txt").read_text(
        encoding="utf-8"
    ) == "alex-input\n"
    assert (configured_data_dir / "222" / "2025" / "2025_01_input.txt").read_text(
        encoding="utf-8"
    ) == "sam-input\n"
    assert alex.data_dir == configured_data_dir / "111"
    assert sam.data_dir == configured_data_dir / "222"


@pytest.mark.integration
@pytest.mark.usefixtures("two_users")
def test_each_request_carries_only_its_own_token(
    fake_owner_of: OwnerFake, loopback_advent: LoopbackAdvent
) -> None:
    """Show that each request carries only its own token."""
    # Arrange
    alex = get_user(name="alex", owner_of=fake_owner_of).puzzle(year=2025, day=1)

    # Act
    sam = get_user(name="sam", owner_of=fake_owner_of).puzzle(year=2025, day=2)

    # Assert
    assert (alex.input_data, sam.input_data) == ("alex-input", "sam-input")

    assert loopback_advent.cookies == [ALEX_TOKEN, SAM_TOKEN]
    for request, token, other in zip(
        loopback_advent.requests,
        (ALEX_TOKEN, SAM_TOKEN),
        (SAM_TOKEN, ALEX_TOKEN),
        strict=True,
    ):
        assert token in request.headers["Cookie"]
        assert other not in str(request.headers)
        assert other not in request.get_data(as_text=True)


@pytest.mark.integration
@pytest.mark.usefixtures("two_users")
def test_a_cached_input_is_not_fetched_again(
    fake_owner_of: OwnerFake, loopback_advent: LoopbackAdvent
) -> None:
    """Show that a cached input is not fetched again."""
    # Arrange
    alex = get_user(name="alex", owner_of=fake_owner_of)

    first = alex.puzzle(year=2025, day=1).input_data

    # Act
    second = alex.puzzle(year=2025, day=1).input_data

    # Assert
    assert first == second == "alex-input"

    assert loopback_advent.cookies == [ALEX_TOKEN]
    assert fake_owner_of.calls == [ALEX_TOKEN]


@pytest.mark.integration
@pytest.mark.usefixtures("two_users")
def test_aocd_never_writes_the_token_to_id_memo_and_users_stay_apart(
    configured_data_dir: Path, fake_owner_of: OwnerFake
) -> None:
    """Show that aocd never writes the token to id memo and users stay apart."""
    # Arrange
    alex = get_user(name="alex", owner_of=fake_owner_of).puzzle(year=2025, day=1)

    # Act
    sam = get_user(name="sam", owner_of=fake_owner_of).puzzle(year=2025, day=1)

    # Assert
    assert (alex.input_data, sam.input_data) == ("alex-input", "sam-input")

    assert not (configured_data_dir / "token2id.json").exists()
    assert sorted(path.name for path in configured_data_dir.iterdir()) == [
        ".tokens.lock",
        "111",
        "222",
        "accounts.json",
    ]
    assert [path.name for path in (configured_data_dir / "111").iterdir()] == ["2025"]
    assert [path.name for path in (configured_data_dir / "111" / "2025").iterdir()] == [
        "2025_01_input.txt"
    ]


@pytest.mark.integration
@pytest.mark.usefixtures("two_users")
def test_an_expired_token_is_reported_without_a_request_or_a_browser(
    fake_owner_of: OwnerFake, loopback_advent: LoopbackAdvent
) -> None:
    """Show that an expired token is reported without a request or a browser."""
    # Arrange
    registry.replace_token(name="alex", token="dead0000dead0000")
    alex = get_user(name="alex", owner_of=fake_owner_of)

    # Act / Assert
    with pytest.raises(ExpiredTokenError) as raised:
        alex.puzzle(year=2025, day=1)

    assert "refresh_token(name='alex')" in str(raised.value)
    assert "...0000" in str(raised.value)
    assert "dead0000dead0000" not in str(raised.value)
    assert loopback_advent.cookies == []
