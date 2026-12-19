"""Unit tests for reading, resolving and creating the settings (FR-004, FR-024)."""

from __future__ import annotations

# Standard libraries
import json
import logging
import math
import stat
from typing import TYPE_CHECKING

# Third-party packages
import pytest
from hypothesis import given
from hypothesis import strategies as st

# Local application
from aoc_framework.site import settings as settings_module
from aoc_framework.site.identity import DEFAULT_CONTACT_EMAIL
from aoc_framework.site.settings import (
    CONFIG_FILENAME,
    DEFAULT_REQUEST_GAP,
    DEFAULT_WAIT_LIMIT,
    SiteSettings,
    current_settings,
    is_valid_seconds,
    reset_settings_cache,
    wait_limit_for,
)
from aoc_framework.users import paths
from aoc_framework.users.errors import DataFolderNotFoundError
from aoc_framework.users.store import LOCK_FILENAME, LockSettings, exclusive_lock

if TYPE_CHECKING:
    from collections.abc import Callable
    from pathlib import Path

DEFAULTS = SiteSettings(
    request_gap=DEFAULT_REQUEST_GAP,
    default_wait_limit=DEFAULT_WAIT_LIMIT,
    contact_email=DEFAULT_CONTACT_EMAIL,
)
SECRET = "SECRET-BAD-VALUE-123"
LOGGER = "aoc_framework.site.settings"


def messages(caplog: pytest.LogCaptureFixture) -> list[str]:
    """Return the warning texts logged by the settings reader."""
    return [
        r.getMessage()
        for r in caplog.records
        if r.name == LOGGER and r.levelno >= logging.WARNING
    ]


@pytest.mark.unit
def test_the_built_in_defaults_are_the_documented_ones() -> None:
    """Show that the built in defaults are the documented ones."""
    # Act / Assert
    assert (DEFAULT_REQUEST_GAP, DEFAULT_WAIT_LIMIT) == (2.0, 120.0)
    assert DEFAULT_CONTACT_EMAIL == "drotthoff@gmail.com"
    assert CONFIG_FILENAME == "config.json"


@pytest.mark.unit
@pytest.mark.parametrize("value", [0, 0.0, 1, 2.5, 120, 1e6])
def test_numbers_that_are_finite_and_not_negative_are_valid(value: float) -> None:
    """Show that numbers that are finite and not negative are valid."""
    # Act / Assert
    assert is_valid_seconds(value=value)


@pytest.mark.unit
@pytest.mark.parametrize(
    "value",
    [True, False, -1, -0.001, math.nan, math.inf, -math.inf, "5", None, [1], {}],
)
def test_everything_else_is_not_a_valid_number_of_seconds(value: object) -> None:
    """Show that everything else is not a valid number of seconds."""
    # Act / Assert
    assert not is_valid_seconds(value=value)


@pytest.mark.unit
@given(value=st.floats(min_value=0, max_value=1e9, allow_nan=False))
def test_any_generated_non_negative_finite_float_is_valid(value: float) -> None:
    """Show that any generated non negative finite float is valid."""
    # Act / Assert
    assert is_valid_seconds(value=value)


@pytest.mark.unit
@given(value=st.floats(max_value=-1e-9, allow_nan=False, allow_infinity=False))
def test_any_generated_negative_float_is_not_valid(value: float) -> None:
    """Show that any generated negative float is not valid."""
    # Act / Assert
    assert not is_valid_seconds(value=value)


@pytest.mark.unit
def test_a_missing_file_is_created_with_the_defaults_owner_only(
    configured_data_dir: Path,
) -> None:
    """Show that a missing file is created with the defaults owner only."""
    # Act / Assert
    assert current_settings() == DEFAULTS

    path = configured_data_dir / CONFIG_FILENAME
    text = path.read_text(encoding="utf-8")
    assert json.loads(text) == {
        "contact_email": DEFAULT_CONTACT_EMAIL,
        "default_wait_limit": 120.0,
        "request_gap": 2.0,
    }
    assert text.endswith("}\n")
    assert text.index('"contact_email"') < text.index('"request_gap"')  # sorted keys
    assert stat.S_IMODE(path.stat().st_mode) == 0o600
    assert stat.S_IMODE(configured_data_dir.stat().st_mode) == 0o700


@pytest.mark.unit
def test_a_valid_file_is_read_and_left_untouched(
    configured_data_dir: Path, write_config: Callable[..., Path]
) -> None:
    """Show that a valid file is read and left untouched."""
    # Arrange
    path = write_config(
        configured_data_dir, request_gap=3.5, default_wait_limit=30, contact_email=""
    )
    before = (path.read_bytes(), path.stat().st_mtime_ns)

    # Act
    settings = current_settings()

    # Assert
    assert settings == SiteSettings(
        request_gap=3.5, default_wait_limit=30.0, contact_email=""
    )
    assert (path.read_bytes(), path.stat().st_mtime_ns) == before


