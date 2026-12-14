"""The allow-lists of the framework boundary (feature 005): the one place to edit.

A change that needs a new entry must add it here on purpose, with a reason. The
scanner (``scanning.py``) reads these constants; ``tests/infrastructure`` reads the
distribution table (rule B6). Entries are keyed by files relative to the scanned
``src/aoc_framework`` folder, or to ``tests/`` for the test exceptions. An entry that
nothing uses fails a test (stale entries), so delete an entry when the code that
needed it goes away.

Temporary entries say which task removes them.
"""

# Third-party libraries that the framework may import (each is declared as a dependency
# of the distribution, which rule B6 checks from C3 on).
THIRD_PARTY: frozenset[str] = frozenset({"aocd", "urllib3"})

# Third-party imports allowed in one file only: (file, top-level module) -> reason.
THIRD_PARTY_EXCEPTIONS: dict[tuple[str, str], str] = {}

# Reference patterns allowed in one file: (file, pattern) -> reason. The patterns are
# the ones of rule B5 (see contracts/boundary-rules.md).
REFERENCES: dict[tuple[str, str], str] = {
    ("users/paths.py", "pyproject.toml"): (
        "the project file is looked for only to find a checkout's data folder"
    ),
    ("users/paths.py", "__file__"): "locates the module to detect a checkout",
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

# Tests that start a fresh process or read the project file: file (relative to
# tests/) -> reason. Generated
# by the T2 scan of the real tree; a test added later that does the same adds its file.
TEST_EXCEPTIONS: dict[str, str] = {
    "aoc_framework/_about/integration/test_about_fresh_process.py": (
        "starts a fresh interpreter to read the version and the name"
    ),
    "aoc_framework/_about/integration/test_package_logging_silent.py": (
        "starts a fresh interpreter to show that importing the package logs nothing"
    ),
    "aoc_framework/cache/errors/integration/test_errors_across_processes.py": (
        "raises an error in a child process and rebuilds it in the parent"
    ),
    "aoc_framework/site/identity/integration/test_identity_real_project.py": (
        "reads the project file to compare its name and version with the package"
    ),
    "aoc_framework/site/package/integration/test_lazy_exports.py": (
        "imports each module first in a fresh interpreter"
    ),
    "aoc_framework/users/_aocd/integration/test_gateway_order.py": (
        "checks the import order in a fresh interpreter"
    ),
    "aoc_framework/users/paths/unit/test_paths.py": (
        "tests the project-file lookup of a checkout"
    ),
    "aoc_framework/users/plain_browser/integration/test_plain_firefox_process.py": (
        "starts a real child process for the plain Firefox session"
    ),
    "aoc_framework/users/errors/integration/test_data_folder_error_process.py": (
        "raises the data-folder errors in a child process and rebuilds them"
    ),
    "aoc_framework/users/paths/integration/test_data_folder_choice.py": (
        "runs every entry point with nothing chosen in a fresh interpreter"
    ),
    "aoc_framework/users/public_api/integration/test_fresh_import.py": (
        "imports the public interface in a fresh interpreter"
    ),
    "aoc_framework/users/public_api/unit/test_no_browser_library.py": (
        "starts an interpreter to prove no browser library is imported"
    ),
    "aoc_framework/users/registry/integration/test_token_file_failures.py": (
        "starts a child process to provoke file failures"
    ),
    "aoc_framework/users/store/integration/test_record_verified_atomic.py": (
        "starts child processes to prove the atomic write"
    ),
    "aoc_framework/users/store/integration/test_store_integration.py": (
        "starts a child interpreter that imports the package from src"
    ),
    "support/tools_history.py": (
        "runs git in a temporary repository to build the history the audit reads"
    ),
    "support/tools_release.py": (
        "runs uv and git in a temporary project to build the release fixture"
    ),
    "support/tools_release_files.py": (
        "runs git in temporary repositories to build the release-files fixture"
    ),
    "support/tools_snapshot.py": (
        "runs git in a temporary repository to build the snapshot workspace"
    ),
}

# Rule B6: distribution name -> import name (None: a plugin loaded, not imported).
DISTRIBUTIONS: dict[str, str | None] = {
    "advent-of-code-data": "aocd",
    "urllib3": "urllib3",
    "aocd-example-parser": None,
}
