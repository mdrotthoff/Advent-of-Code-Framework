"""Unit tests for ``sign_in``: an account is created only after verification."""

from __future__ import annotations

# Standard libraries
import logging
from typing import TYPE_CHECKING

# Third-party packages
import pytest

# Local application
from aoc_framework.users.accounts import AccountsFile, Entry
from aoc_framework.users.acquire import refresh_token
from aoc_framework.users.errors import (
    AccountNotRecordedError,
    BrowserClosedError,
    ExpiredTokenError,
    LoginTimeoutError,
    NameNotDerivableError,
    NoDisplayError,
    NotInteractiveError,
    VerificationUnavailableError,
)
from aoc_framework.users.registration import Outcome

if TYPE_CHECKING:
    from collections.abc import Callable, Mapping
    from pathlib import Path

    from tests.support.sign_in_kit import SignInKit

NEW_TOKEN = "n3wn3wn3wn3wn3wn"
OLD_TOKEN = "0ld0ld0ld0ld0ld0"
OCTOCAT = "github.octocat.111"


@pytest.mark.unit
def test_a_verified_sign_in_creates_the_account_under_its_derived_name(
    kit: SignInKit, read_accounts: Callable[[], dict[str, object]]
) -> None:
    """Show that a verified sign in creates the account under its derived name."""
    # Act
    result = kit.sign(token=NEW_TOKEN, owner=OCTOCAT)

    # Assert
    assert (result.name, result.outcome) == ("github-octocat", Outcome.CREATED)
    assert result.account.describe() == "github/octocat"
    assert read_accounts()["github-octocat"]["token"] == NEW_TOKEN  # pyrefly: ignore[bad-index]  # read_accounts returns the raw document as dict[str, object]
    assert kit.factory.driver.visited == ["https://adventofcode.com/auth/login"]
    assert kit.factory.driver.quit_calls == 1


@pytest.mark.unit
def test_nothing_shows_the_token(
    kit: SignInKit, capsys: pytest.CaptureFixture[str], caplog: pytest.LogCaptureFixture
) -> None:
    """Show that nothing shows the token."""
    # Act
    with caplog.at_level(logging.DEBUG):
        result = kit.sign(token=NEW_TOKEN, owner=OCTOCAT)

    # Assert
    captured = capsys.readouterr()
    assert NEW_TOKEN not in captured.out + captured.err + caplog.text
    assert NEW_TOKEN not in repr(result)
    assert "sign in" in captured.err.lower()


@pytest.mark.unit
def test_no_terminal_is_refused_before_a_browser_starts(
    kit: SignInKit, set_tty: Callable[[bool], None]
) -> None:
    """Show that no terminal is refused before a browser starts."""
    # Arrange
    set_tty(False)
    kit.prepare(token=NEW_TOKEN, owner=OCTOCAT)

    # Act / Assert
    with pytest.raises(NotInteractiveError):
        kit.sign_in()

    assert kit.factory.calls == 0
    assert not (kit.directory / "accounts.json").exists()