@pytest.mark.unit
@pytest.mark.parametrize(
    "content",
    [b"", b"   \n", b"{ not json", b"[1, 2]", b'"text"', b"\xff\xfe\x00", b"null"],
)
def test_an_unusable_file_is_never_changed_and_gives_the_defaults(
    configured_data_dir: Path, caplog: pytest.LogCaptureFixture, content: bytes
) -> None:
    """Show that an unusable file is never changed and gives the defaults."""
    # Arrange
    path = configured_data_dir / CONFIG_FILENAME
    path.write_bytes(content)
    before = (path.read_bytes(), path.stat().st_mtime_ns)

    # Act
    with caplog.at_level(logging.WARNING):
        settings = current_settings()

    # Assert
    assert settings == DEFAULTS
    assert (path.read_bytes(), path.stat().st_mtime_ns) == before
    assert any(CONFIG_FILENAME in message for message in messages(caplog))


@pytest.mark.unit
def test_an_incomplete_file_is_not_completed_and_missing_keys_use_the_defaults(
    configured_data_dir: Path, write_config: Callable[..., Path]
) -> None:
    """Show that an incomplete file is not completed and missing keys use defaults."""
    # Arrange
    path = write_config(configured_data_dir, request_gap=7)
    before = path.read_bytes()

    # Act
    settings = current_settings()

    # Assert
    assert settings == SiteSettings(
        request_gap=7.0,
        default_wait_limit=DEFAULT_WAIT_LIMIT,
        contact_email=DEFAULT_CONTACT_EMAIL,
    )
    assert path.read_bytes() == before


@pytest.mark.unit
def test_a_bad_value_falls_back_for_that_key_only_with_a_content_free_warning(
    configured_data_dir: Path,
    write_config: Callable[..., Path],
    caplog: pytest.LogCaptureFixture,
) -> None:
    """Show that a bad value falls back for its key only, with a quiet warning."""
    # Arrange
    write_config(
        configured_data_dir,
        request_gap=SECRET,
        default_wait_limit=45,
        contact_email="a b@c.org",
    )

    # Act
    with caplog.at_level(logging.WARNING):
        settings = current_settings()

    # Assert
    assert settings == SiteSettings(
        request_gap=DEFAULT_REQUEST_GAP,
        default_wait_limit=45.0,
        contact_email=DEFAULT_CONTACT_EMAIL,
    )
    warned = messages(caplog)
    assert any("request_gap" in m for m in warned)
    assert any("contact_email" in m for m in warned)
    assert not any(SECRET in m or "a b@c.org" in m for m in warned)
    assert all(CONFIG_FILENAME in m for m in warned)


