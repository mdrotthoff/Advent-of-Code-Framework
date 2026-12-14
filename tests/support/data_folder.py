"""The data folder and the account files of one test."""

from __future__ import annotations

# Standard libraries
import hashlib
import json
import sys
from dataclasses import dataclass, field
from typing import TYPE_CHECKING

# Third-party packages
import pytest

# Local application
from aoc_framework.users import paths
from aoc_framework.users.paths import configure_aocd
from tests.support.isolation import FRAMEWORK_ENV_VAR

if TYPE_CHECKING:
    from collections.abc import Callable, Generator, Mapping
    from pathlib import Path


__all__ = [
    "aoc_data_dir",
    "configured_data_dir",
    "fast_thread_switching",
    "legacy_files",
    "no_data_folder",
    "read_accounts",
    "write_account",
    "write_accounts",
    "write_config",
]


@pytest.fixture
def aoc_data_dir(tmp_path: Path) -> Path:
    """Return an empty temporary directory standing in for ``aoc-data/``."""
    path = tmp_path / "aoc-data"
    path.mkdir()
    return path


@pytest.fixture
def no_data_folder(monkeypatch: pytest.MonkeyPatch) -> None:
    """Make "nothing chosen" true: no record, no variable, and not a checkout."""
    monkeypatch.setattr(paths, "_CONFIGURED", None)
    monkeypatch.delenv(FRAMEWORK_ENV_VAR, raising=False)
    monkeypatch.setattr(paths, "find_checkout_root", lambda **_kwargs: None)


FILE_MODE = 0o600


@pytest.fixture
def configured_data_dir(aoc_data_dir: Path) -> Path:
    """Point aocd at the temporary ``aoc-data`` folder and return it."""
    return configure_aocd(data_dir=aoc_data_dir)


def _write_private_json(path: Path, data: Mapping[str, object]) -> Path:
    """Write ``data`` as JSON, readable by its owner only, and return the path."""
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    path.chmod(FILE_MODE)
    return path


@pytest.fixture
def write_config() -> Callable[..., Path]:
    """Return a function that writes ``config.json`` with the given keys."""

    def write(data_dir: Path, **values: object) -> Path:
        return _write_private_json(data_dir / "config.json", values)

    return write


@pytest.fixture
def write_account() -> Callable[..., Path]:
    """Return a function that adds an account to ``accounts.json`` by hand.

    It writes the file directly, so it does not depend on the store code that later
    slices of the feature change. An entry that exists keeps its token; a new one has
    none.
    """

    def write(
        data_dir: Path,
        name: str,
        account_id: str,
        *,
        wait_limit: object = None,
    ) -> Path:
        path = data_dir / "accounts.json"
        entries = (
            json.loads(path.read_text(encoding="utf-8"))["accounts"]
            if path.exists()
            else {}
        )
        entry = entries.get(name, {"token": ""})
        entry.update(
            {"provider": "github", "account_name": name, "account_id": account_id}
        )
        entry.pop("wait_limit", None)
        if wait_limit is not None:
            entry["wait_limit"] = wait_limit
        entries[name] = entry
        return _write_private_json(path, {"format": 1, "accounts": entries})

    return write


@pytest.fixture
def fast_thread_switching() -> Generator[None]:
    """Make Python switch between threads very often, so a missing lock shows up."""
    saved = sys.getswitchinterval()
    sys.setswitchinterval(1e-6)
    try:
        yield
    finally:
        sys.setswitchinterval(saved)


@dataclass
class LegacyFiles:
    """The two files of feature 001 in a test's data folder."""

    directory: Path
    written: list[str] = field(default_factory=list)

    @property
    def tokens_path(self) -> Path:
        """Where the old token file lives."""
        return self.directory / "tokens.json"

    @property
    def users_path(self) -> Path:
        """Where the old account file lives."""
        return self.directory / "users.json"

    def write(
        self,
        *,
        tokens: Mapping[str, str] | None = None,
        accounts: Mapping[str, Mapping[str, object]] | None = None,
    ) -> LegacyFiles:
        """Write made-up legacy files; a ``None`` argument writes no such file."""
        for path, data in ((self.tokens_path, tokens), (self.users_path, accounts)):
            if data is None:
                continue
            path.write_text(json.dumps(data, indent=2, sort_keys=True) + "\n")
            path.chmod(0o600)
            self.written.append(path.name)
        return self

    def hashes(self) -> dict[str, str]:
        """Return the SHA-256 of each legacy file that exists (never printed)."""
        return {
            path.name: hashlib.sha256(path.read_bytes()).hexdigest()
            for path in (self.tokens_path, self.users_path)
            if path.exists()
        }


@pytest.fixture
def legacy_files(configured_data_dir: Path) -> LegacyFiles:
    """Return a writer for the old token and account files in the data folder."""
    return LegacyFiles(directory=configured_data_dir)


@pytest.fixture
def read_accounts(configured_data_dir: Path) -> Callable[[], dict[str, object]]:
    """Return a function that reads the entries of ``accounts.json`` for assertions."""

    def read() -> dict[str, object]:
        path = configured_data_dir / "accounts.json"
        if not path.exists():
            return {}
        raw = json.loads(path.read_text(encoding="utf-8"))
        assert raw["format"] == 1
        return dict(raw["accounts"])

    return read


@pytest.fixture
def write_accounts(
    configured_data_dir: Path,
) -> Callable[[Mapping[str, Mapping[str, object]]], Path]:
    """Return a function that writes ``accounts.json`` by hand from entries.

    It writes the document directly (owner-only), so seeding or damaging the file does
    not depend on the store code under test.
    """

    def write(entries: Mapping[str, Mapping[str, object]]) -> Path:
        path = configured_data_dir / "accounts.json"
        text = json.dumps({"format": 1, "accounts": entries}, indent=2, sort_keys=True)
        path.write_text(text + "\n", encoding="utf-8")
        path.chmod(0o600)
        return path

    return write
