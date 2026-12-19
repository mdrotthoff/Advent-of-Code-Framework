"""Unit tests for the settings operations and the reload (FR-023, FR-025)."""

from __future__ import annotations

# Standard libraries
import json
import math
import stat
from typing import TYPE_CHECKING

# Third-party packages
import pytest
from hypothesis import HealthCheck, given
from hypothesis import settings as hyp_settings
from hypothesis import strategies as st

# Local application
from aoc_framework.site import settings as settings_module
from aoc_framework.site.errors import InvalidSettingError, SettingsFileDamagedError
from aoc_framework.site.identity import DEFAULT_CONTACT_EMAIL
from aoc_framework.site.settings import (
    CONFIG_FILENAME,
    clear_wait_limit,
    current_settings,
    reload_settings,
    set_contact_email,
    set_default_wait_limit,
    set_request_gap,
    set_wait_limit,
    wait_limit_for,
)
from aoc_framework.users.errors import (
    AccountNotRecordedError,
    DamagedTokenFileError,
    LockTimeoutError,
    UnknownUserError,
)
from aoc_framework.users.store import (
    LOCK_FILENAME,
    LockSettings,
    TokenStore,
    exclusive_lock,
)

if TYPE_CHECKING:
    from collections.abc import Callable
    from pathlib import Path

BAD_NUMBERS = [-1, -0.5, True, False, math.nan, math.inf, -math.inf, "5", None, [1]]
BAD_ADDRESSES = ["no-at-sign", "a b@example.org", "a(b)@example.org", 5, None]


def config_path(data_dir: Path) -> Path:
    """Return the path of ``config.json`` in the data folder."""
    return data_dir / CONFIG_FILENAME


def register(data_dir: Path, *names: str) -> None:
    """Register users (without tokens) in ``accounts.json``."""
    store = TokenStore(directory=data_dir)
    for name in names:
        store.add(name=name)


@pytest.mark.unit
@pytest.mark.parametrize(
    ("setter", "key", "value"),
    [
        (lambda: set_request_gap(seconds=0.5), "request_gap", 0.5),
        (lambda: set_default_wait_limit(seconds=30), "default_wait_limit", 30.0),
        (
            lambda: set_contact_email(address="me@example.org"),
            "contact_email",
            "me@example.org",
        ),
    ],
)
def test_a_setter_keeps_every_other_entry_and_writes_owner_only(
    configured_data_dir: Path,
    write_config: Callable[..., Path],
    setter: Callable[[], None],
    key: str,
    value: object,
) -> None:
    """Show that a setter keeps every other entry and writes owner only."""
    # Arrange
    write_config(configured_data_dir, request_gap=3.0, unknown_thing={"a": 1})

    # Act
    setter()

    # Assert
    data = json.loads(config_path(configured_data_dir).read_text())
    assert data[key] == value
    assert data["unknown_thing"] == {"a": 1}
    if key != "request_gap":
        assert data["request_gap"] == 3.0
    text = config_path(configured_data_dir).read_text()
    assert text.endswith("\n")
    assert list(data) == sorted(data)
    assert stat.S_IMODE(config_path(configured_data_dir).stat().st_mode) == 0o600


@pytest.mark.unit
def test_a_setter_applies_at_once_without_a_reload(configured_data_dir: Path) -> None:
    """Show that a setter applies at once without a reload."""
    # Act / Assert
    assert current_settings().request_gap == 2.0

    set_request_gap(seconds=7)
    set_default_wait_limit(seconds=9)
    set_contact_email(address="")

    after = current_settings()
    assert (after.request_gap, after.default_wait_limit, after.contact_email) == (
        7.0,
        9.0,
        "",
    )
    assert (
        json.loads(config_path(configured_data_dir).read_text())["contact_email"] == ""
    )


@pytest.mark.unit
def test_a_setter_creates_the_file_from_the_defaults_when_absent(
    configured_data_dir: Path,
) -> None:
    """Show that a setter creates the file from the defaults when absent."""
    # Act / Assert
    assert not config_path(configured_data_dir).exists()

    set_request_gap(seconds=4)

    assert json.loads(config_path(configured_data_dir).read_text()) == {
        "contact_email": DEFAULT_CONTACT_EMAIL,
        "default_wait_limit": 120.0,
        "request_gap": 4.0,
    }


@pytest.mark.unit
@pytest.mark.parametrize("value", BAD_NUMBERS)
@pytest.mark.parametrize("which", ["request_gap", "default_wait_limit"])
def test_an_invalid_number_is_refused_and_nothing_is_touched(
    configured_data_dir: Path,
    write_config: Callable[..., Path],
    which: str,
    value: object,
) -> None:
    """Show that an invalid number is refused and nothing is touched."""
    # Arrange
    path = write_config(configured_data_dir, request_gap=3.0)
    before = (path.read_bytes(), path.stat().st_mtime_ns)
    setter = set_request_gap if which == "request_gap" else set_default_wait_limit

    # Act / Assert
    with pytest.raises(InvalidSettingError) as caught:
        setter(seconds=value)  # type: ignore[arg-type]  # a wrong argument on purpose

    assert caught.value.setting == which
    assert (path.read_bytes(), path.stat().st_mtime_ns) == before


