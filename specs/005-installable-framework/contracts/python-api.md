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

aoc_framework.users.paths.find_checkout_root() -> Path | None
# The repository root when the source is a checkout (package folder
# <root>/src/aoc_framework and <root>/pyproject.toml exists), else None.

aoc_framework.users.errors.DataFolderNotFoundError(UserError)
# Raised when no data folder can be chosen; names the argument and the variable.
```

Environment variable (read by `resolve_data_dir`): `AOC_FRAMEWORK_DATA_DIR`.

## Changed

```python
aoc_framework.users.paths.resolve_data_dir(*, data_dir: Path | None = None) -> Path
# Order: argument, AOC_FRAMEWORK_DATA_DIR, checkout default aoc-data/, else DataFolderNotFoundError.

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

`configure_aocd`, `data_dir()` (honours `AOCD_DIR` after `configure_aocd`), the public interface of `aoc_framework.users`, `aoc_framework.cache` and `aoc_framework.site`, the account file and settings formats, the modes and the lock.
