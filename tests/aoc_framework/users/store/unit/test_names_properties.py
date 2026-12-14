"""Property tests for user names and the store (FR-004)."""

# Standard libraries
import tempfile
from pathlib import Path

# Third-party packages
import pytest
from hypothesis import given, settings
from hypothesis import strategies as st

# Local application
from aoc_framework.users.errors import InvalidUserNameError
from aoc_framework.users.store import NAME_PATTERN, TokenStore

VALID_NAMES = st.from_regex(NAME_PATTERN, fullmatch=True)
INVALID_NAMES = st.text().filter(lambda text: NAME_PATTERN.fullmatch(text) is None)


@pytest.mark.unit
@settings(deadline=None, max_examples=50)
@given(name=VALID_NAMES)
def test_every_valid_name_round_trips_through_the_store(name: str) -> None:
    """Show that every valid name round trips through the store."""
    # Act / Assert
    with tempfile.TemporaryDirectory() as folder:
        store = TokenStore(directory=Path(folder) / "aoc-data")

        store.add(name=name)

        assert store.names() == [name]
        assert store.token_for(name=name) == ""


@pytest.mark.unit
@settings(deadline=None, max_examples=50)
@given(name=INVALID_NAMES)
def test_every_invalid_name_is_rejected_without_touching_the_filesystem(
    name: str,
) -> None:
    """Show that every invalid name is rejected without touching the filesystem."""
    # Act / Assert
    with tempfile.TemporaryDirectory() as folder:
        directory = Path(folder) / "aoc-data"
        store = TokenStore(directory=directory)

        with pytest.raises(InvalidUserNameError):
            store.add(name=name, token="not-a-real-token")

        assert not directory.exists()
