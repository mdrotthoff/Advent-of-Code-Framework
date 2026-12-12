"""Fixtures shared by the test-tooling tests (``tests/infra``)."""

import importlib.util
from pathlib import Path
from typing import TYPE_CHECKING

import pytest

if TYPE_CHECKING:
    from types import ModuleType

ROOT_CONFTEST = Path(__file__).resolve().parents[1] / "conftest.py"


@pytest.fixture
def root_conftest() -> ModuleType:
    """Load ``tests/conftest.py`` as a plain module to test its hooks and rules."""
    spec = importlib.util.spec_from_file_location("conftest_under_test", ROOT_CONFTEST)
    assert spec is not None
    assert spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@pytest.fixture
def style_scanner() -> ModuleType:
    """Load the style scanner (``tests/infra/unit/style_scanner.py``) by path."""
    path = Path(__file__).resolve().parent / "unit" / "style_scanner.py"
    spec = importlib.util.spec_from_file_location("style_scanner_under_test", path)
    assert spec is not None
    assert spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module
