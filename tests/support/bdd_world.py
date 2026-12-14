"""What the BDD scenarios of the site and the cache share: people, users, results."""

# Standard libraries
import webbrowser
from collections.abc import Callable
from pathlib import Path
from typing import Any

# Third-party packages
import pytest

# Local application
from aoc_framework.users.models import AocUser
from tests.support.fake_site import (
    FakeAccount,
)

__all__ = ["browser", "listing", "people", "results", "sleeps", "users"]


@pytest.fixture
def people(account_a: FakeAccount, account_b: FakeAccount) -> dict[str, FakeAccount]:
    """Map the scenario names to the made-up accounts."""
    return {account_a.name: account_a, account_b.name: account_b}


@pytest.fixture
def users() -> dict[str, AocUser]:
    """Hold the registered users of the scenario by name."""
    return {}


@pytest.fixture
def results() -> dict[str, Any]:
    """Hold values and errors produced by the scenario's When steps."""
    return {}


@pytest.fixture
def listing() -> Callable[[Path], list[str]]:
    """Return a function listing every file under a folder as sorted relative paths."""

    def lister(root: Path) -> list[str]:
        return sorted(
            p.relative_to(root).as_posix() for p in root.rglob("*") if p.is_file()
        )

    return lister


@pytest.fixture
def sleeps() -> list[float]:
    """Record every wait the submission asks for (nothing really sleeps)."""
    return []


@pytest.fixture
def browser(monkeypatch: pytest.MonkeyPatch) -> list[str]:
    """Replace the web browser by a recorder, so none can really open."""
    opened: list[str] = []
    monkeypatch.setattr(webbrowser, "open", lambda url, *_a, **_k: opened.append(url))
    return opened