@pytest.mark.unit
def test_a_file_that_cannot_be_created_warns_and_uses_the_defaults(
    configured_data_dir: Path,
    caplog: pytest.LogCaptureFixture,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Show that a file that cannot be created warns and uses the defaults."""

    # Arrange
    def refuse(**_kwargs: object) -> int:
        message = "disk full"
        raise OSError(message)

    monkeypatch.setattr("aoc_framework.site.settings.write_private_atomic", refuse)

    # Act
    with caplog.at_level(logging.WARNING):
        settings = current_settings()

    # Assert
    assert settings == DEFAULTS
    assert not (configured_data_dir / CONFIG_FILENAME).exists()
    warned = messages(caplog)
    assert any(CONFIG_FILENAME in message for message in warned)
    assert not any("disk full" in message for message in warned)


@pytest.mark.unit
def test_the_wait_limit_resolves_account_then_default_then_built_in(
    configured_data_dir: Path,
    write_config: Callable[..., Path],
    write_account: Callable[..., Path],
) -> None:
    """Show that the wait limit resolves account then default then built in."""
    # Arrange
    write_config(configured_data_dir, default_wait_limit=90)
    write_account(configured_data_dir, "casey", "1111111", wait_limit=30)
    write_account(configured_data_dir, "robin", "2222222")

    # Act / Assert
    assert wait_limit_for(name="casey") == 30.0
    assert wait_limit_for(name="robin") == 90.0
    assert wait_limit_for(name="nobody") == 90.0


@pytest.mark.unit
def test_with_no_default_in_the_file_the_built_in_limit_is_last(
    configured_data_dir: Path, write_config: Callable[..., Path]
) -> None:
    """Show that with no default in the file the built in limit is last."""
    # Arrange
    write_config(configured_data_dir, request_gap=1)

    # Act / Assert
    assert wait_limit_for(name="casey") == DEFAULT_WAIT_LIMIT


@pytest.mark.unit
@pytest.mark.parametrize("bad", [SECRET, -5, True, None, [3], math.inf])
def test_a_bad_account_limit_falls_to_the_next_layer_for_that_account_only(
    configured_data_dir: Path,
    write_config: Callable[..., Path],
    write_account: Callable[..., Path],
    caplog: pytest.LogCaptureFixture,
    bad: object,
) -> None:
    """Show that a bad account limit falls to the next layer for that account only."""
    # Arrange
    write_config(configured_data_dir, default_wait_limit=90)
    write_account(configured_data_dir, "casey", "1111111", wait_limit=bad)
    write_account(configured_data_dir, "robin", "2222222", wait_limit=15)
    if bad is None:  # None means "no field" for the helper: write it explicitly
        accounts = configured_data_dir / "accounts.json"
        document = json.loads(accounts.read_text(encoding="utf-8"))
        document["accounts"]["casey"]["wait_limit"] = None
        accounts.write_text(json.dumps(document), encoding="utf-8")

    # Act
    with caplog.at_level(logging.WARNING):
        casey = wait_limit_for(name="casey")
        robin = wait_limit_for(name="robin")

    # Assert
    assert (casey, robin) == (90.0, 15.0)
    warned = messages(caplog)
    assert any("casey" in m and "accounts.json" in m for m in warned)
    assert not any(SECRET in m for m in warned)
    assert not any("robin" in m for m in warned)


@pytest.mark.unit
def test_a_damaged_accounts_file_gives_the_defaults_and_a_warning(
    configured_data_dir: Path, caplog: pytest.LogCaptureFixture
) -> None:
    """Show that a damaged accounts file gives the defaults and a warning."""
    # Arrange
    (configured_data_dir / "accounts.json").write_text("{ broken", encoding="utf-8")

    # Act
    with caplog.at_level(logging.WARNING):
        limit = wait_limit_for(name="casey")

    # Assert
    assert limit == DEFAULT_WAIT_LIMIT
    assert any("accounts.json" in message for message in messages(caplog))
    assert (configured_data_dir / "accounts.json").read_text() == "{ broken"


@pytest.mark.unit
def test_the_settings_are_read_once_until_the_cache_is_dropped(
    configured_data_dir: Path, write_config: Callable[..., Path]
) -> None:
    """Show that the settings are read once until the cache is dropped."""
    # Arrange
    write_config(configured_data_dir, request_gap=3)

    # Act / Assert
    assert current_settings().request_gap == 3.0

    write_config(configured_data_dir, request_gap=9)

    assert current_settings().request_gap == 3.0  # not re-read
    reset_settings_cache()
    assert current_settings().request_gap == 9.0


@pytest.mark.unit
def test_each_data_folder_has_its_own_cached_settings(
    tmp_path: Path,
    write_config: Callable[..., Path],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Show that each data folder has its own cached settings."""
    # No explicit configuration here: the variable is the choice, and it may change.

    # Arrange
    one = tmp_path / "one"
    other = tmp_path / "other"
    for folder, gap in ((one, 3), (other, 8)):
        folder.mkdir()
        write_config(folder, request_gap=gap)

    monkeypatch.setenv("AOC_FRAMEWORK_DATA_DIR", str(one))
    first = current_settings().request_gap
    monkeypatch.setenv("AOC_FRAMEWORK_DATA_DIR", str(other))

    # Act
    second = current_settings().request_gap

    # Assert
    assert (first, second) == (3.0, 8.0)


@pytest.mark.unit
def test_creating_the_defaults_never_writes_over_a_file_that_appeared_meanwhile(
    configured_data_dir: Path,
) -> None:
    """Show that creating the defaults never overwrites a file that appeared."""
    # Arrange
    from aoc_framework.site import settings  # noqa: PLC0415  # imported when the test runs

    path = configured_data_dir / CONFIG_FILENAME
    path.write_text("created by another program\n", encoding="utf-8")

    # Act
    settings._create_defaults(directory=configured_data_dir)

    # Assert
    assert path.read_text(encoding="utf-8") == "created by another program\n"


@pytest.mark.unit
def test_a_held_lock_while_creating_the_defaults_warns_and_uses_them(
    configured_data_dir: Path,
    caplog: pytest.LogCaptureFixture,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Show that a lock that cannot be taken while creating the defaults is no error."""
    # Arrange
    short = LockSettings(timeout=0.05, poll_interval=0.01)
    monkeypatch.setattr(settings_module, "LOCK_SETTINGS", short)
    held = exclusive_lock(path=configured_data_dir / LOCK_FILENAME, settings=short)

    # Act
    with held, caplog.at_level(logging.WARNING):
        settings = current_settings()

    # Assert
    assert settings == DEFAULTS
    assert not (configured_data_dir / CONFIG_FILENAME).exists()
    assert any("could not create" in text for text in messages(caplog))


@pytest.mark.unit
def test_reading_the_settings_with_no_data_folder_raises_and_creates_nothing(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Show that no data folder stops the settings read."""
    # Arrange
    monkeypatch.setattr(paths, "_CONFIGURED", None)
    monkeypatch.delenv(paths.ENV_FRAMEWORK_DATA_DIR, raising=False)
    monkeypatch.setattr(paths, "find_checkout_root", lambda _start=None: None)
    before = sorted(tmp_path.rglob("*"))

    # Act / Assert
    with pytest.raises(DataFolderNotFoundError):
        current_settings()

    assert sorted(tmp_path.rglob("*")) == before
