"""Program-level and per-account settings of the site interaction (FR-004, FR-012).

``config.json`` in the private data folder holds the request gap, the default wait
limit and the contact address; an account record in ``accounts.json`` may hold its own
``wait_limit``. A wait limit resolves in three layers: the account's own value, else
the default in ``config.json``, else the built-in default. A missing ``config.json`` is
created with the defaults the first time the settings are read (FR-024); an existing one
(valid, empty, damaged, or incomplete) is never created over, changed, or completed.
A value that is not usable is ignored with a warning that names the file and the key or
account and never quotes the value, and the built-in default applies to that value.

The settings are read once per data folder and cached; :func:`reload_settings` drops
the cache and reads again (the explicit reload of FR-023). The setters (FR-025)
validate first, change one value in the file under the shared lock, keep every other
entry, and apply the change in the running program at once.
"""

from __future__ import annotations

# Standard libraries
import json
import logging
import math
import threading
from dataclasses import dataclass, replace
from typing import TYPE_CHECKING, cast

# Third-party packages
# None
# Local application
from aoc_framework.private_files import ensure_private_dir, write_private_atomic
from aoc_framework.site.errors import InvalidSettingError, SettingsFileDamagedError
from aoc_framework.site.identity import DEFAULT_CONTACT_EMAIL, is_valid_contact
from aoc_framework.users import paths, registry
from aoc_framework.users.accounts import FILENAME as ACCOUNTS_FILE
from aoc_framework.users.errors import (
    DamagedTokenFileError,
    LockTimeoutError,
    UnknownUserError,
)
from aoc_framework.users.store import (
    LOCK_FILENAME,
    AccountStore,
    LockSettings,
    exclusive_lock,
)

if TYPE_CHECKING:
    from collections.abc import Callable, Mapping
    from pathlib import Path

logger = logging.getLogger(__name__)

CONFIG_FILENAME = paths.CONFIG_FILENAME
DEFAULT_REQUEST_GAP = 2.0
DEFAULT_WAIT_LIMIT = 120.0
LOCK_SETTINGS = LockSettings()
_MISSING = object()


@dataclass(frozen=True)
class SiteSettings:
    """The program-level settings of the site interaction.

    Attributes:
        request_gap: The minimum number of seconds between two requests.
        default_wait_limit: The wait limit of an account that sets none, in seconds.
        contact_email: The contact address in the identification, or empty.
    """

    request_gap: float
    default_wait_limit: float
    contact_email: str


DEFAULTS = SiteSettings(
    request_gap=DEFAULT_REQUEST_GAP,
    default_wait_limit=DEFAULT_WAIT_LIMIT,
    contact_email=DEFAULT_CONTACT_EMAIL,
)


@dataclass(frozen=True)
class _Loaded:
    """What one data folder holds: the settings and the accounts' own wait limits."""

    settings: SiteSettings
    account_limits: dict[str, float]


_CACHE: dict[Path, _Loaded] = {}
_CACHE_LOCK = threading.Lock()


def is_valid_seconds(value: object) -> bool:
    """Tell whether ``value`` is a usable number of seconds.

    Args:
        value: A value read from a settings file or offered to a setter.

    Returns:
        ``True`` for a JSON number (not a boolean) that is finite and not negative.
    """
    return (
        isinstance(value, int | float)
        and not isinstance(value, bool)
        and math.isfinite(value)
        and value >= 0
    )


def default_values() -> dict[str, object]:
    """Return the three program-level settings with their default values."""
    return {
        "contact_email": DEFAULTS.contact_email,
        "default_wait_limit": DEFAULTS.default_wait_limit,
        "request_gap": DEFAULTS.request_gap,
    }


def config_text(data: Mapping[str, object]) -> str:
    """Return ``data`` in the form in which ``config.json`` is always written."""
    return json.dumps(data, indent=2, sort_keys=True) + "\n"


def defaults_text() -> str:
    """Return the text of a freshly created ``config.json``."""
    return config_text(data=default_values())


def _pick_number(data: dict[str, object], key: str, default: float) -> float:
    """Return a valid number from ``data[key]``, else ``default`` with a warning."""
    if key not in data:
        return default
    value = data[key]
    if is_valid_seconds(value=value):
        return float(cast("float", value))
    logger.warning(
        "ignoring the unusable value of %s in %s; using the default",
        key,
        CONFIG_FILENAME,
    )
    return default


def _pick_contact(data: dict[str, object]) -> str:
    """Return a valid contact from the data, else the default with a warning."""
    key = "contact_email"
    if key not in data:
        return DEFAULTS.contact_email
    value = data[key]
    if isinstance(value, str) and is_valid_contact(address=value):
        return value
    logger.warning(
        "ignoring the unusable value of %s in %s; using the default",
        key,
        CONFIG_FILENAME,
    )
    return DEFAULTS.contact_email


