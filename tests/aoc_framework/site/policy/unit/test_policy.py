"""Unit tests for the request policy: identification and gate on a client (FR-001..004).

The client here is a plain stand-in with the two attributes the policy touches, so these
tests need no aocd and no network.
"""

from __future__ import annotations

# Standard libraries
import re
from dataclasses import replace
from types import SimpleNamespace
from typing import TYPE_CHECKING

# Third-party packages
import pytest

# Local application
from aoc_framework.site import policy
from aoc_framework.site.errors import (
    InvalidSettingError,
    ProjectIdentityError,
    SettingsFileDamagedError,
)
from aoc_framework.site.gate import RequestGate
from aoc_framework.site.identity import DEFAULT_CONTACT_EMAIL, user_agent
from aoc_framework.site.settings import (
    DEFAULTS,
    SiteSettings,
    set_contact_email,
    set_request_gap,
)

if TYPE_CHECKING:
    from collections.abc import Callable
    from pathlib import Path

    from tests.support.clocks import FakeClock, FakeSleeper

UPSTREAM = "upstream-agent/1.0 (someone-else@example.org)"
IDENTIFICATION = re.compile(r"[A-Za-z0-9._+-]+/[A-Za-z0-9._+-]+( \([^ ()]+@[^ ()]+\))?")


class FakeClient:
    """The parts of aocd's client the policy replaces."""

    def __init__(self) -> None:
        """Start with the upstream header and an upstream limiter."""
        self.pool_manager = SimpleNamespace(
            headers={"User-Agent": UPSTREAM}, connection_pool_kw={}
        )
        self.limited = 0
        self._limiter = self._upstream_limiter

    def _upstream_limiter(self) -> None:
        self.limited += 1


class Source:
    """A settings source a test can change between requests."""

    def __init__(
        self, *, contact: str = DEFAULT_CONTACT_EMAIL, gap: float = 2.0
    ) -> None:
        """Start with these values."""
        self.settings = replace(DEFAULTS, contact_email=contact, request_gap=gap)

    def __call__(self) -> SiteSettings:
        """Return the current settings."""
        return self.settings


def installed(
    *, fake_clock: FakeClock, fake_sleeper: FakeSleeper, source: Source | None = None
) -> tuple[FakeClient, RequestGate, RequestGate, Source]:
    """Install the policy on a fake client with an injected gate and source."""
    client = FakeClient()
    source = source or Source()
    gate = RequestGate(
        gap_provider=lambda: source().request_gap,
        clock=fake_clock.now,
        sleeper=fake_sleeper,
    )
    returned = policy.install(client=client, gate=gate, settings_source=source)
    return client, gate, returned, source


@pytest.mark.unit
def test_install_returns_the_gate_and_changes_nothing_a_request_has_not_asked_for(
    fake_clock: FakeClock, fake_sleeper: FakeSleeper, configured_data_dir: Path
) -> None:
    """Show that `install` returns the gate and changes nothing unasked."""
    # Act
    client, gate, returned, _ = installed(
        fake_clock=fake_clock, fake_sleeper=fake_sleeper
    )

    # Assert
    assert returned is gate
    assert client.pool_manager.headers["User-Agent"] == UPSTREAM  # set at first use
    assert client.limited == 0
    assert list(configured_data_dir.iterdir()) == []


@pytest.mark.unit
def test_the_limiter_sets_the_identification_and_waits_on_the_gate(
    fake_clock: FakeClock, fake_sleeper: FakeSleeper
) -> None:
    """Show that the limiter sets the identification and waits on the gate."""
    # Arrange
    client, _, _, _ = installed(fake_clock=fake_clock, fake_sleeper=fake_sleeper)

    # Act
    client._limiter()
    first = client.pool_manager.headers["User-Agent"]
    client._limiter()

    # Assert
    assert first == user_agent(contact_email=DEFAULT_CONTACT_EMAIL)
    assert IDENTIFICATION.fullmatch(first)
    assert fake_sleeper.waits == [2.0]
    assert client.limited == 0  # the upstream limiter is replaced, not stacked


