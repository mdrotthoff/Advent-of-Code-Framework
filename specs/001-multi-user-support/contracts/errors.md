# Contract: Error taxonomy

All errors derive from `framework.users.errors.UserError` (itself an `Exception`). Every message
states the user name when known, the cause, and the fix, and never contains more than the masked
form of a token (`mask_token()`: `...` plus the last four characters). Tests assert the required
content (names, fix, masking), not exact prose.

| Error | Raised when | Message must include |
|-------|-------------|----------------------|
| `InvalidUserNameError` | Name empty, longer than 32, upper case, or otherwise outside `^[a-z][a-z0-9_-]{0,31}$` | the allowed form |
| `UserExistsError` | `add_user` with a name already registered | the name; use `replace_token` instead |
| `UnknownUserError` | Name not registered, or no name given | the known names |
| `DuplicateTokenError` | Token already registered under another name | the other name |
| `MissingTokenError` | A registered name has no token | the name; `refresh_token(name=...)` |
| `ExpiredTokenError` | aocd or the verification reports a dead token | the name, `...abcd`, `refresh_token(name=...)` |
| `AccountNotRecordedError` | `data_dir` or account-dependent use before any verification | run `check_token(name=...)` or use `puzzle()` |
| `AccountMismatchError` | Refresh token belongs to a different account id | recorded and found account (provider and account name); `allow_owner_change=True` |
| `DamagedTokenFileError` | `tokens.json` or `users.json` is empty, unreadable, or malformed | the file path (not contents); repair or remove it |
| `LockTimeoutError` | The exclusive lock was not obtained within 5 s | retry later; no change was made |
| `NotInteractiveError` | `refresh_token` without an interactive terminal | run it from a terminal |
| `NoDisplayError` | `refresh_token` without a display | run it from a desktop session |
| `LoginTimeoutError` | No `session` cookie within `login_timeout` | nothing was stored; run it again |
| `BrowserStartError` | The driver factory could not start the browser | what failed and how to check Firefox/geckodriver (never partial tokens) |
| `BrowserClosedError` | The owner closed the browser window before signing in | nothing was stored; run the refresh again |
| `VerificationUnavailableError` | Advent of Code could not be reached while verifying a token | nothing was stored or recorded; check the connection and retry |
| `AccountAlreadyRegisteredError` | The verified account id is already recorded for a different local name | the existing local name; nothing was stored |

## Mapping from aocd

| aocd error | Our error |
|------------|-----------|
| `aocd.exceptions.DeadTokenError` | `ExpiredTokenError` (via `guard_dead_token` and `check_token`) |
| `aocd.exceptions.UnknownUserError` | never reachable: we do not use `User.from_id` |
| other `aocd.exceptions.AocdError` | propagate unchanged, with token redaction applied by the log filter |
