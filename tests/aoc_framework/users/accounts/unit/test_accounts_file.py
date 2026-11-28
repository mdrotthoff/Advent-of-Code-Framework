"""Unit tests for the combined account file: reading and validation (feature 004)."""

import json
import logging
from typing import TYPE_CHECKING, cast

import pytest

from aoc_framework.users.accounts import (
    FORMAT,
    AccountsFile,
    Entry,
    account_of,
    is_verified,
)
from aoc_framework.users.errors import DamagedTokenFileError
from aoc_framework.users.redaction import TOKEN_FILTER

if TYPE_CHECKING:
    from pathlib import Path

SECRET = "made-up-secret-token-0123456789abcdef"
ACCOUNT = {"provider": "github", "account_name": "octocat", "account_id": "1001"}


def make_file(tmp_path: Path) -> AccountsFile:
    """Return an account file object over a temporary data folder."""
    return AccountsFile(directory=tmp_path / "aoc-data")


def put(file: AccountsFile, text: str) -> None:
    """Write raw text as the file's content (for damaged-file cases)."""
    file.path.parent.mkdir(parents=True, exist_ok=True)
    file.path.write_text(text, encoding="utf-8")


def document(entries: dict[str, object], **extra: object) -> str:
    """Return the text of a combined file holding ``entries``."""
    return json.dumps({"format": FORMAT, "accounts": entries, **extra})


@pytest.mark.unit
def test_a_missing_file_reads_as_empty_and_creates_nothing(tmp_path: Path) -> None:
    file = make_file(tmp_path)

    assert file.read() == {}
    assert not file.directory.exists()


@pytest.mark.unit
def test_valid_entries_read_back_with_and_without_accounts(tmp_path: Path) -> None:
    file = make_file(tmp_path)
    put(
        file,
        document(
            {
                "github-octocat": {"token": SECRET, **ACCOUNT, "wait_limit": 90},
                "legacy": {"token": "other-made-up-token"},
                "empty": {"token": ""},
            }
        ),
    )

    entries = file.read()

    assert sorted(entries) == ["empty", "github-octocat", "legacy"]
    assert is_verified(entry=entries["github-octocat"])
    assert account_of(entry=entries["github-octocat"]) == {**ACCOUNT, "wait_limit": 90}
    assert not is_verified(entry=entries["legacy"])
    assert account_of(entry=entries["legacy"]) is None
    assert entries["empty"]["token"] == ""


@pytest.mark.unit
def test_account_of_leaves_out_wait_limit_when_none_is_set() -> None:
    entry = cast("Entry", {"token": SECRET, **ACCOUNT})

    assert account_of(entry=entry) == ACCOUNT


DAMAGED = {
    "empty file": "",
    "only whitespace": "  \n",
    "not json": "{nope",
    "not an object": "[]",
    "no format": json.dumps({"accounts": {}}),
    "wrong format": json.dumps({"format": 2, "accounts": {}}),
    "format is a boolean": json.dumps({"format": True, "accounts": {}}),
    "no accounts": json.dumps({"format": 1}),
    "accounts not an object": json.dumps({"format": 1, "accounts": []}),
    "extra top-level key": json.dumps({"format": 1, "accounts": {}, "other": 1}),
    "bad name": document({"Bad Name": {"token": SECRET}}),
    "entry not an object": document({"alex": SECRET}),
    "token missing": document({"alex": dict(ACCOUNT)}),
    "token not a string": document({"alex": {"token": 5}}),
    "only some account fields": document(
        {"alex": {"token": SECRET, "provider": "github"}}
    ),
    "empty account name": document(
        {"alex": {"token": SECRET, **ACCOUNT, "account_name": ""}}
    ),
    "non-digit account id": document(
        {"alex": {"token": SECRET, **ACCOUNT, "account_id": "12a"}}
    ),
    "unsupported provider": document(
        {"alex": {"token": SECRET, **ACCOUNT, "provider": "myspace"}}
    ),
    "account field not a string": document(
        {"alex": {"token": SECRET, **ACCOUNT, "account_id": 5}}
    ),
    "duplicate account ids": document(
        {
            "alex": {"token": SECRET, **ACCOUNT},
            "sam": {"token": "other-token-value", **ACCOUNT},
        }
    ),
    "duplicate tokens": document(
        {
            "alex": {"token": SECRET},
            "sam": {"token": SECRET, **ACCOUNT},
        }
    ),
}


@pytest.mark.unit
@pytest.mark.parametrize("text", DAMAGED.values(), ids=DAMAGED.keys())
def test_a_damaged_file_is_reported_by_name_without_contents(
    tmp_path: Path, text: str
) -> None:
    file = make_file(tmp_path)
    put(file, text)

    with pytest.raises(DamagedTokenFileError) as caught:
        file.read()

    assert "accounts.json" in str(caught.value)
    assert SECRET not in str(caught.value)
    assert file.path.read_text(encoding="utf-8") == text


@pytest.mark.unit
def test_a_file_that_is_not_utf8_is_damaged(tmp_path: Path) -> None:
    file = make_file(tmp_path)
    file.path.parent.mkdir(parents=True)
    file.path.write_bytes(b"\xff\xfe\x00")

    with pytest.raises(DamagedTokenFileError):
        file.read()


@pytest.mark.unit
def test_two_entries_without_a_token_do_not_conflict(tmp_path: Path) -> None:
    file = make_file(tmp_path)
    put(file, document({"one": {"token": ""}, "two": {"token": ""}}))

    assert sorted(file.read()) == ["one", "two"]


@pytest.mark.unit
def test_unknown_entry_keys_survive_a_read_and_write(tmp_path: Path) -> None:
    file = make_file(tmp_path)
    put(file, document({"alex": {"token": SECRET, "note": "kept", **ACCOUNT}}))

    file.write(file.read())

    assert dict(file.read()["alex"])["note"] == "kept"


@pytest.mark.unit
def test_every_token_read_is_registered_for_redaction(
    tmp_path: Path,
) -> None:
    TOKEN_FILTER.clear()
    file = make_file(tmp_path)
    put(file, document({"alex": {"token": SECRET}}))
    file.read()
    record = logging.LogRecord(
        "x", logging.INFO, __file__, 1, f"token {SECRET}", (), None
    )

    TOKEN_FILTER.filter(record)

    assert SECRET not in record.getMessage()
    TOKEN_FILTER.clear()


@pytest.mark.unit
def test_repr_shows_the_path_and_no_content(tmp_path: Path) -> None:
    file = make_file(tmp_path)
    put(file, document({"alex": {"token": SECRET}}))
    file.read()

    assert "accounts.json" in repr(file)
    assert SECRET not in repr(file)
