"""Unit tests for the account-identity errors (feature 004, contracts/errors.md)."""

# Standard libraries
import pickle

# Third-party packages
import pytest

# Local application
from aoc_framework.users import errors

NEW_ERRORS = (
    (errors.NameNotDerivableError, {"provider": "unknown"}),
    (errors.NeedsSignInError, {"name": "alex"}),
    (errors.NameInUseError, {"name": "github-octocat"}),
    (errors.NoTokenEnteredError, {}),
)


@pytest.mark.unit
def test_the_new_errors_derive_from_user_error() -> None:
    """Show that the new errors derive from user error."""
    # Act / Assert
    for error_type, _kwargs in NEW_ERRORS:
        assert issubclass(error_type, errors.UserError)


@pytest.mark.unit
def test_the_new_errors_survive_a_pickle_round_trip_with_their_arguments() -> None:
    """Show that the new errors survive a pickle round trip with their arguments."""
    # Act / Assert
    for error_type, kwargs in NEW_ERRORS:
        restored = pickle.loads(pickle.dumps(error_type(**kwargs)))  # noqa: S301  # our own objects

        assert type(restored) is error_type
        assert str(restored) == str(error_type(**kwargs))


@pytest.mark.unit
def test_name_not_derivable_error_shortens_a_long_provider(full_token: str) -> None:
    """Show that name not derivable error shortens a long provider."""
    # Act
    message = str(errors.NameNotDerivableError(provider=full_token * 3))

    # Assert
    assert full_token * 3 not in message
    assert "..." in message


@pytest.mark.unit
def test_name_in_use_error_names_the_entry_and_the_fix() -> None:
    """Show that name in use error names the entry and the fix."""
    # Act
    message = str(errors.NameInUseError(name="github-octocat"))

    # Assert
    assert "'github-octocat'" in message
    assert "remove_user(name='github-octocat')" in message
    assert "sign in" in message


@pytest.mark.unit
def test_needs_sign_in_error_names_the_user_and_the_sign_in_step() -> None:
    """Show that needs sign in error names the user and the sign in step."""
    # Act
    message = str(errors.NeedsSignInError(name="alex"))

    # Assert
    assert "'alex'" in message
    assert "sign_in()" in message


@pytest.mark.unit
def test_no_token_entered_error_takes_no_arguments_and_shows_no_value() -> None:
    """Show that no token entered error takes no arguments and shows no value."""
    # Act
    error = errors.NoTokenEnteredError()

    # Assert
    assert error.args == ("No token was entered; nothing was stored.",)


@pytest.mark.unit
def test_user_exists_error_points_to_sign_in_not_to_replace_token() -> None:
    """Show that user exists error points to sign in not to replace token."""
    # Act
    message = str(errors.UserExistsError(name="alex"))

    # Assert
    assert "replace_token" not in message
    assert "sign_in" in message


@pytest.mark.unit
@pytest.mark.parametrize(
    "error",
    [
        errors.LoginTimeoutError(name=None, seconds=300.0),
        errors.BrowserClosedError(name=None),
        errors.ExpiredTokenError(name=None, token="0123456789abcdef"),
        errors.VerificationUnavailableError(name=None),
        errors.AccountNotRecordedError(name=None),
    ],
)
def test_the_errors_of_a_sign_in_without_a_name_never_mention_refresh_token(
    error: errors.UserError,
) -> None:
    """Show that the errors of a sign in without a name never mention refresh token."""
    # Act / Assert
    assert "refresh_token" not in str(error)
    assert "None" not in str(error)


@pytest.mark.unit
def test_the_errors_for_a_named_user_still_name_the_refresh_step() -> None:
    """Show that the errors for a named user still name the refresh step."""
    # Act / Assert
    assert "refresh_token(name='alex')" in str(errors.BrowserClosedError(name="alex"))
    assert "refresh_token(name='alex')" in str(
        errors.LoginTimeoutError(name="alex", seconds=5.0)
    )
