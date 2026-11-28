"""Unit tests for the error taxonomy (FR-004, FR-007, FR-010)."""

import annotationlib
import inspect
import pickle

import pytest

from aoc_framework.users import errors


@pytest.mark.unit
def test_every_error_derives_from_user_error_and_is_an_exception(error_cases) -> None:
    for error_type, _kwargs, _required in error_cases:
        assert issubclass(error_type, errors.UserError)
        assert issubclass(error_type, Exception)


@pytest.mark.unit
def test_every_error_message_has_the_required_content(error_cases) -> None:
    for error_type, kwargs, required in error_cases:
        message = str(error_type(**kwargs))
        for text in required:
            assert text in message, (
                f"{error_type.__name__}: {text!r} missing from {message!r}"
            )


@pytest.mark.unit
def test_the_contract_lists_every_error_class(error_cases) -> None:
    contract = {error_type for error_type, _kwargs, _required in error_cases}
    defined = {
        value
        for value in vars(errors).values()
        if isinstance(value, type)
        and issubclass(value, errors.UserError)
        and value is not errors.UserError
    }
    assert contract == defined


@pytest.mark.unit
def test_expired_token_error_shows_only_the_masked_token(full_token: str) -> None:
    message = str(errors.ExpiredTokenError(name="alex", token=full_token))
    assert full_token not in message
    assert "...cdef" in message


@pytest.mark.unit
def test_no_error_message_contains_the_full_token(error_cases, full_token: str) -> None:
    for error_type, kwargs, _required in error_cases:
        assert full_token not in str(error_type(**kwargs))
        assert full_token not in repr(error_type(**kwargs))


@pytest.mark.unit
def test_missing_and_expired_token_errors_name_the_refresh_step() -> None:
    for error in (
        errors.MissingTokenError(name="alex"),
        errors.ExpiredTokenError(name="alex", token="0123456789abcdef"),
    ):
        assert "refresh_token(name='alex')" in str(error)


@pytest.mark.unit
def test_unknown_user_error_without_a_name_says_a_name_is_required() -> None:
    message = str(errors.UnknownUserError(name=None, known=["alex", "sam"]))
    assert "name is required" in message
    assert "alex" in message
    assert "sam" in message


@pytest.mark.unit
def test_unknown_user_error_with_no_registered_users_says_so() -> None:
    assert "No users are registered" in str(
        errors.UnknownUserError(name="ghost", known=[])
    )


@pytest.mark.unit
def test_every_error_accepts_keyword_and_positional_arguments(error_cases) -> None:
    for error_type, kwargs, _required in error_cases:
        signature = inspect.signature(
            error_type, annotation_format=annotationlib.Format.FORWARDREF
        )
        kinds = {parameter.kind for parameter in signature.parameters.values()}
        assert inspect.Parameter.KEYWORD_ONLY not in kinds
        bound = signature.bind(**kwargs)
        bound.apply_defaults()
        build = error_type  # an alias: positional use is deliberate here
        assert str(build(*bound.args)) == str(error_type(**kwargs))


@pytest.mark.unit
def test_errors_survive_a_pickle_round_trip(error_cases) -> None:
    for error_type, kwargs, _required in error_cases:
        original = error_type(**kwargs)
        restored = pickle.loads(pickle.dumps(original))  # noqa: S301  # our own error objects

        assert type(restored) is error_type
        assert str(restored) == str(original)


@pytest.mark.unit
def test_the_refresh_errors_carry_no_provider_advice_and_still_pickle() -> None:
    refresh_errors = [
        errors.LoginTimeoutError(name="alex", seconds=300.0),
        errors.BrowserClosedError(name="alex"),
    ]

    for error in refresh_errors:
        assert "Google" not in str(error)
        assert "automated" not in str(error)
        assert pickle.loads(pickle.dumps(error)).args == error.args  # noqa: S301


@pytest.mark.unit
def test_the_start_error_names_the_plain_factory_only() -> None:
    message = str(errors.BrowserStartError(detail="x"))

    assert "plain_firefox_factory" in message
    assert "firefox=" in message
    assert "default_driver_factory" not in message
    assert "geckodriver" not in message
