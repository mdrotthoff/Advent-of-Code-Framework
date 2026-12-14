"""Caching of Advent of Code site pages (extension layer over aocd)."""

# Standard libraries
# None

# Third-party packages
# None

# Local application
from aoc_framework.cache.errors import (
    CacheDirectoryError,
    CacheError,
    InitialPageUnavailableError,
    InvalidAccountIdError,
    InvalidPuzzleDateError,
    PageNotRecognisedError,
)
from aoc_framework.cache.layout import CacheLayout, PuzzlePaths
from aoc_framework.cache.puzzle import CachedPuzzle

__all__ = [
    "CacheDirectoryError",
    "CacheError",
    "CacheLayout",
    "CachedPuzzle",
    "InitialPageUnavailableError",
    "InvalidAccountIdError",
    "InvalidPuzzleDateError",
    "PageNotRecognisedError",
    "PuzzlePaths",
]