@pytest.mark.unit
@pytest.mark.parametrize("value", BAD_ADDRESSES)
def test_an_invalid_contact_is_refused_and_creates_no_file(
    configured_data_dir: Path, value: object
) -> None:
    """Show that an invalid contact is refused and creates no file."""
    # Act / Assert
    with pytest.raises(InvalidSettingError):
        set_contact_email(address=value)  # type: ignore[arg-type]  # a wrong argument on purpose

    assert not config_path(configured_data_dir).exists()


@pytest.mark.unit
@pytest.mark.parametrize(
    "content", [b"", b"{not json", b"[1, 2]", b"\xff\xfe\x00", b"null"]
)
def test_a_damaged_config_is_refused_and_left_as_it_was(
    configured_data_dir: Path, content: bytes
) -> None:
    """Show that a damaged config is refused and left as it was."""
    # Arrange
    path = config_path(configured_data_dir)
    path.write_bytes(content)
    before = (path.read_bytes(), path.stat().st_mtime_ns)

    # Act / Assert
    with pytest.raises(SettingsFileDamagedError):
        set_request_gap(seconds=1)

    assert (path.read_bytes(), path.stat().st_mtime_ns) == before


@pytest.mark.unit
def test_set_wait_limit_changes_one_account_and_applies_at_once(
    configured_data_dir: Path, write_account: Callable[..., Path]
) -> None:
    """Show that set wait limit changes one account and applies at once."""
    # Arrange
    register(configured_data_dir, "alice", "bob")
    write_account(configured_data_dir, "alice", "111", wait_limit=50)
    write_account(configured_data_dir, "bob", "222")

    # Act / Assert
    assert wait_limit_for(name="alice") == 50.0

    set_wait_limit(name="alice", seconds=75)
    set_wait_limit(name="bob", seconds=10)

    assert wait_limit_for(name="alice") == 75.0
    assert wait_limit_for(name="bob") == 10.0
    users = json.loads((configured_data_dir / "accounts.json").read_text())["accounts"]
    assert users["alice"] == {
        "token": "",
        "provider": "github",
        "account_name": "alice",
        "account_id": "111",
        "wait_limit": 75,
    }
    assert users["bob"]["wait_limit"] == 10


@pytest.mark.unit
def test_clear_wait_limit_falls_back_to_the_default_and_removes_the_field(
    configured_data_dir: Path, write_account: Callable[..., Path]
) -> None:
    """Show that clear wait limit falls back to the default and removes the field."""
    # Arrange
    register(configured_data_dir, "alice", "bob")
    write_account(configured_data_dir, "alice", "111", wait_limit=50)
    write_account(configured_data_dir, "bob", "222")

    # Act
    clear_wait_limit(name="alice")
    clear_wait_limit(name="bob")  # not set: harmless

    # Assert
    assert wait_limit_for(name="alice") == 120.0
    users = json.loads((configured_data_dir / "accounts.json").read_text())["accounts"]
    assert "wait_limit" not in users["alice"]
    assert "wait_limit" not in users["bob"]


@pytest.mark.unit
@pytest.mark.usefixtures("configured_data_dir")
@pytest.mark.parametrize("value", BAD_NUMBERS)
def test_an_invalid_account_limit_is_refused_before_the_user_is_checked(
    value: object,
) -> None:
    """Show that an invalid account limit is refused before the user is checked."""
    # Act / Assert
    with pytest.raises(InvalidSettingError) as caught:
        set_wait_limit(name="nobody", seconds=value)  # type: ignore[arg-type]  # a wrong argument on purpose

    assert caught.value.setting == "wait_limit"


@pytest.mark.unit
@pytest.mark.parametrize("operation", ["set", "clear"])
def test_an_unregistered_user_is_refused(
    configured_data_dir: Path, operation: str
) -> None:
    """Show that an unregistered user is refused."""
    # Arrange
    register(configured_data_dir, "alice")
    before = (configured_data_dir / "accounts.json").read_bytes()

    def act() -> None:
        if operation == "set":
            set_wait_limit(name="nobody", seconds=5)
        else:
            clear_wait_limit(name="nobody")

    # Act / Assert
    with pytest.raises(UnknownUserError):
        act()

    assert (configured_data_dir / "accounts.json").read_bytes() == before


@pytest.mark.unit
@pytest.mark.parametrize("operation", ["set", "clear"])
def test_a_registered_user_with_no_recorded_account_is_refused(
    configured_data_dir: Path, operation: str
) -> None:
    """Show that a registered user with no recorded account is refused."""
    # Arrange
    register(configured_data_dir, "alice")

    def act() -> None:
        if operation == "set":
            set_wait_limit(name="alice", seconds=5)
        else:
            clear_wait_limit(name="alice")

    # Act / Assert
    with pytest.raises(AccountNotRecordedError):
        act()


