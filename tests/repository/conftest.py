"""Fixtures of the repository-level checks (feature 005).

These checks look at the repository as a whole (project file, versions, lock file,
build contents), not at one source module, so they live outside
``tests/aoc_framework``. They reuse the boundary scanner and the allow-lists of
``tests/aoc_framework/package``, loaded by path (tests run with
``--import-mode=importlib``, so siblings cannot be imported).
"""

import importlib.util
import os
import sys
from pathlib import Path
lazy from types import ModuleType

import pytest

REPOSITORY = Path(__file__).resolve().parents[2]
PACKAGE_DIR = REPOSITORY / "tests" / "aoc_framework" / "package"
ROOT_VARIABLE = "REPOSITORY_ROOT"


def load_by_path(*, name: str, path: Path) -> ModuleType:
    """Import a plain module from ``path`` under the unique ``name``."""
    cached = sys.modules.get(name)
    if cached is not None:
        return cached
    spec = importlib.util.spec_from_file_location(name, path)
    assert spec is not None
    assert spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


@pytest.fixture(scope="session")
def scanning() -> ModuleType:
    """Return the boundary scanner module."""
    return load_by_path(name="boundary_scanning", path=PACKAGE_DIR / "scanning.py")


@pytest.fixture(scope="session")
def allowlists() -> ModuleType:
    """Return the allow-lists module."""
    return load_by_path(name="boundary_allowlists", path=PACKAGE_DIR / "allowlists.py")


@pytest.fixture(scope="session")
def repository_root() -> Path:
    """Return the tree to check: the repository, or ``REPOSITORY_ROOT`` when set.

    The mutation runs point this at a copy with a planted mismatch.
    """
    override = os.environ.get(ROOT_VARIABLE, "").strip()
    return Path(override) if override else REPOSITORY
