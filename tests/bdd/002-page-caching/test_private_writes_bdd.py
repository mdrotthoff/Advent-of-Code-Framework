"""BDD: private files are all-or-nothing and owner-only (FR-015)."""

# Standard libraries
import stat
from pathlib import Path
from unittest.mock import patch

# Third-party packages
import pytest
from pytest_bdd import given, parsers, scenarios, then, when

# Local application
from aoc_framework.private_files import (
    ensure_private_tree,
    private_path,
    write_private_atomic,
)

pytestmark = pytest.mark.bdd

scenarios("private_writes.feature")

OWNER_ONLY = (0o600, 0o700)


@pytest.fixture
def workspace(tmp_path: Path) -> Path:
    """Return the empty data folder of the scenario."""
    return tmp_path / "data"


@given("an empty data folder")
def an_empty_data_folder(workspace: Path) -> None:
    """Given an empty data folder."""
    workspace.mkdir()


@given(parsers.parse('"{name}" holds "{text}" inside "{folder}"'))
def a_file_holds(workspace: Path, name: str, text: str, folder: str) -> None:
    """Given "<name>" holds "<text>" inside "<folder>"."""
    write_private_atomic(path=workspace / folder / name, text=text)


@when(parsers.parse('"{name}" is written inside "{folder}" with "{text}"'))
def write_file(workspace: Path, name: str, folder: str, text: str) -> None:
    """When "<name>" is written inside "<folder>" with "<text>"."""
    write_private_atomic(path=workspace / folder / name, text=text)


@when(
    parsers.parse(
        '"{name}" is written inside "{folder}" through a private path with "{text}"'
    )
)
def write_through_private_path(
    workspace: Path, name: str, folder: str, text: str
) -> None:
    """When <name> is written in <folder> through a private path with <text>."""
    (workspace / folder).mkdir(parents=True, exist_ok=True)
    private_path(path=workspace / folder / name).write_text(text, encoding="utf-8")


@when(parsers.parse('writing "{name}" inside "{folder}" fails halfway'))
def write_fails(workspace: Path, name: str, folder: str) -> None:
    """When writing "<name>" inside "<folder>" fails halfway."""
    with (
        patch.object(Path, "replace", side_effect=OSError("disk full")),
        pytest.raises(OSError, match="disk full"),
    ):
        write_private_atomic(path=workspace / folder / name, text="half-written")


@when(parsers.parse('the folder tree "{tree}" is made private'))
def make_tree_private(workspace: Path, tree: str) -> None:
    """When the folder tree "<tree>" is made private."""
    ensure_private_tree(root=workspace, path=workspace / tree)


@then(parsers.parse('the file "{relative}" holds "{text}"'))
def file_holds(workspace: Path, relative: str, text: str) -> None:
    """Then the file "<relative>" holds "<text>"."""
    assert (workspace / relative).read_text(encoding="utf-8") == text


@then(parsers.parse('the file "{relative}" is readable by its owner only'))
def file_is_private(workspace: Path, relative: str) -> None:
    """Then the file "<relative>" is readable by its owner only."""
    assert stat.S_IMODE((workspace / relative).stat().st_mode) == OWNER_ONLY[0]


@then(parsers.parse('the folder "{relative}" is readable by its owner only'))
def folder_is_private(workspace: Path, relative: str) -> None:
    """Then the folder "<relative>" is readable by its owner only."""
    assert stat.S_IMODE((workspace / relative).stat().st_mode) == OWNER_ONLY[1]


@then(parsers.parse('"{folder}" holds only "{name}"'))
def folder_holds_only(workspace: Path, folder: str, name: str) -> None:
    """Then "<folder>" holds only "<name>"."""
    assert [p.name for p in (workspace / folder).iterdir()] == [name]
