# Contract: Public Python interface of `framework.users` (feature 004)

> Superseded for the framework's own signatures by feature 006: parameters are positional-or-keyword; this text is kept as history.

Only changes against feature 001's contract are listed. Every parameter is keyword-only; there is
no default or ambient user; no function returns or prints a token.

## New

| Function | Result | Purpose |
|----------|--------|---------|
| `sign_in(*, login_timeout=300.0, poll_interval=1.0, driver_factory=plain_firefox_factory, sleep=time.sleep, owner_of=aocd_get_owner)` | `Registration` | Open the ordinary browser window, wait for the session cookie, verify it, apply the registration plan, store in one write. Needs an interactive terminal and a display (`NotInteractiveError`, `NoDisplayError`). |
| `enter_token(*, prompt=getpass.getpass, owner_of=aocd_get_owner)` | `Registration` | Read the token from a hidden prompt (interactive terminal only), verify, then register exactly as `sign_in`. |
| `align_user_name(*, name)` | `AlignResult` | Rename one entry to its current derived name, in one atomic write. |
| `derive_name(*, details, taken=())` | `str` | Pure naming rule (research R-04); raises `NameNotDerivableError`. |

### Result types (frozen dataclasses, no token)

- `Registration(name: str, account: AccountDetails, outcome: Outcome)`; `Outcome` is `CREATED`, `TOKEN_REPLACED` or `ADOPTED`.
- `AlignResult(old: str, new: str, changed: bool)`.

## Changed

| Function | Change |
|----------|--------|
| `list_users()` | `UserSummary` gains `needs_sign_in: bool` and `matches_account: bool`; still read-only apart from the one-time migration. |
| `refresh_token(*, name, ...)` | Same parameters and behaviour; the token and the account are stored in one write. For a never-verified entry it records the account under the existing name (no rename, no derived name). |
| `check_token`, `get_user`, `remove_user`, `guard_dead_token` | Same signatures; they read the combined file. |

## Removed from the public interface

`add_user` and `replace_token` (they created or changed unverified entries). The internal store
methods behind them stay for tests and the registration code.

## Rules

- `sign_in` and `enter_token` never run from tests, CI or background code (the interactive-terminal
  check happens before anything is opened or read).
- A refusal changes nothing; a success changes exactly one entry (or none, for a no-op align).
- The first call that reads the stored accounts may create `accounts.json` from the legacy files
  (contract `storage-format.md`).
