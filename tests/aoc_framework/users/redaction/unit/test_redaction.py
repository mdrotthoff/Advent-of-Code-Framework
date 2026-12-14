"""Unit tests for token masking and the log redaction filter (FR-007, SC-002)."""

# Standard libraries
import logging
import string

# Third-party packages
import pytest
from hypothesis import given
from hypothesis import strategies as st

# Local application
from aoc_framework.users.redaction import TokenRedactionFilter, mask_text, mask_token

TOKEN_ALPHABET = string.ascii_letters + string.digits


def make_record(
    *, msg: str, args: tuple[object, ...] | dict[str, object] = ()
) -> logging.LogRecord:
    """Build a log record the way the logging module would."""
    packed = (args,) if isinstance(args, dict) else args
    return logging.LogRecord("aocd.utils", logging.INFO, __file__, 1, msg, packed, None)


@pytest.mark.unit
@pytest.mark.parametrize(
    ("token", "expected"),
    [
        ("0123456789abcdef", "...cdef"),
        ("abcde", "...bcde"),
        ("abcd", "..."),
        ("ab", "..."),
        ("", "..."),
    ],
)
def test_mask_token_shows_at_most_the_last_four_characters(
    token: str, expected: str
) -> None:
    """Show that mask token shows at most the last four characters."""
    # Act / Assert
    assert mask_token(token=token) == expected


@pytest.mark.unit
def test_mask_text_masks_every_registered_token() -> None:
    """Show that mask text masks every registered token."""
    # Arrange
    text = "first aaaa1111bbbb and second cccc2222dddd done"

    # Act
    masked = mask_text(text=text, tokens=["aaaa1111bbbb", "cccc2222dddd"])

    # Assert
    assert masked == "first ...bbbb and second ...dddd done"


@pytest.mark.unit
def test_mask_text_handles_a_token_that_is_a_prefix_of_another() -> None:
    """Show that mask text handles a token that is a prefix of another."""
    # Act
    masked = mask_text(text="x abcdef12345 y", tokens=["abcdef12", "abcdef12345"])

    # Assert
    assert masked == "x ...2345 y"


@pytest.mark.unit
def test_mask_text_ignores_empty_tokens() -> None:
    """Show that mask text ignores empty tokens."""
    # Act / Assert
    assert mask_text(text="hello", tokens=[""]) == "hello"


@pytest.mark.unit
def test_filter_masks_positional_arguments() -> None:
    """Show that filter masks positional arguments."""
    # Arrange
    token_filter = TokenRedactionFilter()
    token_filter.register(token="0123456789abcdef")

    # Act
    record = make_record(
        msg="session %s is dead - status_code=%s", args=("0123456789abcdef", 302)
    )

    # Assert
    assert token_filter.filter(record) is True
    assert record.getMessage() == "session ...cdef is dead - status_code=302"
    assert record.args == ()


@pytest.mark.unit
def test_filter_masks_mapping_arguments() -> None:
    """Show that filter masks mapping arguments."""
    # Arrange
    token_filter = TokenRedactionFilter()
    token_filter.register(token="0123456789abcdef")

    # Act
    record = make_record(msg="token=%(token)s", args={"token": "0123456789abcdef"})

    # Assert
    assert token_filter.filter(record) is True
    assert record.getMessage() == "token=...cdef"


@pytest.mark.unit
def test_filter_leaves_unrelated_records_untouched() -> None:
    """Show that filter leaves unrelated records untouched."""
    # Arrange
    token_filter = TokenRedactionFilter()
    token_filter.register(token="0123456789abcdef")

    # Act
    record = make_record(msg="nothing secret %s", args=("here",))

    # Assert
    assert token_filter.filter(record) is True
    assert record.msg == "nothing secret %s"
    assert record.args == ("here",)


@pytest.mark.unit
def test_filter_with_no_registered_tokens_passes_records_through() -> None:
    """Show that filter with no registered tokens passes records through."""
    # Arrange
    token_filter = TokenRedactionFilter()

    # Act
    record = make_record(msg="plain")

    # Assert
    assert token_filter.filter(record) is True
    assert record.msg == "plain"


@pytest.mark.unit
def test_register_unregister_and_clear_take_effect_immediately() -> None:
    """Show that register unregister and clear take effect immediately."""
    # Arrange
    token_filter = TokenRedactionFilter()
    token_filter.register(token="0123456789abcdef")
    token_filter.register(token="fedcba9876543210")

    token_filter.unregister(token="0123456789abcdef")
    first = make_record(msg="%s %s", args=("0123456789abcdef", "fedcba9876543210"))

    # Act
    token_filter.filter(first)

    # Assert
    assert first.getMessage() == "0123456789abcdef ...3210"

    token_filter.clear()
    second = make_record(msg="%s", args=("fedcba9876543210",))
    token_filter.filter(second)
    assert second.getMessage() == "fedcba9876543210"


@pytest.mark.unit
def test_filter_never_drops_a_record() -> None:
    """Show that filter never drops a record."""
    # Arrange
    token_filter = TokenRedactionFilter()

    # Act
    token_filter.register(token="0123456789abcdef")

    # Assert
    assert token_filter.filter(make_record(msg="0123456789abcdef")) is True


@pytest.mark.unit
@given(
    tokens=st.lists(
        st.text(alphabet=TOKEN_ALPHABET, min_size=5, max_size=40),
        min_size=1,
        max_size=4,
    ),
    words=st.lists(st.text(alphabet=TOKEN_ALPHABET, max_size=40), max_size=6),
)
def test_masked_text_never_contains_a_token_and_masking_is_idempotent(
    tokens: list[str], words: list[str]
) -> None:
    """Show that masked text never contains a token and masking is idempotent."""
    # Arrange
    text = " ".join([*words, *tokens])

    # Act
    masked = mask_text(text=text, tokens=tokens)

    # Assert
    assert all(token not in masked for token in tokens)
    assert mask_text(text=masked, tokens=tokens) == masked