@pytest.mark.unit
def test_a_contact_change_or_an_empty_contact_applies_on_the_next_request(
    fake_clock: FakeClock, fake_sleeper: FakeSleeper
) -> None:
    """Show that a contact change or an empty contact applies on the next request."""
    # Arrange
    client, _, _, source = installed(fake_clock=fake_clock, fake_sleeper=fake_sleeper)

    # Act
    client._limiter()

    source.settings = replace(source.settings, contact_email="me@example.org")
    client._limiter()
    changed = client.pool_manager.headers["User-Agent"]
    source.settings = replace(source.settings, contact_email="")
    client._limiter()

    # Assert
    assert changed.endswith(" (me@example.org)")
    assert client.pool_manager.headers["User-Agent"] == user_agent(contact_email="")
    assert "(" not in client.pool_manager.headers["User-Agent"]


@pytest.mark.unit
def test_merging_the_headers_for_a_request_refreshes_the_identification_first(
    fake_clock: FakeClock, fake_sleeper: FakeSleeper
) -> None:
    """Show that merging the headers refreshes the identification first."""
    # aocd builds ``pool_manager.headers | {"Cookie": ...}`` before it calls the limiter

    # Arrange
    client, _, _, source = installed(fake_clock=fake_clock, fake_sleeper=fake_sleeper)
    source.settings = replace(source.settings, contact_email="new@example.org")

    # Act
    merged = client.pool_manager.headers | {"Cookie": "session=made-up"}

    # Assert
    assert merged == {
        "User-Agent": user_agent(contact_email="new@example.org"),
        "Cookie": "session=made-up",
    }
    assert type(merged) is dict
    assert "Cookie" not in client.pool_manager.headers


@pytest.mark.unit
def test_the_headers_keep_the_entries_they_already_had(
    fake_clock: FakeClock, fake_sleeper: FakeSleeper
) -> None:
    """Show that the headers keep the entries they already had."""
    # Arrange
    client = FakeClient()
    client.pool_manager.headers["Accept"] = "text/html"

    # Act
    policy.install(
        client=client,
        gate=RequestGate(
            gap_provider=lambda: 0.0, clock=fake_clock.now, sleeper=fake_sleeper
        ),
        settings_source=Source(),
    )

    # Assert
    assert client.pool_manager.headers["Accept"] == "text/html"
    assert len(client.pool_manager.headers) == 2


@pytest.mark.unit
def test_installing_again_without_arguments_keeps_the_gate_and_the_header_mapping(
    fake_clock: FakeClock, fake_sleeper: FakeSleeper
) -> None:
    """Show that installing again without arguments keeps the gate and headers."""
    # Arrange
    client, gate, _, _ = installed(fake_clock=fake_clock, fake_sleeper=fake_sleeper)
    limiter = client._limiter
    headers = client.pool_manager.headers

    # Act
    again = policy.install(client=client)

    # Assert
    assert again is gate
    assert client._limiter is limiter
    assert client.pool_manager.headers is headers


@pytest.mark.unit
def test_installing_with_a_new_gate_or_source_replaces_the_installation(
    fake_clock: FakeClock, fake_sleeper: FakeSleeper
) -> None:
    """Show that installing with a new gate or source replaces the installation."""
    # Arrange
    client, gate, _, _ = installed(fake_clock=fake_clock, fake_sleeper=fake_sleeper)
    other_source = Source(contact="other@example.org")
    other_gate = RequestGate(
        gap_provider=lambda: 0.0, clock=fake_clock.now, sleeper=fake_sleeper
    )

    returned = policy.install(
        client=client, gate=other_gate, settings_source=other_source
    )

    # Act
    client._limiter()

    # Assert
    assert returned is other_gate
    assert returned is not gate
    assert client.pool_manager.headers["User-Agent"].endswith("(other@example.org)")


