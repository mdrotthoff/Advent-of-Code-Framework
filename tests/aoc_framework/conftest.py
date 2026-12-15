"""Fixtures shared by every test under ``tests/aoc_framework``.

The definitions live in ``tests/support``; this conftest registers them. The autouse
``aocd_state`` and ``quiet_policy`` fixtures keep each test independent of aocd's
process-wide state, so tests are safe under pytest-xdist and in random order.
"""

from __future__ import annotations

# Standard libraries
import importlib.util
import os
import sys
from typing import TYPE_CHECKING

# Third-party packages
import pytest

# Local application
from tests.support.accounts import *  # noqa: F403  # shared fixtures
from tests.support.clocks import *  # noqa: F403  # shared fixtures
from tests.support.data_folder import *  # noqa: F403  # shared fixtures
from tests.support.fake_owner import *  # noqa: F403  # shared fixtures
from tests.support.fake_site import *  # noqa: F403  # shared fixtures
from tests.support.isolation import aocd_state, preserved_client_state, quiet_policy

if TYPE_CHECKING:
    from types import ModuleType

__all__ = ["aocd_state", "preserved_client_state", "quiet_policy"]


@pytest.fixture(scope="session")
def surface() -> ModuleType:
    """Return the module that introspects the public surface of the framework.

    It is a plain module loaded by path: tests run with ``--import-mode=importlib``, so
    a test cannot import a sibling file by name.
    """
    path = os.path.join(os.path.dirname(__file__), "surface.py")  # noqa: PTH118, PTH120  # Path is type-only here
    spec = importlib.util.spec_from_file_location("framework_surface", path)
    assert spec is not None
    assert spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules["framework_surface"] = module
    spec.loader.exec_module(module)
    return module