def _parse_config(raw: str) -> SiteSettings:
    """Turn the text of ``config.json`` into settings, falling back per value."""
    try:
        data = json.loads(raw)
    except json.JSONDecodeError:
        data = None
    if not isinstance(data, dict):
        logger.warning(
            "the settings file %s is damaged; using the defaults", CONFIG_FILENAME
        )
        return DEFAULTS
    return SiteSettings(
        request_gap=_pick_number(
            data=data, key="request_gap", default=DEFAULT_REQUEST_GAP
        ),
        default_wait_limit=_pick_number(
            data=data, key="default_wait_limit", default=DEFAULT_WAIT_LIMIT
        ),
        contact_email=_pick_contact(data=data),
    )


def _load_config(path: Path) -> object:
    """Read ``config.json``: the settings, or ``_MISSING`` when there is no file."""
    try:
        raw = path.read_text(encoding="utf-8")
    except FileNotFoundError:
        return _MISSING
    except (OSError, UnicodeDecodeError):
        logger.warning(
            "the settings file %s is unreadable; using the defaults", path.name
        )
        return DEFAULTS
    return _parse_config(raw=raw)


def _create_defaults(directory: Path) -> None:
    """Create ``config.json`` with the defaults unless a file appeared meanwhile."""
    path = directory / CONFIG_FILENAME
    try:
        with exclusive_lock(path=directory / LOCK_FILENAME, settings=LOCK_SETTINGS):
            if not path.exists():  # another program may have created it just now
                write_private_atomic(path=path, text=defaults_text())
    except (OSError, LockTimeoutError):
        logger.warning("could not create %s; using the defaults", CONFIG_FILENAME)


def _read_config(directory: Path) -> SiteSettings:
    """Read the program-level settings, creating the file with defaults if absent."""
    path = directory / CONFIG_FILENAME
    loaded = _load_config(path=path)
    if loaded is _MISSING:
        _create_defaults(directory=directory)
        loaded = _load_config(path=path)
    return DEFAULTS if loaded is _MISSING else cast("SiteSettings", loaded)


def _read_account_limits(directory: Path) -> dict[str, float]:
    """Read the accounts' own wait limits, ignoring unusable ones with a warning."""
    try:
        records = AccountStore(directory=directory).read()
    except DamagedTokenFileError:
        logger.warning(
            "the account file %s is damaged; using the defaults", ACCOUNTS_FILE
        )
        return {}
    limits: dict[str, float] = {}
    for name, record in records.items():
        if "wait_limit" not in record:
            continue
        value = record["wait_limit"]
        if is_valid_seconds(value=value):
            limits[name] = float(cast("float", value))
        else:
            logger.warning(
                "ignoring the unusable wait_limit of account %r in %s; "
                "using the default",
                name,
                ACCOUNTS_FILE,
            )
    return limits


def _ensure(directory: Path) -> _Loaded:
    """Return the cached entry of ``directory``, reading it first if needed.

    The caller holds ``_CACHE_LOCK``.
    """
    if directory not in _CACHE:
        _CACHE[directory] = _Loaded(
            settings=_read_config(directory=directory),
            account_limits=_read_account_limits(directory=directory),
        )
    return _CACHE[directory]


def _loaded() -> _Loaded:
    """Return the cached settings of the current data folder, reading them once."""
    directory = paths.data_dir()
    with _CACHE_LOCK:
        return _ensure(directory=directory)


def current_settings() -> SiteSettings:
    """Return the program-level settings of the current data folder.

    The first call reads ``config.json`` (creating it with the defaults when it is
    absent); later calls return the same values until the cache is dropped.

    Returns:
        The request gap, the default wait limit, and the contact address.
    """
    return _loaded().settings


def wait_limit_for(name: str) -> float:
    """Return the wait limit that applies to a user.

    Args:
        name: The user's local name.

    Returns:
        The account's own limit, else the default in ``config.json``, else 120 seconds.
    """
    loaded = _loaded()
    return loaded.account_limits.get(name, loaded.settings.default_wait_limit)


def reset_settings_cache() -> None:
    """Drop the cached settings so the next read starts from the files again."""
    with _CACHE_LOCK:
        _CACHE.clear()


def reload_settings() -> SiteSettings:
    """Read both settings files again, replacing everything that was cached.

    Returns:
        The program-level settings now in force.
    """
    reset_settings_cache()
    return current_settings()


def _read_raw_config(path: Path) -> dict[str, object]:
    """Read ``config.json`` for a change: defaults when absent, an error if damaged.

    Raises:
        SettingsFileDamagedError: If the file exists but is damaged.
    """
    try:
        raw = path.read_text(encoding="utf-8")
    except FileNotFoundError:
        return json.loads(defaults_text())
    except (OSError, UnicodeDecodeError):
        raise SettingsFileDamagedError(path=path.name) from None
    try:
        data = json.loads(raw)
    except json.JSONDecodeError:
        data = None
    if not isinstance(data, dict):
        raise SettingsFileDamagedError(path=path.name)
    return data


