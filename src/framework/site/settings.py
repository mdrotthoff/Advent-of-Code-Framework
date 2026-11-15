"""Program-level and per-account settings of the site interaction (FR-004, FR-012).

``config.json`` in the private data folder holds the request gap, the default wait
limit and the contact address; an account record in ``users.json`` may hold its own
``wait_limit``. A wait limit resolves in three layers: the account's own value, else
the default in ``config.json``, else the built-in default. A missing ``config.json`` is
created with the defaults the first time the settings are read (FR-024); an existing one
(valid, empty, damaged, or incomplete) is never created over, changed, or completed.
A value that is not usable is ignored with a warning that names the file and the key or
account and never quotes the value, and the built-in default applies to that value.

The settings are read once per data folder and cached; :func:`reset_settings_cache`
drops the cache (the explicit reload of FR-023).
"""

import json
import logging
import math
import threading
from dataclasses import dataclass
from typing import TYPE_CHECKING, cast

from framework.private_files import write_private_atomic
from framework.site.identity import DEFAULT_CONTACT_EMAIL, is_valid_contact
from framework.users import paths
from framework.users.errors import DamagedTokenFileError, LockTimeoutError
from framework.users.store import (
    ACCOUNTS_FILENAME,
    LOCK_FILENAME,
    AccountStore,
    LockSettings,
    exclusive_lock,
)

if TYPE_CHECKING:
    from pathlib import Path

log = logging.getLogger(__name__)

CONFIG_FILENAME = "config.json"
DEFAULT_REQUEST_GAP = 2.0
DEFAULT_WAIT_LIMIT = 120.0
LOCK_SETTINGS = LockSettings()
_MISSING = object()


@dataclass(frozen=True)
class SiteSettings:
    """The program-level settings of the site interaction."""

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


def _defaults_text() -> str:
    """Return the text of a freshly created ``config.json``."""
    data = {
        "contact_email": DEFAULTS.contact_email,
        "default_wait_limit": DEFAULTS.default_wait_limit,
        "request_gap": DEFAULTS.request_gap,
    }
    return json.dumps(data, indent=2, sort_keys=True) + "\n"


def _pick_number(*, data: dict[str, object], key: str, default: float) -> float:
    """Return a valid number from ``data[key]``, else ``default`` with a warning."""
    if key not in data:
        return default
    value = data[key]
    if is_valid_seconds(value):
        return float(cast("float", value))
    log.warning(
        "ignoring the unusable value of %s in %s; using the default",
        key,
        CONFIG_FILENAME,
    )
    return default


def _pick_contact(*, data: dict[str, object]) -> str:
    """Return a valid contact from the data, else the default with a warning."""
    key = "contact_email"
    if key not in data:
        return DEFAULTS.contact_email
    value = data[key]
    if isinstance(value, str) and is_valid_contact(address=value):
        return value
    log.warning(
        "ignoring the unusable value of %s in %s; using the default",
        key,
        CONFIG_FILENAME,
    )
    return DEFAULTS.contact_email


def _parse_config(*, raw: str) -> SiteSettings:
    """Turn the text of ``config.json`` into settings, falling back per value."""
    try:
        data = json.loads(raw)
    except json.JSONDecodeError:
        data = None
    if not isinstance(data, dict):
        log.warning(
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


def _load_config(*, path: Path) -> object:
    """Read ``config.json``: the settings, or ``_MISSING`` when there is no file."""
    try:
        raw = path.read_text(encoding="utf-8")
    except FileNotFoundError:
        return _MISSING
    except OSError, UnicodeDecodeError:
        log.warning("the settings file %s is unreadable; using the defaults", path.name)
        return DEFAULTS
    return _parse_config(raw=raw)


def _create_defaults(*, directory: Path) -> None:
    """Create ``config.json`` with the defaults unless a file appeared meanwhile."""
    path = directory / CONFIG_FILENAME
    try:
        with exclusive_lock(path=directory / LOCK_FILENAME, settings=LOCK_SETTINGS):
            if not path.exists():  # another program may have created it just now
                write_private_atomic(path=path, text=_defaults_text())
    except OSError, LockTimeoutError:
        log.warning("could not create %s; using the defaults", CONFIG_FILENAME)


def _read_config(*, directory: Path) -> SiteSettings:
    """Read the program-level settings, creating the file with defaults if absent."""
    path = directory / CONFIG_FILENAME
    loaded = _load_config(path=path)
    if loaded is _MISSING:
        _create_defaults(directory=directory)
        loaded = _load_config(path=path)
    return DEFAULTS if loaded is _MISSING else cast("SiteSettings", loaded)


def _read_account_limits(*, directory: Path) -> dict[str, float]:
    """Read the accounts' own wait limits, ignoring unusable ones with a warning."""
    try:
        records = AccountStore(directory=directory).read()
    except DamagedTokenFileError:
        log.warning(
            "the users file %s is damaged; using the defaults", ACCOUNTS_FILENAME
        )
        return {}
    limits: dict[str, float] = {}
    for name, record in records.items():
        if "wait_limit" not in record:
            continue
        value = record["wait_limit"]
        if is_valid_seconds(value):
            limits[name] = float(cast("float", value))
        else:
            log.warning(
                "ignoring the unusable wait_limit of account %r in %s; "
                "using the default",
                name,
                ACCOUNTS_FILENAME,
            )
    return limits


def _loaded() -> _Loaded:
    """Return the cached settings of the current data folder, reading them once."""
    directory = paths.data_dir()
    with _CACHE_LOCK:
        if directory not in _CACHE:
            _CACHE[directory] = _Loaded(
                settings=_read_config(directory=directory),
                account_limits=_read_account_limits(directory=directory),
            )
        return _CACHE[directory]


def current_settings() -> SiteSettings:
    """Return the program-level settings of the current data folder.

    The first call reads ``config.json`` (creating it with the defaults when it is
    absent); later calls return the same values until the cache is dropped.

    Returns:
        The request gap, the default wait limit, and the contact address.
    """
    return _loaded().settings


def wait_limit_for(*, name: str) -> float:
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
