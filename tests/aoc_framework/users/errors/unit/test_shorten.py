"""Unit tests for ``shorten``: a long value is never shown in full."""

import pytest

from aoc_framework.users.errors import shorten


@pytest.mark.unit
def test_short_text_is_kept_whole() -> None:
    assert shorten(text="abc") == "abc"
    assert shorten(text="x" * 24) == "x" * 24


@pytest.mark.unit
def test_long_text_is_cut_at_24_characters_with_an_ellipsis() -> None:
    cut = shorten(text="y" * 40)

    assert cut == "y" * 24 + "..."
    assert len(cut) == 27
