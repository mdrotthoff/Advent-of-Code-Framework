# ruff: noqa: E402  # aocd must be configured before it is imported (see below)
"""The only module that imports the upstream aocd library.

aocd computes its data directories when it is first imported, so this module configures
it *first* (without creating any folder) and only then imports the few names the rest of
the package needs. Every other module imports aocd names from here, which makes the
import order impossible to get wrong (research R-02).

The upstream ``default_user`` is deliberately not exported: it falls back to the
``AOC_SESSION`` environment variable or a token file, and this package never uses an
ambient user (FR-002, FR-018).
"""

from framework.users.paths import configure_aocd
from framework.users.redaction import attach_to_aocd_loggers

configure_aocd(create=False)

from aocd.exceptions import DeadTokenError
from aocd.models import Puzzle, User
from aocd.utils import get_owner as aocd_get_owner

# Importing aocd created its loggers; cover them as well.
attach_to_aocd_loggers()

__all__ = ["DeadTokenError", "Puzzle", "User", "aocd_get_owner"]
