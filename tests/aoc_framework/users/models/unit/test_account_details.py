"""Unit tests for parsing and describing recorded accounts (FR-020)."""

# Standard libraries
import dataclasses

# Third-party packages
import pytest
from hypothesis import given
from hypothesis import strategies as st

# Local application
from aoc_framework.users.models import AccountDetails
from aoc_framework.users.store import ACCOUNT_ID_PATTERN, PROVIDERS

UNKNOWN = AccountDetails(provider="unknown", account_name="unknown", account_id="0")


@pytest.mark.unit
@pytest.mark.parametrize(
    ("owner", "expected"),
    [
        ("github.octocat.123456", ("github", "octocat", "123456")),
        ("google.sam.42", ("google", "sam", "42")),
        ("reddit.some.dotted.name.9", ("reddit", "some.dotted.name", "9")),
        ("twitter.t.7", ("twitter", "t", "7")),
        ("myspace.tom.5", ("unknown", "tom", "5")),
        ("github..5", ("github", "unknown", "5")),
        ("github.a/b.5", ("github", "unknown", "5")),
        ("github.a\\b.5", ("github", "unknown", "5")),
        ("github.a\x00b.5", ("github", "unknown", "5")),
        ("github.name.abc", ("github", "name", "0")),
        ("github.name.٣", ("github", "name", "0")),
        ("github.name.", ("github", "name", "0")),
        ("unknown.unknown.0", ("unknown", "unknown", "0")),
    ],
)
def test_parse_splits_the_owner_string(
    owner: str, expected: tuple[str, str, str]
) -> None:
    """Show that parse splits the owner string."""
    # Act
    details = AccountDetails.parse(owner=owner)

    # Assert
    assert (details.provider, details.account_name, details.account_id) == expected


@pytest.mark.unit
@pytest.mark.parametrize("owner", ["", "garbage", "github.123", "."])
def test_parse_treats_malformed_input_as_undeterminable(owner: str) -> None:
    """Show that parse treats malformed input as undeterminable."""
    # Act / Assert
    assert AccountDetails.parse(owner=owner) == UNKNOWN


@pytest.mark.unit
@pytest.mark.parametrize(
    ("owner", "determinable"),
    [
        ("github.octocat.123456", True),
        ("myspace.tom.5", True),
        ("unknown.unknown.0", False),
        ("github.name.abc", False),
        ("garbage", False),
    ],
)
def test_is_determinable_needs_a_real_account_id(
    owner: str, determinable: bool
) -> None:
    """Show that is determinable needs a real account id."""
    # Act / Assert
    assert AccountDetails.parse(owner=owner).is_determinable is determinable


@pytest.mark.unit
def test_describe_names_the_provider_and_account() -> None:
    """Show that describe names the provider and account."""
    # Act
    details = AccountDetails.parse(owner="github.octocat.123456")

    # Assert
    assert details.describe() == "github/octocat"


@pytest.mark.unit
def test_records_round_trip() -> None:
    """Show that records round trip."""
    # Act
    details = AccountDetails.parse(owner="google.sam.42")

    # Assert
    assert AccountDetails.from_record(record=details.to_record()) == details
    assert details.to_record() == {
        "provider": "google",
        "account_name": "sam",
        "account_id": "42",
    }


@pytest.mark.unit
def test_account_details_are_immutable() -> None:
    """Show that account details are immutable."""
    # Arrange
    details = AccountDetails.parse(owner="github.octocat.1")

    # Act / Assert
    with pytest.raises(dataclasses.FrozenInstanceError):
        setattr(details, "account_name", "other")  # noqa: B010  # a frozen field, refused on purpose


@pytest.mark.unit
@given(owner=st.text())
def test_parse_never_fails_and_always_yields_storable_values(owner: str) -> None:
    """Show that parse never fails and always yields storable values."""
    # Act
    details = AccountDetails.parse(owner=owner)

    # Assert
    assert details.provider in PROVIDERS
    assert details.account_name
    assert ACCOUNT_ID_PATTERN.fullmatch(details.account_id)
    assert not set(details.account_name) & {"/", "\\", "\x00"}
