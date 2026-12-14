"""Unit tests: plain-browser tests never touch the real temp and home folders."""

# Standard libraries
import tempfile
from pathlib import Path

# Third-party packages
import pytest

# Local application
# None

REAL_HOME = Path.home()
REAL_TEMP = Path(tempfile.gettempdir())


@pytest.mark.unit
def test_home_and_temp_are_throwaway_folders_in_these_tests() -> None:
    """Show that home and temp are throwaway folders in these tests."""
    # Act / Assert
    assert Path.home() != REAL_HOME
    assert Path(tempfile.gettempdir()) != REAL_TEMP
    assert tempfile.mkdtemp().startswith(tempfile.gettempdir())
