"""Fixtures of the framework boundary guards (feature 005, user story 1).

``scanning.py`` and ``allowlists.py`` are plain modules next to this file. Tests run
with ``--import-mode=importlib``, so a test cannot import a sibling by name; they are
loaded here by path instead (and ``tests/infrastructure`` loads the same two files
the same way).
"""

# Standard libraries
import importlib.util
import os
import sys
from collections.abc import Callable
from pathlib import Path
from types import ModuleType, SimpleNamespace
from typing import Any

# Third-party packages
import pytest

# Local application
# None

PACKAGE_DIR = Path(__file__).resolve().parent
REPOSITORY = PACKAGE_DIR.parents[2]
SCAN_ROOT_VARIABLE = "BOUNDARY_SCAN_ROOT"

TreeMaker = Callable[..., Path]
AllowMaker = Callable[..., SimpleNamespace]


def load_by_path(*, name: str, path: Path) -> ModuleType:
    """Import a plain module from ``path`` under the unique ``name``.

    The module is registered in ``sys.modules`` before it runs, because dataclasses
    look their own module up while they are being defined.
    """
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
    """Return the scanner module (``scanning.py``)."""
    return load_by_path(name="boundary_scanning", path=PACKAGE_DIR / "scanning.py")


@pytest.fixture(scope="session")
def allowlists() -> ModuleType:
    """Return the real allow-lists (``allowlists.py``)."""
    return load_by_path(name="boundary_allowlists", path=PACKAGE_DIR / "allowlists.py")


@pytest.fixture(scope="session")
def scan_root() -> Path:
    """Return the tree to scan: the repository, or ``BOUNDARY_SCAN_ROOT`` when set.

    The mutation runs point this at a copy with a planted violation.
    """
    override = os.environ.get(SCAN_ROOT_VARIABLE, "").strip()
    return Path(override) if override else REPOSITORY


@pytest.fixture
def make_tree(tmp_path: Path) -> TreeMaker:
    """Return a function that writes files into a temporary repository layout."""

    def make(files: dict[str, str], *, kind: str = "src") -> Path:
        # The test tree keys are relative to tests/ (aoc_framework/, bdd/, support/).
        base = tmp_path / kind / ("aoc_framework" if kind == "src" else "")
        for name, text in files.items():
            path = base / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(text, encoding="utf-8")
        return tmp_path

    return make


@pytest.fixture
def scan_files(
    scanning: ModuleType, make_tree: TreeMaker, make_allow: AllowMaker
) -> Callable[..., list[Any]]:
    """Return a function that scans the given source files with optional allow-lists."""

    def scan(files: dict[str, str], **allow: object) -> list[Any]:
        root = make_tree(files)
        return scanning.scan_source(root=root, allow=make_allow(**allow))

    return scan


@pytest.fixture
def make_allow() -> AllowMaker:
    """Return a function that builds an allow-list object with empty defaults."""

    def make(**overrides: object) -> SimpleNamespace:
        values: dict[str, object] = {
            "THIRD_PARTY": frozenset(),
            "THIRD_PARTY_EXCEPTIONS": {},
            "REFERENCES": {},
            "DYNAMIC_SITES": {},
            "TEST_EXCEPTIONS": {},
        }
        values.update(overrides)
        return SimpleNamespace(**values)

    return make
