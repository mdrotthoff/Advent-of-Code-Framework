"""The allow-lists of the framework boundary (feature 005): the one place to edit.

A change that needs a new entry must add it here on purpose, with a reason. The
scanner (``scanning.py``) reads these constants; ``tests/repository`` reads the
distribution table (rule B6). Entries are keyed by files relative to the scanned
``src/aoc_framework`` or ``tests/aoc_framework`` folder. An entry that nothing uses
fails a test (stale entries), so delete an entry when the code that needed it goes
away.

Temporary entries say which task removes them.
"""

# Third-party libraries that the framework may import (each is declared as a dependency
# of the distribution, which rule B6 checks from C3 on).
THIRD_PARTY: frozenset[str] = frozenset({"aocd", "urllib3"})

# Third-party imports allowed in one file only: (file, top-level module) -> reason.
THIRD_PARTY_EXCEPTIONS: dict[tuple[str, str], str] = {
    ("cache/pages.py", "bs4"): (
        "type-only import under TYPE_CHECKING; removed by T017 (C3), replaced by a "
        "Protocol, because bs4 is not a declared dependency"
    ),
}

# Reference patterns allowed in one file: (file, pattern) -> reason. The patterns are
# the ones of rule B5 (see contracts/boundary-rules.md).
REFERENCES: dict[tuple[str, str], str] = {
    ("users/paths.py", "pyproject.toml"): (
        "the project file is looked for only to find a checkout's data folder"
    ),
    ("users/paths.py", "__file__"): "locates the module to detect a checkout",
    ("site/identity.py", "pyproject.toml"): (
        "reads the project identity today; removed by T017 (C3)"
    ),
    ("site/identity.py", "__file__"): (
        "finds the project file today; removed by T017 (C3)"
    ),
    ("site/errors.py", "pyproject.toml"): (
        "error text names the project file; removed by T017 (C3)"
    ),
    ("users/browser.py", "/usr"): (
        "browser probe: the snap launcher paths of the sign-in (where Firefox lives)"
    ),
    ("users/plain_browser.py", "Path.home"): (
        "browser probe: the user's Firefox folders for the sign-in"
    ),
}

# Modules that may import dynamically: file -> required prefix of every target.
DYNAMIC_SITES: dict[str, str] = {
    "site/__init__.py": "aoc_framework.",
}

# Tests that start a fresh process or read the project file: file -> reason. Generated
# by the T2 scan of the real tree; a test added later that does the same adds its file.
TEST_EXCEPTIONS: dict[str, str] = {
    "cache/errors/integration/test_errors_across_processes.py": (
        "raises an error in a child process and rebuilds it in the parent"
    ),
    "site/errors/bdd/test_error_messages.py": (
        "quotes the project-file identity error; removed by T016 (C3)"
    ),
    "site/errors/integration/test_errors_raised.py": (
        "quotes the project-file identity error; removed by T016 (C3)"
    ),
    "site/errors/unit/test_errors.py": (
        "quotes the project-file identity error; removed by T016 (C3)"
    ),
    "site/identity/bdd/test_request_identity.py": (
        "reads the project file for the identity; removed by T016 (C3)"
    ),
    "site/identity/integration/test_identity_real_project.py": (
        "copies the project file and starts a child interpreter (stays as a "
        "source-copy run after C3)"
    ),
    "site/identity/unit/test_identity.py": (
        "reads the project file for the identity; removed by T016 (C3)"
    ),
    "site/package/integration/test_lazy_exports.py": (
        "imports each module first in a fresh interpreter"
    ),
    "site/policy/unit/test_policy.py": (
        "builds the project-file identity error; removed by T016 (C3)"
    ),
    "users/_aocd/integration/test_gateway_order.py": (
        "checks the import order in a fresh interpreter"
    ),
    "users/paths/unit/test_paths.py": "tests the project-file lookup of a checkout",
    "users/plain_browser/integration/test_plain_firefox_process.py": (
        "starts a real child process for the plain Firefox session"
    ),
    "users/public_api/integration/test_fresh_import.py": (
        "imports the public interface in a fresh interpreter"
    ),
    "users/public_api/unit/test_no_browser_library.py": (
        "starts an interpreter to prove no browser library is imported"
    ),
    "users/registry/integration/test_token_file_failures.py": (
        "starts a child process to provoke file failures"
    ),
    "users/store/integration/test_record_verified_atomic.py": (
        "starts child processes to prove the atomic write"
    ),
    "users/store/integration/test_store_integration.py": (
        "starts a child interpreter that imports the package from src"
    ),
}

# Rule B6: distribution name -> import name (None: a plugin loaded, not imported).
DISTRIBUTIONS: dict[str, str | None] = {
    "advent-of-code-data": "aocd",
    "urllib3": "urllib3",
    "aocd-example-parser": None,
}
