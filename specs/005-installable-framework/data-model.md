# Data Model: Self-Contained and Installable Framework

Entities, rules and states. The runtime data formats of features 001 to 004 (`accounts.json`, `config.json`, the account folders) are unchanged; this feature adds no stored data.

## Boundary rule

What `src/aoc_framework` and `tests/aoc_framework` may import and read.

| Part | Rule | Enforced by |
|------|------|-------------|
| Imports of the framework | Standard library, `aoc_framework` itself, and the third-party names of the allow-list; never `aoc` or `utils`; relative imports stay inside the package | Source scanner (research R-05) |
| Dynamic imports | Only at the listed call site; targets start with `aoc_framework.` | Source scanner |
| References outside the tree | Only the project file (looked for, project name checked, in the one listed module), the data folder and the browser probe (two listed modules) | Source scanner (string constants and path calls) |
| Imports of the tests | `aoc_framework`, the standard library, installed test tools; never `aoc` or `utils`; documented exceptions for fresh-process tests | Test-tree scanner |
| Declared dependencies | Each third-party import is backed by a dependency of the distribution | Allow-list test against the project file |

## Allow-lists (one typed file, `tests/aoc_framework/package/allowlists.py`)

| List | Entries today | Rule for a new entry |
|------|---------------|----------------------|
| Third-party imports | `aocd`, `urllib3` | Add it to the file and declare it as a dependency in the project file |
| References outside the tree | `pyproject.toml` and `__file__` in `users/paths.py`; the browser probe (`/usr` in `users/browser.py`, `Path.home` in `users/plain_browser.py`); stale entries fail a test | Add the module and the reason |
| Dynamic-import sites | `site/__init__.py` (lazy exports) | Add the module, the reason and the target rule |
| Test exceptions | Tests that start a fresh process or copy the project file | Add the file and the reason |

## Distribution

The built package.

| Field | Value |
|-------|-------|
| Name | `advent-of-code-framework` |
| Import name | `aoc_framework` |
| Version | the package's `VERSION` (first value `0.2.0`), copied in `[project].version`, guarded against the project file and `uv.lock` |
| Licence | MIT, `Copyright (c) 2026 David Rotthoff`, file `LICENSE` included |
| Dependencies | `advent-of-code-data` (`>=2.2.0,<3`), `aocd-example-parser`, `urllib3` |
| Contents | `aoc_framework/` (with `py.typed`) and the metadata folder; nothing from `aoc`, `utils`, `aoc-data/`, tests, specs, docs |
| Forms | wheel and source distribution, built explicitly and locally, never published |

## Project identity

`(name, version)` carried by the package (`aoc_framework._about.NAME` and `VERSION`).

- The identification text is `<name>/<version>` or `<name>/<version> (<contact>)`.
- Name and version must match `[A-Za-z0-9._+-]+`; otherwise `ProjectIdentityError(source, reason)`.
- It is the same value in a checkout, a source copy and an installed package.

## Data folder (resolution states)

| Step | Condition | Result |
|------|-----------|--------|
| 0 | A record set by an earlier explicit `configure_aocd(data_dir=...)` (`data_dir()` only; a second, different explicit folder is refused with `DataFolderRejectedError`) | that folder |
| 1 | Explicit `data_dir` argument (absolute, then resolved; a relative, `~` or empty argument is refused with `DataFolderRejectedError`) | that folder |
| 2 | Variable `AOC_FRAMEWORK_DATA_DIR` set, not empty and an absolute path (a relative or `~` value is refused with `DataFolderRejectedError` naming the variable and the value) | that folder |
| 3 | Source is a checkout (package folder `<root>/src/aoc_framework` and `<root>/pyproject.toml` exists with `[project].name` = `advent-of-code-framework`) | `<root>/aoc-data` |
| 4 | None of the above | `DataFolderNotFoundError`, raised lazily by the operation that needs the folder (importing never raises it); nothing is created |

A folder from step 1 or 2 that exists must be a directory owned by the user and writable, and empty or already a data folder (any of `accounts.json`, `config.json`, `tokens.json`, `users.json`, `token2id.json` or `.tokens.lock`, each a regular file owned by the user, `config.json` a JSON object); otherwise `DataFolderRejectedError` is raised before anything is written (a read-only check repeated on every call; the checkout default is not checked). `resolve_data_dir()` covers steps 1 to 4 and does not see the record; `data_dir()` is step 0, else `resolve_data_dir()`.

The chosen folder keeps the owner-only modes (0700 folders, 0600 files), atomic writes and the exclusive lock. There is no default or ambient user.

## Version consistency (guard)

`aoc_framework._about.VERSION` = `[project].version` in the project file = the `advent-of-code-framework` entry of `uv.lock`. Any disagreement fails a test (guard V1, from C3).
