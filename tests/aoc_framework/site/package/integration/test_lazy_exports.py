"""Integration tests: the site package exports lazily and has no import cycle."""

# Standard libraries
import os
import subprocess
import sys
from pathlib import Path

# Third-party packages
import pytest

# Local application
# None

REPO_ROOT = Path(__file__).resolve().parents[5]
LAZY_SCRIPT = """
import sys

import aoc_framework.site as site


def aocd_loaded():
    return [m for m in sys.modules if m == "aocd" or m.startswith("aocd.")]


assert not aocd_loaded(), aocd_loaded()
assert set(site.__all__) == set(site._EXPORTS)
try:
    site.no_such_name
except AttributeError:
    pass
else:
    raise SystemExit("an unknown name did not raise AttributeError")
names = dir(site)
missing = [name for name in site.__all__ if name not in names]
assert not missing, missing
assert not aocd_loaded(), aocd_loaded()
site_error = site.SiteError
assert site_error.__name__ == "SiteError"
print("ok", len(site.__all__))
"""
HINTS_SCRIPT = """
import inspect
import sys
import typing

import aoc_framework.site.gate as gate

resolved = []
for name, item in vars(gate).items():
    if name.startswith("_") or getattr(item, "__module__", None) != gate.__name__:
        continue
    if inspect.isfunction(item) or inspect.isclass(item):
        typing.get_type_hints(item)
        resolved.append(name)
loaded = [m for m in sys.modules if m == "aocd" or m.startswith("aocd.")]
assert resolved and not loaded, (resolved, loaded)
print("ok", len(resolved))
"""
FIRST_IMPORT_SCRIPT = "import {module}; print('ok')"


def run(*, code: str, tmp_path: Path) -> subprocess.CompletedProcess[str]:
    """Run ``code`` in a fresh interpreter with the project on the path."""
    environment = {
        "PATH": os.environ["PATH"],
        "HOME": str(tmp_path),
        "PYTHONPATH": str(REPO_ROOT / "src"),
    }
    return subprocess.run(  # noqa: S603  # fixed script run with our own interpreter
        [sys.executable, "-c", code],
        env=environment,
        cwd=tmp_path,
        capture_output=True,
        text=True,
        check=False,
    )


@pytest.mark.integration
def test_importing_the_package_loads_no_aocd_and_exports_lazily(tmp_path: Path) -> None:
    """Show that importing the package loads no aocd and exports lazily."""
    # Act
    completed = run(code=LAZY_SCRIPT, tmp_path=tmp_path)

    # Assert
    assert completed.returncode == 0, completed.stderr
    assert completed.stdout.startswith("ok ")


@pytest.mark.integration
@pytest.mark.parametrize(
    "module",
    [
        "aoc_framework.site",
        "aoc_framework.site.errors",
        "aoc_framework.site.identity",
        "aoc_framework.site.gate",
        "aoc_framework.site.policy",
        "aoc_framework.site.unlock",
        "aoc_framework.site.submission",
        "aoc_framework.users._aocd",
        "aoc_framework.users",
    ],
)
def test_each_module_can_be_the_first_import_without_a_cycle(
    tmp_path: Path, module: str
) -> None:
    """Show that each module can be the first import without a cycle."""
    # Act
    completed = run(code=FIRST_IMPORT_SCRIPT.format(module=module), tmp_path=tmp_path)

    # Assert
    assert completed.returncode == 0, completed.stderr
    assert completed.stdout.strip() == "ok"


@pytest.mark.integration
def test_the_gate_annotations_resolve_without_loading_aocd(tmp_path: Path) -> None:
    """Show that the gate annotations resolve without loading aocd."""
    # Act
    completed = run(code=HINTS_SCRIPT, tmp_path=tmp_path)

    # Assert
    assert completed.returncode == 0, completed.stderr
    assert completed.stdout.startswith("ok ")
