"""Unit tests for checking a token is free before it is used (FR-009)."""

from typing import TYPE_CHECKING

import pytest

from aoc_framework.users.errors import DuplicateTokenError
from aoc_framework.users.store import TokenStore

if TYPE_CHECKING:
    from pathlib import Path

TOKEN = "0123456789abcdef"


@pytest.mark.unit
def test_a_token_held_by_another_user_is_refused_without_changing_anything(
    tmp_path: Path,
) -> None:
    store = TokenStore(directory=tmp_path / "aoc-data")
    store.add(name="alex", token=TOKEN)
    before = store.path.read_bytes()

    with pytest.raises(DuplicateTokenError) as raised:
        store.check_available(name="sam", token=TOKEN)

    assert "alex" in str(raised.value)
    assert store.path.read_bytes() == before


@pytest.mark.unit
@pytest.mark.parametrize(
    "name_and_token", [("alex", TOKEN), ("sam", ""), ("sam", "x1")]
)
def test_own_empty_and_unused_tokens_are_available(
    tmp_path: Path, name_and_token: tuple[str, str]
) -> None:
    store = TokenStore(directory=tmp_path / "aoc-data")
    store.add(name="alex", token=TOKEN)
    name, token = name_and_token

    store.check_available(name=name, token=token)


@pytest.mark.unit
def test_check_available_on_a_missing_file_is_fine(tmp_path: Path) -> None:
    store = TokenStore(directory=tmp_path / "aoc-data")

    store.check_available(name="alex", token=TOKEN)

    assert not store.path.exists()