def _set_config_key(key: str, value: object, directory: Path) -> None:
    """Change one key of ``config.json`` under the lock, keeping every other entry."""
    path = directory / CONFIG_FILENAME
    ensure_private_dir(path=directory)
    with exclusive_lock(path=directory / LOCK_FILENAME, settings=LOCK_SETTINGS):
        data = _read_raw_config(path=path)
        data[key] = value
        write_private_atomic(path=path, text=config_text(data=data))


def _change_program_setting(
    key: str,
    value: float | str,
    apply: Callable[[SiteSettings], SiteSettings],
) -> None:
    """Write one program-level value, then apply just that value in this program."""
    directory = paths.data_dir()
    _set_config_key(key=key, value=value, directory=directory)
    with _CACHE_LOCK:
        entry = _ensure(directory=directory)
        _CACHE[directory] = replace(entry, settings=apply(entry.settings))


def _checked_seconds(setting: str, value: object) -> float:
    """Return ``value`` as a float, or raise for a number that is not usable.

    Raises:
        InvalidSettingError: If ``value`` is not a usable number of seconds.
    """
    if not is_valid_seconds(value=value):
        raise InvalidSettingError(setting=setting, value=value)
    return float(cast("float", value))


def set_request_gap(seconds: float) -> None:
    """Change the minimum gap between requests, in ``config.json``, at once.

    Args:
        seconds: A finite number of seconds, not negative.

    Raises:
        InvalidSettingError: If the value is not usable (nothing is touched).
        SettingsFileDamagedError: If ``config.json`` is damaged (left as it is).
        LockTimeoutError: If the shared lock could not be taken in time.
    """
    value = _checked_seconds(setting="request_gap", value=seconds)
    _change_program_setting(
        key="request_gap",
        value=value,
        apply=lambda current: replace(current, request_gap=value),
    )


def set_default_wait_limit(seconds: float) -> None:
    """Change the wait limit for accounts that set none, in ``config.json``, at once.

    Args:
        seconds: A finite number of seconds, not negative.

    Raises:
        InvalidSettingError: If the value is not usable (nothing is touched).
        SettingsFileDamagedError: If ``config.json`` is damaged (left as it is).
        LockTimeoutError: If the shared lock could not be taken in time.
    """
    value = _checked_seconds(setting="default_wait_limit", value=seconds)
    _change_program_setting(
        key="default_wait_limit",
        value=value,
        apply=lambda current: replace(current, default_wait_limit=value),
    )


def set_contact_email(address: str) -> None:
    """Change the contact address sent with requests, in ``config.json``, at once.

    Args:
        address: A simple ``local@domain`` address, or empty to send none.

    Raises:
        InvalidSettingError: If the address is not usable (nothing is touched).
        SettingsFileDamagedError: If ``config.json`` is damaged (left as it is).
        LockTimeoutError: If the shared lock could not be taken in time.
    """
    if not isinstance(address, str) or not is_valid_contact(address=address):
        raise InvalidSettingError(setting="contact_email", value=address)
    _change_program_setting(
        key="contact_email",
        value=address,
        apply=lambda current: replace(current, contact_email=address),
    )


def _change_account_limit(name: str, seconds: float | None) -> None:
    """Write (or remove) one account's limit, then apply it in this program.

    Raises:
        UnknownUserError: If no such user is registered.
    """
    known = registry.token_store().names()
    if name not in known:
        raise UnknownUserError(name=name, known=known)
    directory = paths.data_dir()
    registry.account_store().set_wait_limit(name=name, seconds=seconds)
    with _CACHE_LOCK:
        limits = _ensure(directory=directory).account_limits
        if seconds is None:
            limits.pop(name, None)
        else:
            limits[name] = seconds


def set_wait_limit(name: str, seconds: float) -> None:
    """Give one account its own wait limit, in ``accounts.json``, at once.

    Args:
        name: The user's local name.
        seconds: A finite number of seconds, not negative.

    Raises:
        InvalidSettingError: If the value is not usable (nothing is touched).
        UnknownUserError: If the user is not registered.
        AccountNotRecordedError: If the user has no recorded account yet.
        DamagedTokenFileError: If the account file is damaged (left as it is).
        LockTimeoutError: If the shared lock could not be taken in time.
    """
    value = _checked_seconds(setting="wait_limit", value=seconds)
    _change_account_limit(name=name, seconds=value)


def clear_wait_limit(name: str) -> None:
    """Remove an account's own wait limit so the default applies, at once.

    Args:
        name: The user's local name.

    Raises:
        UnknownUserError: If the user is not registered.
        AccountNotRecordedError: If the user has no recorded account yet.
        DamagedTokenFileError: If the account file is damaged (left as it is).
        LockTimeoutError: If the shared lock could not be taken in time.
    """
    _change_account_limit(name=name, seconds=None)
