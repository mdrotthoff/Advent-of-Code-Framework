"""Unit tests: nothing but an explicit call repairs the settings (FR-010)."""

import ast
from pathlib import Path

import pytest

from aoc_framework.site.errors import SettingsFileDamagedError
from aoc_framework.site.settings import (
    current_settings,
    reload_settings,
    set_contact_email,
    set_default_wait_limit,
    set_request_gap,
    wait_limit_for,
)

SOURCE = Path(__file__).resolve().parents[5] / "src" / "aoc_framework"
REPAIR_MODULE = SOURCE / "site" / "repair.py"
DAMAGED = b"{broken"


def calls_of_the_repair(path: Path) -> list[int]:
    """Return the line numbers where ``path`` calls ``repair_settings``."""
    found: list[int] = []
    for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
        if isinstance(node, ast.Call):
            function = node.func
            name = (
                function.attr
                if isinstance(function, ast.Attribute)
                else getattr(function, "id", "")
            )
            if name == "repair_settings":
                found.append(node.lineno)
    return found


@pytest.mark.unit
def test_no_module_of_the_framework_calls_the_repair() -> None:
    callers = {
        path.relative_to(SOURCE).as_posix(): lines
        for path in SOURCE.rglob("*.py")
        if path != REPAIR_MODULE and (lines := calls_of_the_repair(path))
    }

    assert callers == {}


@pytest.mark.unit
def test_the_scan_sees_a_call(tmp_path: Path) -> None:
    sample = tmp_path / "sample.py"
    sample.write_text("from x import repair_settings\nrepair_settings()\n", "utf-8")
    other = tmp_path / "other.py"
    other.write_text("import x\nx.repair_settings(dry_run=True)\n", "utf-8")

    assert calls_of_the_repair(sample) == [2]
    assert calls_of_the_repair(other) == [2]


@pytest.mark.unit
def test_reads_leave_a_damaged_file_byte_for_byte(configured_data_dir: Path) -> None:
    path = configured_data_dir / "config.json"
    path.write_bytes(DAMAGED)

    current_settings()
    wait_limit_for(name="anyone")
    reload_settings()

    assert path.read_bytes() == DAMAGED
    assert list(configured_data_dir.glob("config.json.damaged-*")) == []


@pytest.mark.unit
@pytest.mark.parametrize(
    "setter",
    [
        lambda: set_request_gap(seconds=1),
        lambda: set_default_wait_limit(seconds=1),
        lambda: set_contact_email(address="me@example.org"),
    ],
    ids=["gap", "limit", "contact"],
)
def test_a_setter_raises_and_leaves_a_damaged_file_byte_for_byte(
    configured_data_dir: Path, setter
) -> None:
    path = configured_data_dir / "config.json"
    path.write_bytes(DAMAGED)

    with pytest.raises(SettingsFileDamagedError):
        setter()

    assert path.read_bytes() == DAMAGED
    assert list(configured_data_dir.glob("config.json.damaged-*")) == []


@pytest.mark.unit
def test_the_damaged_file_message_points_to_the_repair() -> None:
    message = str(SettingsFileDamagedError(path="config.json"))

    assert "repair_settings" in message
    assert "backup" in message
    assert "by hand" not in message
