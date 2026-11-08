"""Caching of Advent of Code site pages (extension layer over aocd)."""

from framework.cache.errors import (
    CacheDirectoryError,
    CacheError,
    InitialPageUnavailableError,
    InvalidAccountIdError,
    InvalidPuzzleDateError,
    PageNotRecognisedError,
)
from framework.cache.layout import CacheLayout, PuzzlePaths

__all__ = [
    "CacheDirectoryError",
    "CacheError",
    "CacheLayout",
    "InitialPageUnavailableError",
    "InvalidAccountIdError",
    "InvalidPuzzleDateError",
    "PageNotRecognisedError",
    "PuzzlePaths",
]
