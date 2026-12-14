"""Unit tests for the shared store helpers and the re-exports of ``store.py``."""

# Standard libraries
# None

# Third-party packages
import pytest

# Local application
from aoc_framework.users import store, store_core


@pytest.mark.unit
def test_store_re_exports_the_shared_helpers_as_the_same_objects() -> None:
    """Show that store re exports the shared helpers as the same objects."""
    # Act / Assert
    for name in (
        "ACCOUNT_ID_PATTERN",
        "ACCOUNTS_FILENAME",
        "LOCK_FILENAME",
        "MAX_NAME_LENGTH",
        "NAME_PATTERN",
        "PROVIDERS",
        "TOKENS_FILENAME",
        "JsonStore",
        "LockSettings",
        "check_record",
        "describe_record",
        "exclusive_lock",
        "validate_name",
    ):
        assert getattr(store, name) is getattr(store_core, name)
        assert name in store.__all__


GOOD = {"provider": "github", "account_name": "octocat", "account_id": "1001"}


@pytest.mark.unit
@pytest.mark.parametrize(
    "record",
    [
        "github",
        None,
        {"provider": "github"},
        {**GOOD, "extra": "x"},
        {**GOOD, "provider": "myspace"},
        {**GOOD, "account_name": ""},
        {**GOOD, "account_id": "x1"},
        {**GOOD, "account_id": 5},
    ],
)
def test_check_record_rejects_anything_that_is_not_a_well_formed_record(
    record: object,
) -> None:
    """Show that check record rejects anything that is not a well formed record."""
    # Act / Assert
    assert store_core.check_record(record=record) is None


@pytest.mark.unit
def test_check_record_keeps_the_wait_limit_unvalidated() -> None:
    """Show that check record keeps the wait limit unvalidated."""
    # Act / Assert
    assert store_core.check_record(record={**GOOD, "wait_limit": "soon"}) == {
        **GOOD,
        "wait_limit": "soon",
    }
