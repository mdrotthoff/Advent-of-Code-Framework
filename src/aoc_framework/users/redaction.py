"""Token masking and log redaction.

Tokens are credentials: they must never appear in full in logs, errors, or output
(FR-007). This module is the single place that decides how a token is shown, and it
provides the logging filter that masks tokens in records emitted by the upstream
``aocd`` library, which logs raw tokens.
"""

from __future__ import annotations

# Standard libraries
import logging
import threading
from typing import TYPE_CHECKING

# Third-party packages
# None

# Local application
# None

if TYPE_CHECKING:
    from collections.abc import Iterable

MASK_PREFIX = "..."
VISIBLE_CHARACTERS = 4
AOCD_LOGGER_NAME = "aocd"


def mask_token(token: str) -> str:
    """Return the safe, short form of a token.

    Args:
        token: The full token (or any secret value).

    Returns:
        ``...`` followed by the last four characters, or just ``...`` when the token
        has four characters or fewer.
    """
    if len(token) <= VISIBLE_CHARACTERS:
        return MASK_PREFIX
    return MASK_PREFIX + token[-VISIBLE_CHARACTERS:]


def mask_text(text: str, tokens: Iterable[str]) -> str:
    """Replace every occurrence of each token in ``text`` with its masked form.

    Args:
        text: The text that may contain tokens.
        tokens: The tokens to hide; empty strings are ignored.

    Returns:
        The text with every token masked. Longer tokens are replaced first, so a
        token that is a prefix of another is never left partly visible.
    """
    for token in sorted({token for token in tokens if token}, key=len, reverse=True):
        text = text.replace(token, mask_token(token=token))
    return text


class TokenRedactionFilter(logging.Filter):
    """A logging filter that masks registered tokens in log records.

    The filter never drops a record; it only rewrites the message when a registered
    token occurs in it.
    """

    # Initialization
    def __init__(self) -> None:
        """Create a filter with no registered tokens."""
        super().__init__()
        self._tokens: set[str] = set()
        self._lock = threading.Lock()

    # Public methods
    def clear(self) -> None:
        """Stop masking every token."""
        with self._lock:
            self._tokens.clear()

    def filter(self, record: logging.LogRecord) -> bool:
        """Mask registered tokens in ``record`` and let it through.

        Args:
            record: The record being logged.

        Returns:
            Always ``True``.
        """
        with self._lock:
            tokens = tuple(self._tokens)
        if not tokens:
            return True
        message = record.getMessage()
        masked = mask_text(text=message, tokens=tokens)
        if masked != message:
            record.msg = masked
            record.args = ()
        return True

    def register(self, token: str) -> None:
        """Start masking ``token`` in every record this filter sees.

        Args:
            token: The token to hide.
        """
        with self._lock:
            self._tokens.add(token)

    def unregister(self, token: str) -> None:
        """Stop masking ``token``.

        Args:
            token: The token to stop hiding; unknown tokens are ignored.
        """
        with self._lock:
            self._tokens.discard(token)


TOKEN_FILTER = TokenRedactionFilter()


def attach_to_aocd_loggers() -> None:
    """Attach the shared filter to the ``aocd`` logger and each ``aocd.*`` logger.

    A logger's filters apply only to records created by that logger, not by its
    children, so the filter is attached to each logger individually. Call this again
    after importing aocd to cover loggers created by the import. Attaching is
    idempotent.
    """
    names = {AOCD_LOGGER_NAME}
    names.update(
        name
        for name in logging.root.manager.loggerDict
        if name.startswith(f"{AOCD_LOGGER_NAME}.")
    )
    for name in sorted(names):
        logger = logging.getLogger(name)
        if TOKEN_FILTER not in logger.filters:
            logger.addFilter(TOKEN_FILTER)
