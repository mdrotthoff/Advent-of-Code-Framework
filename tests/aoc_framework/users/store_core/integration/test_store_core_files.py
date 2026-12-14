"""Integration test: a JsonStore subclass with a wrapped document round-trips."""

from __future__ import annotations

# Standard libraries
import json
from typing import TYPE_CHECKING

# Third-party packages
import pytest

# Local application
from aoc_framework.users.store_core import JsonStore

if TYPE_CHECKING:
    from collections.abc import Mapping
    from pathlib import Path


class WrappedStore(JsonStore[str]):
    """A store whose file wraps its entries in a format number."""

    def _document(self, data: Mapping[str, str]) -> object:
        return {"format": 1, "entries": dict(data)}

    def _validate(self, raw: dict[str, object]) -> dict[str, str]:
        entries = raw["entries"]
        assert isinstance(entries, dict)
        return {str(key): str(value) for key, value in entries.items()}


@pytest.mark.integration
def test_the_document_hook_changes_what_is_written_and_read_back(
    tmp_path: Path,
) -> None:
    """Show that the document hook changes what is written and read back."""
    # Arrange
    store = WrappedStore(directory=tmp_path / "aoc-data", filename="wrapped.json")

    # Act
    store.write({"a": "one"})

    # Assert
    assert json.loads(store.path.read_text(encoding="utf-8")) == {
        "format": 1,
        "entries": {"a": "one"},
    }
    assert store.read() == {"a": "one"}
