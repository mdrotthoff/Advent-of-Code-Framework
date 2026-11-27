"""Integration tests: aligning names on real files, locks and threads (feature 004)."""

import contextlib
import stat
import threading
from typing import TYPE_CHECKING

import pytest

from aoc_framework.users import registry
from aoc_framework.users.errors import LockTimeoutError
from aoc_framework.users.registry import align_user_name, list_users
from aoc_framework.users.store_core import LockSettings, exclusive_lock

if TYPE_CHECKING:
    from pathlib import Path

TOKEN_A = "t0k3n0ne0123456789"
TOKEN_B = "t0k3ntw00123456789"
GITHUB = {"provider": "github", "account_name": "mdrotthoff", "account_id": "111"}
REDDIT = {"provider": "reddit", "account_name": "drotthoff", "account_id": "222"}


@pytest.mark.integration
def test_the_two_existing_accounts_are_aligned_and_their_data_is_untouched(
    configured_data_dir: Path, write_accounts, read_accounts
) -> None:
    write_accounts(
        {
            "uat-a": {"token": TOKEN_A, **GITHUB, "wait_limit": 90},
            "uat-b": {"token": TOKEN_B, **REDDIT},
        }
    )
    cached = []
    for account_id in ("111", "222"):
        folder = configured_data_dir / account_id / "2025"
        folder.mkdir(parents=True)
        path = folder / "2025_01_input.txt"
        path.write_text(f"made-up input {account_id}", encoding="utf-8")
        cached.append((path, path.read_bytes()))

    first = align_user_name(name="uat-a")
    second = align_user_name(name="uat-b")

    assert (first.new, second.new) == ("github-mdrotthoff", "reddit-drotthoff")
    entries = read_accounts()
    assert entries["github-mdrotthoff"]["wait_limit"] == 90
    assert sorted(entries) == ["github-mdrotthoff", "reddit-drotthoff"]
    assert all(path.read_bytes() == before for path, before in cached)
    assert all(item.matches_account for item in list_users())
    assert stat.S_IMODE((configured_data_dir / "accounts.json").stat().st_mode) == 0o600


@pytest.mark.integration
@pytest.mark.usefixtures("fast_thread_switching")
def test_two_threads_aligning_different_entries_both_succeed(
    write_accounts, read_accounts
) -> None:
    write_accounts(
        {"uat-a": {"token": TOKEN_A, **GITHUB}, "uat-b": {"token": TOKEN_B, **REDDIT}}
    )
    errors: list[BaseException] = []
    start = threading.Barrier(2)

    def align(name: str) -> None:
        try:
            start.wait()
            align_user_name(name=name)
        except BaseException as error:  # noqa: BLE001  # asserted below
            errors.append(error)

    threads = [
        threading.Thread(target=align, args=(name,)) for name in ("uat-a", "uat-b")
    ]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()

    assert errors == []
    assert sorted(read_accounts()) == ["github-mdrotthoff", "reddit-drotthoff"]


@pytest.mark.integration
def test_a_held_lock_gives_a_timeout_and_no_change(
    configured_data_dir: Path, write_accounts, monkeypatch: pytest.MonkeyPatch
) -> None:
    path = write_accounts({"uat-a": {"token": TOKEN_A, **GITHUB}})
    before = path.read_bytes()
    monkeypatch.setattr(
        registry, "LOCK_SETTINGS", LockSettings(timeout=0.2, poll_interval=0.01)
    )

    with contextlib.ExitStack() as stack:
        stack.enter_context(
            exclusive_lock(
                path=configured_data_dir / ".tokens.lock", settings=LockSettings()
            )
        )
        with pytest.raises(LockTimeoutError):
            align_user_name(name="uat-a")

    assert path.read_bytes() == before
