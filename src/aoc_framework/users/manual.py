"""Manual token entry: paste the session token into a hidden prompt (feature 004).

For machines with no display or no Firefox. The token is read from a hidden prompt in an
interactive terminal, never from a parameter, an argument or the environment; it is
verified with Advent of Code before anything is stored, and the account is then
registered exactly as :func:`aoc_framework.users.acquire.sign_in` registers it.
"""

import getpass
from typing import TYPE_CHECKING

from aoc_framework.users._aocd import aocd_get_owner
from aoc_framework.users.acquire import require_terminal
from aoc_framework.users.errors import AccountNotRecordedError, NoTokenEnteredError
from aoc_framework.users.models import verify_token
from aoc_framework.users.redaction import TOKEN_FILTER
from aoc_framework.users.registry import account_book

if TYPE_CHECKING:
    from collections.abc import Callable

    from aoc_framework.users.models import OwnerLookup
    from aoc_framework.users.registration import Registration

PROMPT = "Advent of Code session token (hidden): "


def enter_token(
    *,
    prompt: Callable[[str], str] = getpass.getpass,
    owner_of: OwnerLookup = aocd_get_owner,
) -> Registration:
    """Read a session token from a hidden prompt and register its account.

    Run it in a real terminal (the prompt hides what you type); get the token from the
    ``session`` cookie of adventofcode.com after signing in with your browser. Nothing
    is stored unless Advent of Code accepts the token.

    Args:
        prompt: Reads the hidden value (``getpass.getpass``; tests pass a fake).
        owner_of: The owner lookup used to verify the token.

    Returns:
        The local name used, the account, and what was done; never the token.

    Raises:
        NotInteractiveError: If there is no interactive terminal (checked first).
        NoTokenEnteredError: If nothing, or only whitespace, was entered.
        ExpiredTokenError: If the token is dead.
        VerificationUnavailableError: If Advent of Code could not be reached.
        AccountNotRecordedError: If the account cannot be determined.
        NameNotDerivableError: If the provider is not supported.
        DuplicateTokenError: If another entry holds the token.
        NameInUseError: If an entry without a verified account uses the name.
    """
    require_terminal(operation="enter_token")
    try:
        token = prompt(PROMPT).strip()
    except EOFError:
        token = ""
    if not token:
        raise NoTokenEnteredError
    TOKEN_FILTER.register(token=token)  # before anything could log it
    details = verify_token(name=None, token=token, owner_of=owner_of)
    if not details.is_determinable:
        raise AccountNotRecordedError(name=None)
    return account_book().register(details=details, token=token)
