"""Unit tests for ``enter_token``: verified before anything is stored (feature 004)."""

from __future__ import annotations

# Standard libraries
import inspect
import logging
from typing import TYPE_CHECKING

# Third-party packages
import pytest

# Local application
from aoc_framework.users import enter_token
from aoc_framework.users.errors import (
    AccountNotRecordedError,
    DuplicateTokenError,
    ExpiredTokenError,
    NameNotDerivableError,
    NotInteractiveError,
    NoTokenEnteredError,
    VerificationUnavailableError,
)
from aoc_framework.users.registration import Outcome

if TYPE_CHECKING:
    from collections.abc import Callable, Mapping
    from pathlib import Path

    from tests.support.entry_kit import EntryKit

TOKEN = "n3wn3wn3wn3wn3wn"
OTHER = "0th3r0th3r0th3r"
OCTOCAT = "github.octocat.111"


@pytest.mark.unit
def test_a_live_token_creates_the_account_under_its_derived_name(
    entry: EntryKit, read_accounts: Callable[[], dict[str, object]]
) -> None:
    """Show that a live token creates the account under its derived name."""
    # Arrange
    entry.knows(TOKEN, OCTOCAT)

    # Act
    result = entry.enter(TOKEN)

    # Assert
    assert (result.name, result.outcome) == ("github-octocat", Outcome.CREATED)
    assert read_accounts()["github-octocat"]["token"] == TOKEN  # pyrefly: ignore[bad-index]  # read_accounts returns the raw document as dict[str, object]
    assert TOKEN not in repr(result)


@pytest.mark.unit
@pytest.mark.parametrize("typed", [f"  {TOKEN}  ", f"{TOKEN}\n", f"\t{TOKEN}\r\n"])
def test_whitespace_around_the_token_is_never_stored(
    entry: EntryKit, read_accounts: Callable[[], dict[str, object]], typed: str
) -> None:
    """Show that whitespace around the token is never stored."""
    # Arrange
    entry.knows(TOKEN, OCTOCAT)

    # Act
    entry.enter(typed)

    # Assert
    assert read_accounts()["github-octocat"]["token"] == TOKEN  # pyrefly: ignore[bad-index]  # read_accounts returns the raw document as dict[str, object]
    assert entry.owner_of.calls == [TOKEN]


@pytest.mark.unit
def test_the_terminal_is_checked_before_the_prompt_is_used(
    entry: EntryKit, set_tty: Callable[[bool], None]
) -> None:
    """Show that the terminal is checked before the prompt is used."""
    # Arrange
    set_tty(False)

    # Act / Assert
    with pytest.raises(NotInteractiveError):
        entry.enter(TOKEN)

    assert entry.prompt.prompts == []
    assert entry.owner_of.calls == []
    assert not (entry.directory / "accounts.json").exists()


@pytest.mark.unit
@pytest.mark.parametrize("typed", ["", "   ", "\n", "\t \r\n"])
def test_an_empty_entry_stores_nothing_and_verifies_nothing(
    entry: EntryKit, typed: str
) -> None:
    """Show that an empty entry stores nothing and verifies nothing."""
    # Act / Assert
    with pytest.raises(NoTokenEnteredError):
        entry.enter(typed)

    assert entry.owner_of.calls == []
    assert not (entry.directory / "accounts.json").exists()


@pytest.mark.unit
def test_the_end_of_input_counts_as_no_token(entry: EntryKit) -> None:
    """Show that the end of input counts as no token."""

    # Arrange
    def hang_up(prompt: str = "", stream: object | None = None) -> str:
        del prompt, stream
        raise EOFError

    # Act / Assert
    with pytest.raises(NoTokenEnteredError):
        enter_token(prompt=hang_up, owner_of=entry.owner_of)

    assert entry.owner_of.calls == []


@pytest.mark.unit
def test_the_token_is_masked_before_it_is_verified(entry: EntryKit) -> None:
    """Show that the token is masked before it is verified."""
    # Arrange
    entry.knows(TOKEN, OCTOCAT)
    leaks: list[str] = []

    def lookup(token: str) -> str:
        record = logging.LogRecord("aocd", logging.INFO, __file__, 1, token, (), None)
        from aoc_framework.users.redaction import TOKEN_FILTER  # noqa: PLC0415  # imported when the test runs

        TOKEN_FILTER.filter(record)
        leaks.append(record.getMessage())
        return OCTOCAT

    # Act
    enter_token(prompt=entry.fake_prompt(TOKEN), owner_of=lookup)

    # Assert
    assert leaks != []
    assert all(TOKEN not in message for message in leaks)


