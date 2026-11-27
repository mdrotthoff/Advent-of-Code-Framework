"""Shared fixtures for the sign-in tests (feature 004)."""

from dataclasses import dataclass
from typing import TYPE_CHECKING, Any

import pytest

from aoc_framework.users.acquire import sign_in

if TYPE_CHECKING:
    from pathlib import Path

    from aoc_framework.users.registration import Registration


@dataclass
class SignInKit:
    """The fakes a sign-in needs: a data folder, a fake browser, site and clock."""

    directory: Path
    factory: Any
    sleep: Any
    owner_of: Any

    def prepare(
        self,
        *,
        token: str | None,
        owner: str | None = None,
        gone: bool = False,
    ) -> None:
        """Make the fake owner sign in with ``token``, which belongs to ``owner``."""
        if owner is not None:
            self.owner_of.owners[token] = owner
        self.factory.sign_in(token=token, gone=gone)

    def sign_in(self, *, login_timeout: float = 300.0) -> Registration:
        """Run ``sign_in`` with every collaborator faked."""
        return sign_in(
            driver_factory=self.factory,
            sleep=self.sleep,
            owner_of=self.owner_of,
            login_timeout=login_timeout,
        )

    def sign(self, *, token: str, owner: str) -> Registration:
        """Prepare and run one sign-in."""
        self.prepare(token=token, owner=owner)
        return self.sign_in()


@pytest.fixture
def kit(
    configured_data_dir: Path,
    terminal: None,
    fake_driver_factory,
    fake_sleep,
    fake_owner_of,
) -> SignInKit:
    """An interactive terminal, an empty data folder and the fake browser and site."""
    assert terminal is None
    return SignInKit(
        directory=configured_data_dir,
        factory=fake_driver_factory,
        sleep=fake_sleep,
        owner_of=fake_owner_of,
    )
