# ruff: noqa: E402  # aocd must be configured before it is imported (see below)
"""The only module that imports the upstream aocd library.

aocd computes its data directories when it is first imported, so this module configures
it *first* (without creating any folder, and only when a folder is already chosen)
and only then imports the few names the rest of the package needs. Every other
module imports aocd names from here, which makes the import order impossible to get
wrong (research R-02).

The upstream ``default_user`` is deliberately not exported: it falls back to the
``AOC_SESSION`` environment variable or a token file, and this package never uses an
ambient user (FR-002, FR-018).
"""

# Standard libraries
# None

# Third-party packages
# None

# Local application
from aoc_framework.site.policy import install as install_request_policy
from aoc_framework.users.paths import _configure_if_chosen
from aoc_framework.users.redaction import attach_to_aocd_loggers

_configure_if_chosen()

from aocd.examples import Example, Page
from aocd.exceptions import AocdError, DeadTokenError, ExampleParserError
from aocd.models import NON_ANSWER, Puzzle, User
from aocd.models import _get_soup as get_soup

# aocd's loader has no public name; the cache needs it to run a parser by its name.
from aocd.models import _load_example_parser as load_example_parser
from aocd.utils import AOC_TZ, coerce, http
from aocd.utils import get_owner as aocd_get_owner

# Importing aocd created its loggers; cover them as well.
attach_to_aocd_loggers()

# Identify and space every request before the first one is made (feature 003, FR-002).
# The policy imports no aocd name, so it is safe to import above.
install_request_policy(client=http)

__all__ = [
    "AOC_TZ",
    "NON_ANSWER",
    "AocdError",
    "DeadTokenError",
    "Example",
    "ExampleParserError",
    "Page",
    "Puzzle",
    "User",
    "aocd_get_owner",
    "coerce",
    "get_soup",
    "http",
    "load_example_parser",
]
