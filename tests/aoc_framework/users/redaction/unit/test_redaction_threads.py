"""Unit tests for the thread safety of the redaction filter (behavior file review)."""

from __future__ import annotations

# Standard libraries
import logging
import threading
from typing import TYPE_CHECKING, Self

# Third-party packages
import pytest

# Local application
from aoc_framework.users.redaction import TokenRedactionFilter

if TYPE_CHECKING:
    from types import TracebackType

THREADS = 8
TOKENS_PER_THREAD = 40


class CountingLock:
    """A stand-in lock that counts how often it is taken."""

    def __init__(self) -> None:
        """Start with no acquisitions."""
        self.taken = 0

    def __enter__(self) -> Self:
        """Count one acquisition."""
        self.taken += 1
        return self

    def __exit__(
        self,
        exc_type: type[BaseException] | None,
        exc: BaseException | None,
        traceback: TracebackType | None,
    ) -> None:
        """Release nothing; the stand-in never blocks."""


def record_of(text: str) -> logging.LogRecord:
    """Build a log record that holds ``text``."""
    return logging.LogRecord("aocd.utils", logging.INFO, __file__, 1, text, (), None)


@pytest.mark.unit
def test_tokens_registered_from_several_threads_are_all_masked() -> None:
    """Show that tokens registered from several threads are all masked."""
    # Arrange
    token_filter = TokenRedactionFilter()
    tokens = [
        f"token-{thread:02d}-{index:03d}-abcd"
        for thread in range(THREADS)
        for index in range(TOKENS_PER_THREAD)
    ]

    def register_slice(thread: int) -> None:
        for token in tokens[thread::THREADS]:
            token_filter.register(token=token)

    workers = [
        threading.Thread(target=register_slice, args=(thread,))
        for thread in range(THREADS)
    ]

    # Act
    for worker in workers:
        worker.start()
    for worker in workers:
        worker.join()
    record = record_of(" ".join(tokens))
    token_filter.filter(record)

    # Assert
    assert not any(token in record.getMessage() for token in tokens)


@pytest.mark.unit
def test_every_change_and_every_read_of_the_token_set_takes_the_lock() -> None:
    """Show that register, unregister, clear and filter each take the lock."""
    # Arrange
    token_filter = TokenRedactionFilter()
    lock = CountingLock()
    token_filter._lock = lock  # type: ignore[assignment]  # noqa: SLF001  # stand-in

    # Act
    token_filter.register(token="made-up-token")
    token_filter.filter(record_of("text"))
    token_filter.unregister(token="made-up-token")
    token_filter.clear()

    # Assert
    assert lock.taken == 4


@pytest.mark.unit
def test_unregistering_a_token_that_was_never_registered_changes_nothing() -> None:
    """Show that unregistering an unknown token raises nothing and keeps the rest."""
    # Arrange
    token_filter = TokenRedactionFilter()
    token_filter.register(token="0123456789abcdef")

    # Act
    token_filter.unregister(token="never-registered")
    record = record_of("0123456789abcdef")
    token_filter.filter(record)

    # Assert
    assert record.getMessage() == "...cdef"
