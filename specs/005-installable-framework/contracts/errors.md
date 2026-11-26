# Contract: errors

## New

`DataFolderNotFoundError(UserError)` in `aoc_framework.users.errors`

- Raised lazily by `resolve_data_dir` and `data_dir()` (never by importing a module, because the import-time `configure_aocd(create=False, required=False)` returns quietly) when there is no argument, no `AOC_FRAMEWORK_DATA_DIR`, and the source is not a checkout; also when the variable is a relative or `~` path (the message then names the variable).
- Message (no secrets, nothing is created): "No data folder could be chosen. Call configure_aocd(data_dir=...) or set the environment variable AOC_FRAMEWORK_DATA_DIR to an absolute folder path." Constructed with keyword arguments only (`UserError` rebuild rule: details are kept for pickling).

## Changed

`ProjectIdentityError(*, source, reason)` in `aoc_framework.site.errors`

- Raised only when the package's name or version has a character outside `[A-Za-z0-9._+-]`, before any request is made.
- Message: "The name or version carried by <source> cannot be used in the identification sent to the site: <reason>."
- `path` is replaced by `source` (for example `aoc_framework._about`).

## Removed behaviour

A missing or unreadable project file no longer raises `ProjectIdentityError`; the framework does not read it for its identity. A missing project file in an installed or source-copy setting is not an error unless the data folder is needed (then `DataFolderNotFoundError`, when no argument or variable is given).

## Unchanged

All other errors of features 001 to 004 keep their names, messages and details.