@pytest.mark.unit
def test_an_unusable_contact_stops_the_request_before_the_gate(
    fake_clock: FakeClock, fake_sleeper: FakeSleeper
) -> None:
    """Show that an unusable contact stops the request before the gate."""
    # Arrange
    client, _, _, source = installed(fake_clock=fake_clock, fake_sleeper=fake_sleeper)
    client._limiter()
    source.settings = replace(source.settings, contact_email="a b@example.org")

    # Act / Assert
    with pytest.raises(InvalidSettingError):
        client._limiter()

    assert fake_sleeper.waits == []  # stopped before the gate; nothing went out


@pytest.mark.unit
def test_an_unreadable_project_file_stops_the_request(
    fake_clock: FakeClock, fake_sleeper: FakeSleeper, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Show that an unreadable project file stops the request."""
    # Arrange
    client, _, _, _ = installed(fake_clock=fake_clock, fake_sleeper=fake_sleeper)

    def broken(*, contact_email: str) -> str:
        message = f"unreadable for {contact_email!r}"
        raise ProjectIdentityError(source="aoc_framework._about", reason=message)

    monkeypatch.setattr("aoc_framework.site.identity.user_agent", broken)

    # Act / Assert
    with pytest.raises(ProjectIdentityError):
        client._limiter()


@pytest.mark.unit
def test_the_default_source_is_the_settings_files_and_the_gap_comes_from_them(
    configured_data_dir: Path,
    write_config: Callable[..., Path],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Show that the default source is the settings files and sets the gap."""
    # Arrange
    write_config(configured_data_dir, request_gap=3.0, contact_email="me@example.org")
    recorded: list[float] = []
    monkeypatch.setattr("time.sleep", recorded.append)
    client = FakeClient()

    policy.install(client=client)

    # Act
    client._limiter()
    client._limiter()

    # Assert
    assert client.pool_manager.headers["User-Agent"].endswith(" (me@example.org)")
    assert len(recorded) == 1
    assert 2.0 < recorded[0] <= 3.0


@pytest.mark.unit
def test_the_default_source_follows_the_setters_on_the_next_request(
    configured_data_dir: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Show that the default source follows the setters on the next request."""
    # Arrange
    recorded: list[float] = []
    monkeypatch.setattr("time.sleep", recorded.append)
    client = FakeClient()
    policy.install(client=client)
    client._limiter()

    set_contact_email(address="changed@example.org")
    set_request_gap(seconds=7)
    client._limiter()  # waits for the slot reserved with the old gap (2 s)

    # Act
    client._limiter()  # waits the new gap

    # Assert
    assert client.pool_manager.headers["User-Agent"].endswith("(changed@example.org)")
    assert 0.0 < recorded[0] <= 2.0
    # the patched sleep returns at once, so the second slot is 2 s + 7 s after the first
    assert 8.0 < recorded[1] <= 9.0
    assert (configured_data_dir / "config.json").exists()


@pytest.mark.unit
def test_install_gives_the_pool_a_bounded_connect_and_read_timeout(
    fake_clock: FakeClock, fake_sleeper: FakeSleeper
) -> None:
    """Show that `install` bounds both the connect and the read time of a request."""
    # Act
    client, _, _, _ = installed(fake_clock=fake_clock, fake_sleeper=fake_sleeper)

    # Assert
    timeout = client.pool_manager.connection_pool_kw["timeout"]
    assert timeout.connect_timeout == policy.CONNECT_TIMEOUT
    assert timeout.read_timeout == policy.READ_TIMEOUT
    assert 0 < policy.CONNECT_TIMEOUT <= policy.READ_TIMEOUT <= 120


@pytest.mark.unit
def test_a_damaged_settings_file_stops_the_request(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Show that a damaged settings file stops the request."""
    # Arrange
    client = FakeClient()
    policy.install(client=client)

    def damaged() -> None:
        raise SettingsFileDamagedError(path="config.json")

    monkeypatch.setattr("aoc_framework.site.settings.current_settings", damaged)

    # Act / Assert
    with pytest.raises(SettingsFileDamagedError):
        client._limiter()
