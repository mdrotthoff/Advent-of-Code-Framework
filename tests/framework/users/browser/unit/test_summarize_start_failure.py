"""Unit tests for reducing a browser start failure to its cause (issue #3)."""

import pytest
from hypothesis import given
from hypothesis import strategies as st

from framework.users.browser import summarize_start_failure


@pytest.mark.unit
def test_a_selenium_manager_failure_is_reduced_to_its_message(
    selenium_manager_blob: str,
) -> None:
    result = summarize_start_failure(text=selenium_manager_blob)

    assert result == "Browser path does not exist: /nonexistent/firefox"


@pytest.mark.unit
def test_a_double_quoted_message_with_an_apostrophe_is_kept_whole() -> None:
    text = 'x {"code": 65, "message": "Can\'t find the browser", "driver_path": ""}'

    assert summarize_start_failure(text=text) == "Can't find the browser"


@pytest.mark.unit
@pytest.mark.parametrize(
    ("text", "expected"),
    [
        (
            "Message: binary is not a Firefox executable\n",
            "binary is not a Firefox executable",
        ),
        ("Message: first line\nStacktrace:\n  at foo\nmore", "first line"),
        ("plain text without a prefix", "plain text without a prefix"),
        ("\n\n  Message:   spaced    out  \n  second", "spaced out"),
        ("", "unknown error"),
        ("  \n \t \n", "unknown error"),
        ("Message: \nStacktrace:\nabc", "unknown error"),
    ],
)
def test_other_failures_keep_only_their_first_line(text: str, expected: str) -> None:
    assert summarize_start_failure(text=text) == expected


@pytest.mark.unit
def test_a_very_long_line_is_truncated_with_an_ellipsis() -> None:
    result = summarize_start_failure(text="x" * 500)

    assert len(result) == 200
    assert result.endswith("...")


@pytest.mark.unit
def test_the_limit_can_be_chosen() -> None:
    assert summarize_start_failure(text="abcdefghij", limit=8) == "abcde..."
    assert summarize_start_failure(text="abcdefgh", limit=8) == "abcdefgh"


@pytest.mark.unit
@given(text=st.text())
def test_the_summary_is_always_one_short_line(text: str) -> None:
    result = summarize_start_failure(text=text)

    assert result
    assert "\n" not in result
    assert "\r" not in result
    assert len(result) <= 200
