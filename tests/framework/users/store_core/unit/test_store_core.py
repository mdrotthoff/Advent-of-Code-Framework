"""Unit tests for the shared store helpers and the re-exports of ``store.py``."""

import pytest

from framework.users import store, store_core


@pytest.mark.unit
def test_store_re_exports_the_shared_helpers_as_the_same_objects() -> None:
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
