# Contract: errors

> Superseded for the framework's own signatures by feature 006: parameters are positional-or-keyword; this text is kept as history.

## New

`DataFolderNotFoundError(UserError)` in `aoc_framework.users.errors`

- Raised lazily by `resolve_data_dir` and `data_dir()` (never by importing a module, because the import-time `_configure_if_chosen()` returns quietly) when there is no argument, no usable `AOC_FRAMEWORK_DATA_DIR` (unset, empty or whitespace-only), and the source is not a checkout.
- Message (no secrets, nothing is created): "No data folder could be chosen. Call configure_aocd(data_dir=...) or set the environment variable AOC_FRAMEWORK_DATA_DIR to an absolute folder path." Constructed with keyword arguments only (`UserError` rebuild rule: details are kept for pickling).

`DataFolderRejectedError(*, source, folder, reason)` in `aoc_framework.users.errors`

- Raised before anything is written or any mode is changed, and on every call that resolves the folder (the check is repeated). Exported from `aoc_framework.users`; same keyword-only rebuild rule as above.
- `source` is `argument` (every explicit argument to `configure_aocd`, including a second, different folder) or `AOC_FRAMEWORK_DATA_DIR` (the variable). `folder` is the value as given, a plain string, never a token. The message shows it with `!r`, capped at 200 characters. No message or reason contains a `~` character.
- Message: "The data folder <folder> (from <source>) cannot be used: <reason>. <fix>" with one reason and one fix per row, checked in this order (the table is the single source for the tests):

| Order | Reason | Fix sentence |
|-------|--------|--------------|
| 1 | not an absolute path (empty, relative or home-relative) | Use an absolute path. |
| 2 | inside the package folder | Choose a folder outside the installed or source package. |
| 3 | cannot be examined (<errno text>) | Check that the folder exists and that you may read its parents. |
| 4 | not a directory | Choose a folder, not a file. |
| 5 | not owned by the user | Choose a folder you own. |
| 6 | not writable | Fix the permissions of the folder. |
| 7 | not empty and not a data folder | Use a new or empty folder, or an existing data folder. |
| 8 | different from the folder already configured | Use the folder you configured first, or start a new process. |

- Rows 1 to 7 are the read-only check (a data folder is an empty folder or one holding any of `accounts.json`, `config.json`, `tokens.json`, `users.json`, `token2id.json` or `.tokens.lock`, each a regular file owned by the user, with `config.json` a JSON object; a marker that is a symlink or not owned by the user, or a `config.json` that is not a JSON object, fails row 7). Row 8 applies in `configure_aocd` after the value passes rows 1 to 7. `os.stat` errors and `ValueError` (for example a NUL character) give row 3.

## Changed

`ProjectIdentityError(*, source, reason)` in `aoc_framework.site.errors`

- Raised only when the package's name or version has a character outside `[A-Za-z0-9._+-]`, before any request is made.
- Message: "The name or version carried by <source> cannot be used in the identification sent to the site: <reason>."
- `path` is replaced by `source` (for example `aoc_framework._about`).

## Removed behaviour

A missing or unreadable project file no longer raises `ProjectIdentityError`; the framework does not read it for its identity. A missing project file in an installed or source-copy setting is not an error unless the data folder is needed (then `DataFolderNotFoundError`, when no argument or variable is given).

## Unchanged

All other errors of features 001 to 004 keep their names, messages and details.
