"""Integration tests: refresh with real stores and a loopback account page (FR-011)."""

from __future__ import annotations

# Standard libraries
import stat
from typing import TYPE_CHECKING

# Third-party packages
import pytest

# Local application
from aoc_framework.users.acquire import refresh_token
from aoc_framework.users.registry import add_user, get_user
from aoc_framework.users.store import AccountStore, TokenStore

if TYPE_CHECKING:
    from pathlib import Path

    from tests.support.fake_owner import LoopbackAdvent
    from tests.support.users_cli import FakeDriverFactory, FakeSleep

OLD_TOKEN = "0ld0ld0ld0ld0ld0"
NEW_TOKEN = "n3wn3wn3wn3wn3wn"
SAM_TOKEN = "5am5am5am5am5am5"


@pytest.fixture
def two_users(
    configured_data_dir: Path,
    loopback_advent: LoopbackAdvent,
    request: pytest.FixtureRequest,
) -> Path:
    """Register alex (tokenless) and sam, both known to the loopback site."""
    request.getfixturevalue("terminal")
    add_user(name="alex")
    add_user(name="sam", token=SAM_TOKEN)
    loopback_advent.owners[SAM_TOKEN] = "google.sam.222"
    loopback_advent.owners[NEW_TOKEN] = "github.octocat.111"
    loopback_advent.inputs[NEW_TOKEN] = "alex-input\n"
    loopback_advent.inputs[SAM_TOKEN] = "sam-input\n"
    return configured_data_dir


@pytest.mark.integration
def test_a_refreshed_token_is_stored_privately_and_used_for_that_user_only(
    two_users: Path,
    loopback_advent: LoopbackAdvent,
    fake_driver_factory: FakeDriverFactory,
    fake_sleep: FakeSleep,
) -> None:
    """Show that a refreshed token is stored privately and used for that user only."""
    # Arrange
    fake_driver_factory.sign_in(token=NEW_TOKEN, polls_before_cookie=2)
    sam_before = AccountStore(directory=two_users).get(name="sam")

    # Act
    details = refresh_token(
        name="alex",
        driver_factory=fake_driver_factory,
        sleep=fake_sleep,
        owner_of=loopback_advent.owner_of,
    )

    # Assert
    mode = stat.S_IMODE((two_users / "accounts.json").stat().st_mode)
    assert mode == 0o600
    assert details.describe() == "github/octocat"
    tokens = TokenStore(directory=two_users)
    assert tokens.token_for(name="alex") == NEW_TOKEN
    assert tokens.token_for(name="sam") == SAM_TOKEN
    assert AccountStore(directory=two_users).get(name="sam") == sam_before
    puzzle = get_user(name="alex", owner_of=loopback_advent.owner_of).puzzle(
        year=2025, day=1
    )
    assert puzzle.input_data == "alex-input"
    assert loopback_advent.cookies[-1] == NEW_TOKEN
    assert SAM_TOKEN not in loopback_advent.cookies
    assert fake_driver_factory.driver.quit_calls == 1


@pytest.mark.integration
def test_the_first_refresh_of_a_tokenless_user_records_the_account(
    two_users: Path,
    loopback_advent: LoopbackAdvent,
    fake_driver_factory: FakeDriverFactory,
    fake_sleep: FakeSleep,
) -> None:
    """Show that the first refresh of a tokenless user records the account."""
    # Arrange
    fake_driver_factory.sign_in(token=NEW_TOKEN)

    # Act
    refresh_token(
        name="alex",
        driver_factory=fake_driver_factory,
        sleep=fake_sleep,
        owner_of=loopback_advent.owner_of,
    )

    # Assert
    assert AccountStore(directory=two_users).get(name="alex") == {
        "provider": "github",
        "account_name": "octocat",
        "account_id": "111",
    }
