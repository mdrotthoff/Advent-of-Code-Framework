"""Unit tests for the edges of the registry: the summary and a missing data folder."""

# Standard libraries
import dataclasses

# Third-party packages
import pytest

# Local application
from aoc_framework.users import paths, registry
from aoc_framework.users.errors import DataFolderNotFoundError
from aoc_framework.users.registry import UserSummary


@pytest.mark.unit
def test_a_user_summary_cannot_be_changed() -> None:
    """Show that a UserSummary is frozen."""
    # Arrange
    summary = UserSummary(
        name="alex", account=None, needs_sign_in=True, matches_account=False
    )

    # Act / Assert
    with pytest.raises(dataclasses.FrozenInstanceError):
        summary.name = "sam"  # type: ignore[misc]  # frozen on purpose


@pytest.mark.unit
@pytest.mark.parametrize(
    "opener", [registry.token_store, registry.account_book, registry.account_store]
)
def test_the_openers_stop_when_no_data_folder_can_be_chosen(
    opener: object, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Show that each opener raises DataFolderNotFoundError with nothing chosen."""
    # Arrange
    monkeypatch.setattr(paths, "_CONFIGURED", None)
    monkeypatch.delenv(paths.ENV_FRAMEWORK_DATA_DIR, raising=False)
    monkeypatch.setattr(paths, "find_checkout_root", lambda _start=None: None)

    # Act / Assert
    with pytest.raises(DataFolderNotFoundError):
        opener()  # type: ignore[operator]  # one of the three openers
