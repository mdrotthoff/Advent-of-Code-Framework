"""Unit tests for the single aocd gateway module (FR-002, FR-018)."""

import ast
import importlib
from pathlib import Path

import pytest

SOURCE_DIR = Path(__file__).resolve().parents[5] / "src" / "framework" / "users"
GATEWAY_NAME = "_aocd.py"
EXPECTED_EXPORTS = {"DeadTokenError", "Puzzle", "User", "aocd_get_owner"}


def imports_aocd(*, path: Path) -> bool:
    """Return whether the module at ``path`` imports the ``aocd`` package."""
    tree = ast.parse(path.read_text(encoding="utf-8"))
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            if any(alias.name.split(".")[0] == "aocd" for alias in node.names):
                return True
        elif (
            isinstance(node, ast.ImportFrom)
            and node.level == 0
            and (node.module or "").split(".")[0] == "aocd"
        ):
            return True
    return False


@pytest.mark.unit
def test_only_the_gateway_module_imports_aocd() -> None:
    importers = {
        path.name for path in SOURCE_DIR.glob("*.py") if imports_aocd(path=path)
    }

    assert importers == {GATEWAY_NAME}


@pytest.mark.unit
def test_the_gateway_exports_exactly_four_names_and_no_default_user() -> None:
    gateway = importlib.import_module("framework.users._aocd")

    assert set(gateway.__all__) == EXPECTED_EXPORTS
    assert all(hasattr(gateway, name) for name in EXPECTED_EXPORTS)
    assert not hasattr(gateway, "default_user")
