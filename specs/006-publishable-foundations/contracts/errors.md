# Contract: errors

## Changed

`NotInteractiveError(operation)` in `aoc_framework.users.errors` (exported from `aoc_framework.users`)

- `operation` is `sign_in`, `enter_token` or `refresh_token`: the public operation that was called.
- Message: "`<operation>` needs an interactive terminal. A here-document or a pipe replaces standard input, so run it from a terminal session where you can type." (exact text fixed in the red test; it contains the operation name and the words "here-document" and "pipe").
- `details` is `{"operation": operation}`; the class keeps its name and its base `UserError`.
- Raised when and only when it was raised before: `sys.stdin` is `None` or not a terminal. The check stays first in `sign_in`, `enter_token` and `refresh_token`.

`NoDisplayError(operation)` in `aoc_framework.users.errors`

- Message: "`<operation>` needs a display (DISPLAY or WAYLAND_DISPLAY is not set); run it from a desktop session." (it names the operation; `enter_token` never raises it because it opens no browser).
- `details` is `{"operation": operation}`.
- Raised when and only when it was raised before: neither `DISPLAY` nor `WAYLAND_DISPLAY` is set, after the terminal check.

`SettingsFileDamagedError(path)` in `aoc_framework.site.errors`

- Message ends: "Run repair_settings to repair it (a backup of the damaged file is kept), or delete the file so that it is created again with the defaults." (it no longer says "Repair it by hand").
- Still raised by the setters when `config.json` is damaged, which leave the file as it is (the repair is never called by them).

## Rebuild rule

All error classes keep the rule of earlier features: arguments are kept in `details` so that an error can be rebuilt (pickled); with positional-or-keyword parameters the rebuild passes the same values by keyword.

## Unchanged

Every other error class, its name, its message and the conditions that raise it. The wording change is text only (spec assumption).
