"""Unit tests for the locked, atomic JSON file store (FR-005, FR-006, SC-007)."""

import json
import stat
from typing import TYPE_CHECKING

import pytest

from framework.users import store as store_module
from framework.users.errors import DamagedTokenFileError, LockTimeoutError
from framework.users.store import JsonStore, LockSettings, exclusive_lock

if TYPE_CHECKING:
    from pathlib import Path


class FakeClock:
    """A clock whose ``sleep`` advances time, so lock timeouts need no real waiting."""

    def __init__(self) -> None:
        """Start at time zero with no sleeps recorded."""
        self.now = 0.0
        self.sleeps: list[float] = []

    def __call__(self) -> float:
        return self.now

    def sleep(self, seconds: float) -> None:
        self.sleeps.append(seconds)
        self.now += seconds

    def settings(self, *, timeout: float, poll_interval: float) -> LockSettings:
        return LockSettings(
            timeout=timeout,
            poll_interval=poll_interval,
            clock=self,
            sleep=self.sleep,
        )


FAILURE = "failure inside the lock"


def mode_of(path: Path) -> int:
    """Return the permission bits of ``path``."""
    return stat.S_IMODE(path.stat().st_mode)


def make_store(tmp_path: Path) -> JsonStore[object]:
    """Return a store in a not-yet-created ``aoc-data`` folder."""
    return JsonStore(directory=tmp_path / "aoc-data", filename="data.json")


@pytest.mark.unit
def test_a_missing_file_reads_as_empty(tmp_path: Path) -> None:
    assert make_store(tmp_path).read() == {}


@pytest.mark.unit
@pytest.mark.parametrize(
    "content",
    [b"", b"   \n", b"{not json", b"[1, 2]", b'"text"', b"\xff\xfe\x00bad"],
)
def test_damaged_files_raise_and_stay_byte_for_byte_unchanged(
    tmp_path: Path, content: bytes
) -> None:
    store = make_store(tmp_path)
    store.path.parent.mkdir()
    store.path.write_bytes(content)

    with pytest.raises(DamagedTokenFileError):
        store.read()

    assert store.path.read_bytes() == content


@pytest.mark.unit
def test_a_directory_in_place_of_the_file_counts_as_damaged(tmp_path: Path) -> None:
    store = make_store(tmp_path)
    store.path.mkdir(parents=True)

    with pytest.raises(DamagedTokenFileError):
        store.read()


@pytest.mark.unit
def test_write_creates_an_owner_only_sorted_newline_terminated_file(
    tmp_path: Path,
) -> None:
    store = make_store(tmp_path)

    store.write({"b": 2, "a": 1})

    assert store.path.read_text(encoding="utf-8") == '{\n  "a": 1,\n  "b": 2\n}\n'
    assert mode_of(store.path) == 0o600
    assert mode_of(store.path.parent) == 0o700
    assert store.read() == {"a": 1, "b": 2}


@pytest.mark.unit
def test_the_next_write_tightens_looser_permissions(tmp_path: Path) -> None:
    store = make_store(tmp_path)
    store.write({"a": 1})
    store.path.chmod(0o644)
    store.path.parent.chmod(0o755)

    store.write({"a": 2})

    assert mode_of(store.path) == 0o600
    assert mode_of(store.path.parent) == 0o700


@pytest.mark.unit
def test_a_crash_before_the_replace_keeps_the_original_and_leaves_no_temp_file(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    store = make_store(tmp_path)
    store.write({"keep": "me"})
    original = store.path.read_bytes()

    def crash(*_arguments: object) -> None:
        message = "simulated crash"
        raise OSError(message)

    monkeypatch.setattr(store_module.os, "replace", crash)

    with pytest.raises(OSError, match="simulated crash"):
        store.write({"lost": "update"})

    assert store.path.read_bytes() == original
    assert sorted(path.name for path in store.path.parent.iterdir()) == ["data.json"]


@pytest.mark.unit
def test_the_lock_file_is_owner_only(tmp_path: Path) -> None:
    lock_path = tmp_path / "aoc-data" / ".tokens.lock"

    with exclusive_lock(path=lock_path, settings=LockSettings()):
        assert mode_of(lock_path) == 0o600


@pytest.mark.unit
def test_the_lock_is_released_after_normal_exit_and_after_an_error(
    tmp_path: Path,
) -> None:
    lock_path = tmp_path / "aoc-data" / ".tokens.lock"
    clock = FakeClock()
    quick = clock.settings(timeout=0.5, poll_interval=0.1)

    with exclusive_lock(path=lock_path, settings=quick):
        pass
    with exclusive_lock(path=lock_path, settings=quick):
        pass

    with (
        pytest.raises(RuntimeError, match=FAILURE),
        exclusive_lock(path=lock_path, settings=quick),
    ):
        raise RuntimeError(FAILURE)
    with exclusive_lock(path=lock_path, settings=quick):
        pass


@pytest.mark.unit
def test_a_held_lock_times_out_with_a_clear_error_and_no_real_waiting(
    tmp_path: Path,
) -> None:
    lock_path = tmp_path / "aoc-data" / ".tokens.lock"
    clock = FakeClock()
    waiting = clock.settings(timeout=1.0, poll_interval=0.25)

    with (
        exclusive_lock(path=lock_path, settings=LockSettings()),
        pytest.raises(LockTimeoutError) as raised,
        exclusive_lock(path=lock_path, settings=waiting),
    ):
        pass

    assert str(lock_path) in str(raised.value)
    assert "1" in str(raised.value)
    assert clock.sleeps == [0.25, 0.25, 0.25, 0.25]


@pytest.mark.unit
def test_the_default_lock_settings_wait_five_seconds() -> None:
    assert LockSettings().timeout == 5.0


@pytest.mark.unit
def test_repr_never_shows_the_contents(tmp_path: Path) -> None:
    store = make_store(tmp_path)
    store.write({"secret": "value"})

    assert "value" not in repr(store)
    assert "data.json" in repr(store)


@pytest.mark.unit
def test_written_json_is_valid_json(tmp_path: Path) -> None:
    store = make_store(tmp_path)
    store.write({"a": [1, 2, {"b": None}]})

    assert json.loads(store.path.read_text(encoding="utf-8")) == {
        "a": [1, 2, {"b": None}]
    }