@pytest.mark.unit
def test_no_display_is_refused_before_a_browser_starts(
    kit: SignInKit, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Show that no display is refused before a browser starts."""
    # Arrange
    monkeypatch.delenv("DISPLAY")
    monkeypatch.delenv("WAYLAND_DISPLAY", raising=False)
    kit.prepare(token=NEW_TOKEN, owner=OCTOCAT)

    # Act / Assert
    with pytest.raises(NoDisplayError):
        kit.sign_in()

    assert kit.factory.calls == 0
    assert not (kit.directory / "accounts.json").exists()


@pytest.mark.unit
def test_a_dead_token_is_refused_naming_sign_in_and_stores_nothing(
    kit: SignInKit,
) -> None:
    """Show that a dead token is refused naming sign in and stores nothing."""
    # Arrange
    kit.prepare(token=NEW_TOKEN)  # the site does not know this token

    # Act / Assert
    with pytest.raises(ExpiredTokenError) as caught:
        kit.sign_in()

    assert "sign_in()" in str(caught.value)
    assert NEW_TOKEN not in str(caught.value)
    assert not (kit.directory / "accounts.json").exists()
    assert kit.factory.driver.quit_calls == 1


@pytest.mark.unit
def test_an_unreachable_site_stores_nothing(kit: SignInKit) -> None:
    """Show that an unreachable site stores nothing."""
    # Arrange
    kit.prepare(token=NEW_TOKEN)
    kit.owner_of.failure = OSError("down")

    # Act / Assert
    with pytest.raises(VerificationUnavailableError):
        kit.sign_in()

    assert not (kit.directory / "accounts.json").exists()


@pytest.mark.unit
@pytest.mark.parametrize(
    ("owner", "error"),
    [
        ("github.octocat.not-a-number", AccountNotRecordedError),
        ("mastodon.someone.5", NameNotDerivableError),
    ],
)
def test_an_unusable_account_stores_nothing(
    kit: SignInKit, owner: str, error: type[Exception]
) -> None:
    """Show that an unusable account stores nothing."""
    # Arrange
    kit.prepare(token=NEW_TOKEN, owner=owner)

    # Act / Assert
    with pytest.raises(error):
        kit.sign_in()

    assert not (kit.directory / "accounts.json").exists()


@pytest.mark.unit
def test_a_closed_window_or_a_timeout_stores_nothing(kit: SignInKit) -> None:
    """Show that a closed window or a timeout stores nothing."""
    # Arrange
    kit.prepare(token=None, gone=True)

    # Act / Assert
    with pytest.raises(BrowserClosedError) as closed:
        kit.sign_in()

    kit.prepare(token=None)
    with pytest.raises(LoginTimeoutError) as timed_out:
        kit.sign_in(login_timeout=3.0)

    assert "sign_in()" in str(closed.value)
    assert "sign_in()" in str(timed_out.value)
    assert not (kit.directory / "accounts.json").exists()
    assert kit.factory.driver.quit_calls == 1


@pytest.mark.unit
def test_the_outcomes_are_adopted_and_then_token_replaced(
    kit: SignInKit, write_accounts: Callable[[Mapping[str, Mapping[str, object]]], Path]
) -> None:
    """Show that the outcomes are adopted and then token replaced."""
    # Arrange
    write_accounts({"uat-a": {"token": NEW_TOKEN}})

    adopted = kit.sign(token=NEW_TOKEN, owner=OCTOCAT)

    # Act
    replaced = kit.sign(token="f4br1cf4br1cf4br", owner=OCTOCAT)

    # Assert
    assert adopted.outcome is Outcome.ADOPTED
    assert (replaced.name, replaced.outcome) == (
        "github-octocat",
        Outcome.TOKEN_REPLACED,
    )


@pytest.mark.unit
def test_refresh_token_stores_the_token_and_the_account_in_one_write(
    kit: SignInKit,
    write_accounts: Callable[[Mapping[str, Mapping[str, object]]], Path],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Show that refresh token stores the token and the account in one write."""
    # Arrange
    write_accounts({"alex": {"token": OLD_TOKEN}})
    kit.prepare(token=NEW_TOKEN, owner=OCTOCAT)
    writes: list[object] = []
    real = AccountsFile.write

    def spy(self: AccountsFile, data: Mapping[str, Entry]) -> None:
        writes.append(dict(data))
        real(self, data)

    monkeypatch.setattr(AccountsFile, "write", spy)

    # Act
    refresh_token(
        name="alex",
        driver_factory=kit.factory,
        sleep=kit.sleep,
        owner_of=kit.owner_of,
    )

    # Assert
    assert len(writes) == 1


@pytest.mark.unit
def test_refresh_of_a_never_verified_entry_records_the_account_without_a_rename(
    kit: SignInKit,
    write_accounts: Callable[[Mapping[str, Mapping[str, object]]], Path],
    read_accounts: Callable[[], dict[str, object]],
) -> None:
    """Show that refreshing a never verified entry records it without a rename."""
    # Arrange
    write_accounts({"alex": {"token": OLD_TOKEN}})
    kit.prepare(token=NEW_TOKEN, owner=OCTOCAT)

    # Act
    refresh_token(
        name="alex",
        driver_factory=kit.factory,
        sleep=kit.sleep,
        owner_of=kit.owner_of,
    )

    # Assert
    entries = read_accounts()
    assert list(entries) == ["alex"]
    assert entries["alex"]["account_name"] == "octocat"  # pyrefly: ignore[bad-index]  # read_accounts returns the raw document as dict[str, object]
    assert entries["alex"]["token"] == NEW_TOKEN  # pyrefly: ignore[bad-index]  # read_accounts returns the raw document as dict[str, object]
