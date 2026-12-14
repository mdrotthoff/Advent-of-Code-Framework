"""Unit tests for turning owner-lookup results and failures into our errors."""

# Standard libraries
# None

# Third-party packages
import pytest
from urllib3.exceptions import ProtocolError

# Local application
from aoc_framework.users.errors import ExpiredTokenError, VerificationUnavailableError
from aoc_framework.users.models import AccountDetails, verify_token
from tests.support.fake_owner import OwnerFake

TOKEN = "0123456789abcdef"


@pytest.mark.unit
def test_a_live_token_yields_parsed_account_details(fake_owner_of: OwnerFake) -> None:
    """Show that a live token yields parsed account details."""
    # Arrange
    fake_owner_of.owners[TOKEN] = "github.octocat.123456"

    # Act
    details = verify_token(name="alex", token=TOKEN, owner_of=fake_owner_of)

    # Assert
    assert details == AccountDetails.parse(owner="github.octocat.123456")
    assert fake_owner_of.calls == [TOKEN]


@pytest.mark.unit
def test_a_dead_token_becomes_an_expired_token_error(fake_owner_of: OwnerFake) -> None:
    """Show that a dead token becomes an expired token error."""
    # Act / Assert
    with pytest.raises(ExpiredTokenError) as raised:
        verify_token(name="alex", token=TOKEN, owner_of=fake_owner_of)

    message = str(raised.value)
    assert "alex" in message
    assert "...cdef" in message
    assert TOKEN not in message
    assert "refresh_token(name='alex')" in message


@pytest.mark.unit
@pytest.mark.parametrize(
    "failure",
    [OSError("network down"), ProtocolError("connection aborted")],
)
def test_network_failures_become_verification_unavailable(
    fake_owner_of: OwnerFake, failure: Exception
) -> None:
    """Show that network failures become verification unavailable."""
    # Arrange
    fake_owner_of.failure = failure

    # Act / Assert
    with pytest.raises(VerificationUnavailableError) as raised:
        verify_token(name="alex", token=TOKEN, owner_of=fake_owner_of)

    assert "alex" in str(raised.value)
    assert TOKEN not in str(raised.value)


@pytest.mark.unit
def test_other_failures_are_not_disguised(fake_owner_of: OwnerFake) -> None:
    """Show that other failures are not disguised."""
    # Arrange
    fake_owner_of.failure = KeyError("programming error")

    # Act / Assert
    with pytest.raises(KeyError):
        verify_token(name="alex", token=TOKEN, owner_of=fake_owner_of)


@pytest.mark.unit
def test_a_dead_token_without_a_name_names_the_sign_in_steps(
    fake_owner_of: OwnerFake,
) -> None:
    """Show that a dead token without a name names sign-in, never refresh_token."""
    # Act / Assert
    with pytest.raises(ExpiredTokenError) as raised:
        verify_token(name=None, token=TOKEN, owner_of=fake_owner_of)

    message = str(raised.value)
    assert "sign_in() or enter_token()" in message
    assert "refresh_token" not in message
    assert TOKEN not in message
