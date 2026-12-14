"""Unit tests: ``private_path`` builds a ``PrivatePath`` with the argument named."""

# Standard libraries
from pathlib import Path

# Third-party packages
import pytest

# Local application
from aoc_framework.private_files import PrivatePath, private_path


@pytest.mark.unit
def test_the_factory_returns_a_private_path_for_the_same_location(
    tmp_path: Path,
) -> None:
    """Show that the factory returns a private path for the same location."""
    # Act
    result = private_path(path=tmp_path / "page.html")

    # Assert
    assert isinstance(result, PrivatePath)
    assert result == tmp_path / "page.html"


@pytest.mark.unit
def test_the_factory_result_writes_all_or_nothing_and_owner_only(
    tmp_path: Path,
) -> None:
    """Show that the factory result writes all-or-nothing and owner-only."""
    # Arrange
    target = private_path(path=tmp_path / "page.html")

    # Act
    written = target.write_text("text")

    # Assert
    assert written == len("text")
    assert target.read_text(encoding="utf-8") == "text"
    assert target.stat().st_mode & 0o777 == 0o600


@pytest.mark.unit
def test_a_path_derived_from_the_result_is_a_private_path_too(tmp_path: Path) -> None:
    """Show that a path derived from the result is a private path too."""
    # Act / Assert
    assert isinstance(private_path(path=tmp_path) / "child", PrivatePath)
