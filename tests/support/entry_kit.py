"""The entry kit: the fakes a manual token entry needs (used by the manual tests)."""

from __future__ import annotations

# Standard libraries
from dataclasses import dataclass
from typing import TYPE_CHECKING

# Third-party packages
import pytest

# Local application
from aoc_framework.users.manual import enter_token

if TYPE_CHECKING:
    from collections.abc import Callable
    from pathlib import Path

    from aoc_framework.users.registration import Registration
    from tests.support.fake_owner import OwnerFake
    from tests.support.users_cli import FakePrompt

__all__ = ["entry"]


@dataclass
class EntryKit:
    """The fakes a token entry needs: a data folder, a scripted prompt and a site."""

    directory: Path
    fake_prompt: Callable[..., FakePrompt]
    owner_of: OwnerFake

    def enter(self, *values: str) -> Registration:
        """Run ``enter_token`` with a prompt that returns ``values`` in turn."""
        prompt = self.fake_prompt(*values)
        self.prompt = prompt
        return enter_token(prompt=prompt, owner_of=self.owner_of)

    def knows(self, token: str, owner: str) -> None:
        """Teach the fake site that ``token`` belongs to ``owner``."""
        self.owner_of.owners[token] = owner


@pytest.fixture
def entry(
    configured_data_dir: Path,
    terminal: None,
    fake_prompt: Callable[..., FakePrompt],
    fake_owner_of: OwnerFake,
) -> EntryKit:
    """An interactive terminal, an empty data folder, a scripted prompt, a fake site."""
    assert terminal is None
    return EntryKit(
        directory=configured_data_dir, fake_prompt=fake_prompt, owner_of=fake_owner_of
    )
