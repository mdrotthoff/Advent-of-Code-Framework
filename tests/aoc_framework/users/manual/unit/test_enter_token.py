"""Unit tests for ``enter_token``: verified before anything is stored (feature 004)."""

import annotationlib
import inspect
import logging
from typing import TYPE_CHECKING

import pytest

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
    from collections.abc import Callable

TOKEN = "n3wn3wn3wn3wn3wn"
OTHER = "0th3r0th3r0th3r"
OCTOCAT = "github.octocat.111"


@pytest.mark.unit
def test_a_live_token_creates_the_account_under_its_derived_name(
    entry, read_accounts
) -> None:
    entry.knows(TOKEN, OCTOCAT)

    result = entry.enter(TOKEN)

    assert (result.name, result.outcome) == ("github-octocat", Outcome.CREATED)
    assert read_accounts()["github-octocat"]["token"] == TOKEN
    assert TOKEN not in repr(result)


@pytest.mark.unit
@pytest.mark.parametrize("typed", [f"  {TOKEN}  ", f"{TOKEN}\n", f"\t{TOKEN}\r\n"])
def test_whitespace_around_the_token_is_never_stored(
    entry, read_accounts, typed: str
) -> None:
    entry.knows(TOKEN, OCTOCAT)

    entry.enter(typed)

    assert read_accounts()["github-octocat"]["token"] == TOKEN
    assert entry.owner_of.calls == [TOKEN]


@pytest.mark.unit
def test_the_terminal_is_checked_before_the_prompt_is_used(
    entry, set_tty: Callable[[bool], None]
) -> None:
    set_tty(False)

    with pytest.raises(NotInteractiveError):
        entry.enter(TOKEN)

    assert entry.prompt.prompts == []
    assert entry.owner_of.calls == []
    assert not (entry.directory / "accounts.json").exists()


@pytest.mark.unit
@pytest.mark.parametrize("typed", ["", "   ", "\n", "\t \r\n"])
def test_an_empty_entry_stores_nothing_and_verifies_nothing(entry, typed: str) -> None:
    with pytest.raises(NoTokenEnteredError):
        entry.enter(typed)

    assert entry.owner_of.calls == []
    assert not (entry.directory / "accounts.json").exists()


@pytest.mark.unit
def test_the_end_of_input_counts_as_no_token(entry) -> None:
    def hang_up(prompt: str = "", stream: object | None = None) -> str:
        del prompt, stream
        raise EOFError

    with pytest.raises(NoTokenEnteredError):
        enter_token(prompt=hang_up, owner_of=entry.owner_of)

    assert entry.owner_of.calls == []


@pytest.mark.unit
def test_the_token_is_masked_before_it_is_verified(entry) -> None:
    entry.knows(TOKEN, OCTOCAT)
    leaks: list[str] = []

    def lookup(token: str) -> str:
        record = logging.LogRecord("aocd", logging.INFO, __file__, 1, token, (), None)
        from aoc_framework.users.redaction import TOKEN_FILTER  # noqa: PLC0415

        TOKEN_FILTER.filter(record)
        leaks.append(record.getMessage())
        return OCTOCAT

    enter_token(prompt=entry.fake_prompt(TOKEN), owner_of=lookup)

    assert leaks != []
    assert all(TOKEN not in message for message in leaks)


@pytest.mark.unit
def test_a_dead_token_is_refused_without_showing_it(entry) -> None:
    with pytest.raises(ExpiredTokenError) as caught:
        entry.enter(TOKEN)

    assert TOKEN not in str(caught.value)
    assert "enter_token()" in str(caught.value)
    assert not (entry.directory / "accounts.json").exists()


@pytest.mark.unit
def test_an_unreachable_site_stores_nothing(entry) -> None:
    entry.owner_of.failure = OSError("down")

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
    entry, owner: str, error: type[Exception]
) -> None:
    entry.knows(TOKEN, owner)

    with pytest.raises(error):
        entry.enter(TOKEN)

    assert not (entry.directory / "accounts.json").exists()


@pytest.mark.unit
def test_the_outcomes_are_adopted_and_then_token_replaced(
    entry, write_accounts
) -> None:
    write_accounts({"uat-a": {"token": TOKEN}})
    entry.knows(TOKEN, OCTOCAT)
    entry.knows(OTHER, OCTOCAT)

    adopted = entry.enter(TOKEN)
    replaced = entry.enter(OTHER)

    assert adopted.outcome is Outcome.ADOPTED
    assert (replaced.name, replaced.outcome) == (
        "github-octocat",
        Outcome.TOKEN_REPLACED,
    )


@pytest.mark.unit
def test_a_token_held_by_another_entry_is_refused(entry, write_accounts) -> None:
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

    with pytest.raises(DuplicateTokenError):
        entry.enter(TOKEN)


@pytest.mark.unit
def test_no_parameter_can_carry_a_token() -> None:
    parameters = inspect.signature(
        enter_token, annotation_format=annotationlib.Format.FORWARDREF
    ).parameters

    assert list(parameters) == ["prompt", "owner_of"]
    assert all(p.kind is inspect.Parameter.KEYWORD_ONLY for p in parameters.values())


@pytest.mark.unit
def test_the_prompt_text_never_contains_a_token(entry) -> None:
    entry.knows(TOKEN, OCTOCAT)

    entry.enter(TOKEN)

    assert all(TOKEN not in text for text in entry.prompt.prompts)
    assert entry.prompt.prompts


@pytest.mark.unit
def test_nothing_is_printed_or_logged(
    entry, capsys: pytest.CaptureFixture[str], caplog: pytest.LogCaptureFixture
) -> None:
    entry.knows(TOKEN, OCTOCAT)

    with caplog.at_level(logging.DEBUG):
        entry.enter(TOKEN)

    captured = capsys.readouterr()
    assert TOKEN not in captured.out + captured.err + caplog.text