@pytest.mark.unit
def test_a_dead_token_is_refused_without_showing_it(entry: EntryKit) -> None:
    """Show that a dead token is refused without showing it."""
    # Act / Assert
    with pytest.raises(ExpiredTokenError) as caught:
        entry.enter(TOKEN)

    assert TOKEN not in str(caught.value)
    assert "enter_token()" in str(caught.value)
    assert not (entry.directory / "accounts.json").exists()


@pytest.mark.unit
def test_an_unreachable_site_stores_nothing(entry: EntryKit) -> None:
    """Show that an unreachable site stores nothing."""
    # Arrange
    entry.owner_of.failure = OSError("down")

    # Act / Assert
    with pytest.raises(VerificationUnavailableError):
        entry.enter(TOKEN)

    assert not (entry.directory / "accounts.json").exists()


@pytest.mark.unit
@pytest.mark.parametrize(
    ("owner", "error"),
    [
        ("github.octocat.not-a-number", AccountNotRecordedError),
        ("mastodon.someone.5", NameNotDerivableError),
    ],
)
def test_an_unusable_account_stores_nothing(
    entry: EntryKit, owner: str, error: type[Exception]
) -> None:
    """Show that an unusable account stores nothing."""
    # Arrange
    entry.knows(TOKEN, owner)

    # Act / Assert
    with pytest.raises(error):
        entry.enter(TOKEN)

    assert not (entry.directory / "accounts.json").exists()


@pytest.mark.unit
def test_the_outcomes_are_adopted_and_then_token_replaced(
    entry: EntryKit,
    write_accounts: Callable[[Mapping[str, Mapping[str, object]]], Path],
) -> None:
    """Show that the outcomes are adopted and then token replaced."""
    # Arrange
    write_accounts({"uat-a": {"token": TOKEN}})
    entry.knows(TOKEN, OCTOCAT)
    entry.knows(OTHER, OCTOCAT)

    adopted = entry.enter(TOKEN)

    # Act
    replaced = entry.enter(OTHER)

    # Assert
    assert adopted.outcome is Outcome.ADOPTED
    assert (replaced.name, replaced.outcome) == (
        "github-octocat",
        Outcome.TOKEN_REPLACED,
    )


@pytest.mark.unit
def test_a_token_held_by_another_entry_is_refused(
    entry: EntryKit,
    write_accounts: Callable[[Mapping[str, Mapping[str, object]]], Path],
) -> None:
    """Show that a token held by another entry is refused."""
    # Arrange
    write_accounts(
        {
            "sam": {
                "token": TOKEN,
                "provider": "google",
                "account_name": "sam",
                "account_id": "222",
            }
        }
    )
    entry.knows(TOKEN, OCTOCAT)

    # Act / Assert
    with pytest.raises(DuplicateTokenError):
        entry.enter(TOKEN)


@pytest.mark.unit
def test_no_parameter_can_carry_a_token() -> None:
    """Show that no parameter can carry a token."""
    # Act
    parameters = inspect.signature(enter_token).parameters

    # Assert
    assert list(parameters) == ["prompt", "owner_of"]


@pytest.mark.unit
def test_the_prompt_text_never_contains_a_token(entry: EntryKit) -> None:
    """Show that the prompt text never contains a token."""
    # Arrange
    entry.knows(TOKEN, OCTOCAT)

    # Act
    entry.enter(TOKEN)

    # Assert
    assert all(TOKEN not in text for text in entry.prompt.prompts)
    assert entry.prompt.prompts


@pytest.mark.unit
def test_nothing_is_printed_or_logged(
    entry: EntryKit,
    capsys: pytest.CaptureFixture[str],
    caplog: pytest.LogCaptureFixture,
) -> None:
    """Show that nothing is printed or logged."""
    # Arrange
    entry.knows(TOKEN, OCTOCAT)

    # Act
    with caplog.at_level(logging.DEBUG):
        entry.enter(TOKEN)

    # Assert
    captured = capsys.readouterr()
    assert TOKEN not in captured.out + captured.err + caplog.text