@pytest.mark.unit
def test_a_damaged_accounts_file_is_refused_and_left_as_it_was(
    configured_data_dir: Path,
) -> None:
    """Show that a damaged accounts file is refused and left as it was."""
    # Arrange
    register(configured_data_dir, "alice")
    path = configured_data_dir / "accounts.json"
    path.write_text("{broken", encoding="utf-8")

    # Act / Assert
    with pytest.raises(DamagedTokenFileError):
        set_wait_limit(name="alice", seconds=5)

    assert path.read_text() == "{broken"


@pytest.mark.unit
def test_a_hand_edit_is_seen_only_after_a_reload(
    configured_data_dir: Path,
    write_config: Callable[..., Path],
    write_account: Callable[..., Path],
) -> None:
    """Show that a hand edit is seen only after a reload."""
    # Arrange
    register(configured_data_dir, "alice")
    write_account(configured_data_dir, "alice", "111", wait_limit=50)

    # Act / Assert
    write_config(configured_data_dir, request_gap=3.0)
    assert current_settings().request_gap == 3.0

    write_config(configured_data_dir, request_gap=5.0, default_wait_limit=11)
    write_account(configured_data_dir, "alice", "111", wait_limit=60)
    set_contact_email(address="x@example.org")  # a setter does not re-read the files

    assert current_settings().request_gap == 3.0
    assert wait_limit_for(name="alice") == 50.0
    reloaded = reload_settings()
    assert (reloaded.request_gap, reloaded.default_wait_limit) == (5.0, 11.0)
    assert wait_limit_for(name="alice") == 60.0
    assert current_settings() == reloaded


@pytest.mark.unit
def test_a_reload_applies_the_fallback_to_unusable_values(
    configured_data_dir: Path, write_config: Callable[..., Path]
) -> None:
    """Show that a reload applies the fallback to unusable values."""
    # Arrange
    write_config(configured_data_dir, request_gap=3.0)

    # Act / Assert
    assert current_settings().request_gap == 3.0

    write_config(configured_data_dir, request_gap=-4)

    assert reload_settings().request_gap == 2.0


@pytest.mark.unit
@hyp_settings(
    suppress_health_check=[HealthCheck.function_scoped_fixture], max_examples=40
)
@pytest.mark.usefixtures("configured_data_dir")
@given(
    value=st.floats(min_value=0, max_value=1e9, allow_nan=False, allow_infinity=False)
)
def test_any_valid_number_round_trips(value: float) -> None:
    """Show that any valid number round trips."""
    # Act
    set_request_gap(seconds=value)

    # Assert
    assert reload_settings().request_gap == value


@pytest.mark.unit
@hyp_settings(
    suppress_health_check=[HealthCheck.function_scoped_fixture], max_examples=40
)
@given(
    value=st.one_of(
        st.floats(max_value=-1e-9, allow_nan=False),
        st.text(),
        st.booleans(),
        st.none(),
        st.just(math.nan),
    )
)
def test_any_invalid_value_leaves_the_file_bytes_identical(
    configured_data_dir: Path, value: object
) -> None:
    """Show that any invalid value leaves the file bytes identical."""
    # Arrange
    path = config_path(configured_data_dir)
    path.write_bytes(b'{"request_gap": 3.0}\n')

    # Act / Assert
    with pytest.raises(InvalidSettingError):
        set_request_gap(seconds=value)  # type: ignore[arg-type]  # a wrong argument on purpose

    assert path.read_bytes() == b'{"request_gap": 3.0}\n'


@pytest.mark.unit
def test_a_setter_that_cannot_get_the_lock_raises_and_changes_nothing(
    configured_data_dir: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Show that a setter whose lock times out raises and leaves the file alone."""
    # Arrange
    path = config_path(configured_data_dir)
    set_request_gap(seconds=1)
    before = path.read_bytes()
    short = LockSettings(timeout=0.05, poll_interval=0.01)
    monkeypatch.setattr(settings_module, "LOCK_SETTINGS", short)
    held = exclusive_lock(path=configured_data_dir / LOCK_FILENAME, settings=short)

    # Act / Assert
    with held, pytest.raises(LockTimeoutError):
        set_request_gap(seconds=5)

    assert path.read_bytes() == before


@pytest.mark.unit
def test_a_setter_whose_folder_cannot_be_made_private_raises_and_changes_nothing(
    configured_data_dir: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Show that a failure to make the folder private reaches the caller."""
    # Arrange
    path = config_path(configured_data_dir)
    set_request_gap(seconds=1)
    before = path.read_bytes()

    def refuse(**_kwargs: object) -> None:
        message = "read-only folder"
        raise OSError(message)

    monkeypatch.setattr(settings_module, "ensure_private_dir", refuse)

    # Act / Assert
    with pytest.raises(OSError, match="read-only folder"):
        set_request_gap(seconds=5)

    assert path.read_bytes() == before
