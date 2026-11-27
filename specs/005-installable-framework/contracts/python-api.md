# Contract: Python interface changes

Only what changes. Everything else in `aoc_framework` keeps the interface it had as `framework` (features 001 to 004), with the module path renamed.

## Renamed

| Before | After |
|--------|-------|
| `import framework...`, `framework.users`, `framework.site`, `framework.cache`, `framework.private_files` | `aoc_framework.users`, `aoc_framework.site`, `aoc_framework.cache`, `aoc_framework.private_files` |
| Folders `src/framework`, `tests/framework` | `src/aoc_framework`, `tests/aoc_framework` |

No alias for the old name is provided.

## Added

```python
aoc_framework.__version__: str            # the package's version, e.g. "0.2.0"
aoc_framework._about.NAME: str            # "advent-of-code-framework" (private module)
aoc_framework._about.VERSION: str         # the version (private module)

aoc_framework.users.paths.find_checkout_root(*, start: Path | None = None) -> Path | None
# The repository root when the source is a checkout: the resolved module path is
# <root>/src/aoc_framework/users/paths.py (parents[2].name == "src") and
# <root>/pyproject.toml exists with [project].name == "advent-of-code-framework" (taken from
# _about.NAME), else None (also None when the file is unreadable or unparsable).
# `start` defaults to the module file.

aoc_framework.users.errors.DataFolderNotFoundError(UserError)
# Raised lazily (never by importing a module) when an operation needs the data folder
# and none can be chosen; names configure_aocd(data_dir=...) and the variable.
# Exported from aoc_framework.users.

aoc_framework.users.errors.DataFolderRejectedError(UserError)   # keyword arguments: source, folder, reason
# Raised when a value or a folder is refused (see errors.md), before anything is written.
# Exported from aoc_framework.users.
```

Environment variable (read by `resolve_data_dir`): `AOC_FRAMEWORK_DATA_DIR`.

## Changed

```python
aoc_framework.users.paths.resolve_data_dir(*, data_dir: Path | None = None) -> Path
# Order: argument, AOC_FRAMEWORK_DATA_DIR, checkout default aoc-data/, else DataFolderNotFoundError.
# The argument and the variable must be absolute (then Path.resolve()d); an empty or whitespace-only
# variable is ignored; a relative, ~ or empty argument and a relative or ~ variable raise
# DataFolderRejectedError. A folder from the argument or the variable that exists must be a
# directory owned by the user and writable, and empty or already a data folder (any of accounts.json,
# config.json, tokens.json, users.json, token2id.json or .tokens.lock, each a regular file owned by
# the user, config.json a JSON object), else DataFolderRejectedError; the check creates and changes
# nothing and is repeated on every call.
# It does not see the record below.

aoc_framework.users.paths.data_dir() -> Path
# Returns the explicit record _CONFIGURED when set (only configure_aocd(data_dir=...) sets it);
# otherwise resolve_data_dir() on every call, and aligns aocd (AOCD_DATA_DIR, AOCD_CONFIG_DIR and
# their module copies) when they differ from the chosen folder (it patches, and resets aocd's token
# memo, only when something differs). A raw AOCD_DIR is IGNORED.
# Called first by the entry points that can reach aocd: the registry factories and
# site/settings.py (already today), AocUser.puzzle (account store's folder) and the new call in
# CachedPuzzle.__init__ (cache/puzzle.py).

aoc_framework.users.paths.configure_aocd(*, data_dir: Path | None = None, create: bool = True) -> Path
# The public entry point for the explicit argument (absolute, then resolved); callable after import,
# and meant to be called before the first use. A second call naming a DIFFERENT folder raises
# DataFolderRejectedError (the same folder again is harmless); objects built earlier keep the folder
# they were built with. With no argument: record, then variable, then checkout; with none,
# DataFolderNotFoundError.

aoc_framework.users.paths._configure_if_chosen() -> None
# Private. Called at import by users/_aocd.py: points aocd at a folder that is already determined
# (variable or checkout), never raises, sets no record, creates nothing, and changes nothing when
# no folder can be chosen or resolve_data_dir would raise (it runs the same read-only check).

aoc_framework.site.identity.project_identity() -> tuple[str, str]
# Returns (NAME, VERSION); no file is read; the `root` parameter is removed.

aoc_framework.site.identity.user_agent(*, contact_email: str) -> str
# "advent-of-code-framework/<version>" plus " (<contact>)" when the contact is not empty;
# the `root` parameter is removed.

aoc_framework.site.errors.ProjectIdentityError(*, source: str, reason: str)
# Raised only for an unsafe name or version; `path` is replaced by `source`.
```

## Removed

- `aoc_framework.users.paths.find_project_root(*, start)` (the nearest-ancestor search; replaced by `find_checkout_root()`).
- The `root` parameters named above.

## Unchanged

The public interface of `aoc_framework.users`, `aoc_framework.cache` and `aoc_framework.site`, the account file and settings formats, the modes and the lock.
