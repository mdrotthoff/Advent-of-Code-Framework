"""What the steps of one BDD scenario share (used by every folder of tests/bdd)."""

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING

import pytest

if TYPE_CHECKING:
    from aoc_framework.users.models import AccountDetails

__all__ = ["scene"]


@dataclass
class Scene:
    """What the steps of one scenario share."""

    details: AccountDetails | None = None
    result: str | None = None


@pytest.fixture
def scene() -> Scene:
    """Return an empty scene for one scenario."""
    return Scene()
