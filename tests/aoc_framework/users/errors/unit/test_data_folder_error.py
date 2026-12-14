"""Unit tests for the data-folder errors (FR-018, FR-019; contracts/errors.md)."""

# Standard libraries
import pickle

# Third-party packages
import pytest

# Local application
from aoc_framework.users.errors import (
    REJECTION_REASONS,
    DataFolderNotFoundError,
    DataFolderRejectedError,
)

NOT_FOUND = (
    "No data folder could be chosen. Call configure_aocd(data_dir=...) or set the "
    "environment variable AOC_FRAMEWORK_DATA_DIR to an absolute folder path."
)


@pytest.mark.unit
def test_not_found_says_how_to_choose_a_folder() -> None:
    """Show that not found says how to choose a folder."""
    # Act / Assert
    assert str(DataFolderNotFoundError()) == NOT_FOUND


@pytest.mark.unit
@pytest.mark.parametrize(("reason", "fix"), REJECTION_REASONS)
def test_each_rejection_states_source_folder_reason_and_fix(
    reason: str, fix: str
) -> None:
    """Show that each rejection states source folder reason and fix."""
    # Act
    error = DataFolderRejectedError(
        source="AOC_FRAMEWORK_DATA_DIR", folder="/some/folder", reason=reason
    )

    # Assert
    assert str(error) == (
        f"The data folder '/some/folder' (from AOC_FRAMEWORK_DATA_DIR) cannot be "
        f"used: {reason}. {fix}"
    )


@pytest.mark.unit
def test_no_rejection_text_contains_a_tilde() -> None:
    """Show that no rejection text contains a tilde."""
    # Act / Assert
    assert all("~" not in reason + fix for reason, fix in REJECTION_REASONS)


@pytest.mark.unit
def test_an_examination_failure_keeps_its_detail_and_its_fix() -> None:
    """Show that an examination failure keeps its detail and its fix."""
    # Act
    error = DataFolderRejectedError(
        source="argument", folder="/x", reason="cannot be examined (Permission denied)"
    )

    # Assert
    assert "Permission denied" in str(error)
    assert "read its parents" in str(error)


@pytest.mark.unit
def test_a_long_folder_is_cut_and_a_control_character_is_escaped() -> None:
    """Show that a long folder is cut and a control character is escaped."""
    # Arrange
    long_error = DataFolderRejectedError(
        source="argument", folder="/" + "a" * 500, reason=REJECTION_REASONS[0][0]
    )

    # Act
    odd_error = DataFolderRejectedError(
        source="argument", folder="/x\n\x1b[31m", reason=REJECTION_REASONS[0][0]
    )

    # Assert
    assert len(str(long_error)) < 400
    assert "..." in str(long_error)
    assert "\n" not in str(odd_error)
    assert "\x1b" not in str(odd_error)


@pytest.mark.unit
@pytest.mark.parametrize(
    "error",
    [
        DataFolderNotFoundError(),
        DataFolderRejectedError(
            source="argument", folder="/x", reason=REJECTION_REASONS[3][0]
        ),
    ],
)
def test_both_errors_survive_pickling(error: Exception) -> None:
    """Show that both errors survive pickling."""
    # Act
    clone = pickle.loads(pickle.dumps(error))  # noqa: S301  # our own error objects

    # Assert
    assert type(clone) is type(error)
    assert str(clone) == str(error)


@pytest.mark.unit
def test_a_reason_that_matches_no_rejection_gets_the_general_fix() -> None:
    """Show that an unlisted reason ends with the general fix sentence."""
    # Act
    error = DataFolderRejectedError(
        source="argument", folder="/x", reason="some other reason"
    )

    # Assert
    assert str(error).endswith("some other reason. Choose another folder.")
