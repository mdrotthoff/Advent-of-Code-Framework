# Contract: errors

## New

`DataFolderNotFoundError(UserError)` in `aoc_framework.users.errors`

- Raised lazily by `resolve_data_dir` and `data_dir()` (never by importing a module, because the import-time `_configure_if_chosen()` returns quietly) when there is no argument, no usable `AOC_FRAMEWORK_DATA_DIR` (unset, empty or whitespace-only), and the source is not a checkout.
- Message (no secrets, nothing is created): "No data folder could be chosen. Call configure_aocd(data_dir=...) or set the environment variable AOC_FRAMEWORK_DATA_DIR to an absolute folder path." Constructed with keyword arguments only (`UserError` rebuild rule: details are kept for pickling).

`DataFolderRejectedError(*, source, folder, reason)` in `aoc_framework.users.errors`

- `source` is `argument`, `AOC_FRAMEWORK_DATA_DIR` or `configure_aocd`; `folder` is the value as given (a path, never a token); `reason` is one of: not absolute (a relative, `~` or empty value), not a directory, not owned by the user, not writable, not empty and not a data folder, or a different folder than the one already configured.
- Raised before anything is written or any mode is changed. Message, one per reason, each ending with the fix: "The data folder <folder> (from <source>) cannot be used: <reason>. Use an absolute path of a new or empty folder, or of an existing data folder." Same rebuild rule as above; exported from `aoc_framework.users`.

## Changed

`ProjectIdentityError(*, source, reason)` in `aoc_framework.site.errors`

- Raised only when the package's name or version has a character outside `[A-Za-z0-9._+-]`, before any request is made.
- Message: "The name or version carried by <source> cannot be used in the identification sent to the site: <reason>."
- `path` is replaced by `source` (for example `aoc_framework._about`).

## Removed behaviour

A missing or unreadable project file no longer raises `ProjectIdentityError`; the framework does not read it for its identity. A missing project file in an installed or source-copy setting is not an error unless the data folder is needed (then `DataFolderNotFoundError`, when no argument or variable is given).

## Unchanged

All other errors of features 001 to 004 keep their names, messages and details.
