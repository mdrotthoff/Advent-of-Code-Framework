"""Local enhancements to aocd: multi-user support, page caching, site interaction."""

# Standard libraries
import logging

# Third-party packages
# None
# Local application
from aoc_framework import _about

# A library adds no handler of its own: the NullHandler keeps Python from printing a
# warning when the application has not configured logging.
logging.getLogger("aoc_framework").addHandler(logging.NullHandler())

__version__ = _about.VERSION
__all__ = ["__version__"]
