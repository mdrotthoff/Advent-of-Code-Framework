"""Unit tests: which data file paths may hold the private terms."""

# Standard libraries
import argparse
from pathlib import Path

# Third-party packages
import pytest

# Local application
from tools import history_audit as audit


@pytest.mark.unit
def test_a_data_file_inside_the_repository_is_exempt_by_its_relative_path(
    tmp_path: Path,
) -> None:
    """Show that a data file inside the repository is exempt by its relative path."""
    # Arrange
    arguments = argparse.Namespace(repo=tmp_path)

    # Act
    exempt = audit.exempt_paths(
        arguments=arguments, data_path=tmp_path / "audit" / "own.toml"
    )

    # Assert
    assert exempt == frozenset({audit.DEFAULT_DATA, "audit/own.toml"})


@pytest.mark.unit
def test_a_data_file_outside_the_repository_exempts_only_the_default_path(
    tmp_path: Path,
) -> None:
    """Show that a data file outside the repository exempts only the default path."""
    # Arrange
    repo = tmp_path / "repo"
    repo.mkdir()
    arguments = argparse.Namespace(repo=repo)

    # Act
    exempt = audit.exempt_paths(
        arguments=arguments, data_path=tmp_path / "elsewhere.toml"
    )

    # Assert
    assert exempt == frozenset({audit.DEFAULT_DATA})
