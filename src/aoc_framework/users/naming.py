"""Derive a local name from an Advent of Code account (feature 004, FR-002 to FR-006).

A local name is the handle by which the owner names an account. It is always derived
as ``<provider>-<account name>``, so ``get_user(name=...)`` reads the way the account
does. The rule is a pure function: no file, no network, no token.
"""

# Standard libraries
import re
import unicodedata
from collections.abc import Collection

# Third-party packages
# None
# Local application
from aoc_framework.users.errors import NameNotDerivableError
from aoc_framework.users.models import AccountDetails
from aoc_framework.users.store import MAX_NAME_LENGTH, PROVIDERS

SUPPORTED_PROVIDERS = PROVIDERS - {"unknown"}
GENERIC_SLUG = "account"
FIRST_SUFFIX_DIGITS = 4
NON_NAME_RUN = re.compile(r"[^a-z0-9]+")


def _slug(account_name: str) -> str:
    """Fold an account name to lower-case ASCII words joined by single hyphens.

    Characters without an ASCII form (for example ``ø`` or Chinese characters) are
    dropped, so the result can be empty. The recorded name ``unknown`` (the site did
    not reveal the name) counts as empty.
    """
    if account_name == "unknown":
        return ""
    folded = unicodedata.normalize("NFKD", account_name)
    ascii_text = folded.encode("ascii", "ignore").decode("ascii").lower()
    return NON_NAME_RUN.sub("-", ascii_text).strip("-")


def derive_name(details: AccountDetails, taken: Collection[str] = ()) -> str:
    """Return the local name for an account.

    The name is the provider, a hyphen and the folded account name, cut to 32
    characters without a trailing hyphen. When that name is in ``taken``, or the account
    name folds to nothing (it becomes ``account``, which says nothing about the
    account), a hyphen and the last digits of the account id are added: four digits
    first, then one more at a time until the name is free, all within 32 characters.

    Args:
        details: The verified account.
        taken: Local names held by *different* verified accounts. It must not contain
            the name that this account already holds itself.

    Returns:
        A valid local name that is not in ``taken``.

    Raises:
        NameNotDerivableError: If the provider is unknown or not supported.
        ValueError: If no unique name fits in 32 characters (``taken`` held every
            candidate; this is a caller error, not a data problem).
    """
    provider = details.provider
    if provider not in SUPPORTED_PROVIDERS:
        raise NameNotDerivableError(provider=provider)
    slug = _slug(account_name=details.account_name)
    generic = not slug
    full = f"{provider}-{slug or GENERIC_SLUG}"
    base = full[:MAX_NAME_LENGTH].rstrip("-")
    if not generic and base not in taken:
        return base
    digits = details.account_id
    shortest = min(FIRST_SUFFIX_DIGITS, len(digits))
    for count in range(shortest, len(digits) + 1):
        suffix = f"-{digits[-count:]}"
        room = MAX_NAME_LENGTH - len(suffix)
        if room < len(provider) + 2:  # provider, hyphen and at least one more character
            break
        candidate = full[:room].rstrip("-") + suffix
        if candidate not in taken:
            return candidate
    message = "no unique local name fits in 32 characters for this account"
    raise ValueError(message)
