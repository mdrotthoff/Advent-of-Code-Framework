# Quickstart: validating feature 004

Developer checks run in the repository; owner checks use PowerShell 7 on Linux. Nothing here prints a token.

## Developer (automated, no network, no browser)

```text
uv run pytest -m unit tests/framework/users          # naming, registration plan, accounts file
uv run pytest -m integration tests/framework/users   # migration, atomic write, rename, crash cases
uv run pytest -m bdd tests/framework/users           # the acceptance scenarios of the spec
uv run pytest                                        # whole suite, coverage at least 90%
ruff check . ; ruff format --check . ; pyrefly check
```

Expected: all pass; the property tests show derived names always match the name pattern, are at most 32
characters and never end in a hyphen; the crash tests show an entry is complete under exactly one name.

## Owner acceptance sketch (becomes Run 5, results recorded only from your reports)

1. Before anything: record the old files so the migration can be compared.
   ```powershell
   Get-FileHash aoc-data/tokens.json, aoc-data/users.json | Select-Object Algorithm, Path
   ```
2. First read migrates automatically:
   ```powershell
   $env:PYTHONPATH = "src"
   @'
   from framework.users import list_users
   for user in list_users():
       print(user.name, user.needs_sign_in, user.matches_account)
   '@ | uv run python -
   [Convert]::ToString([int](Get-Item aoc-data/accounts.json).UnixFileMode, 8)   # expect 600
   Get-FileHash aoc-data/tokens.json, aoc-data/users.json                       # same hashes as step 1
   ```
3. Align the existing names (one request per name):
   ```powershell
   uv run python -c 'from framework.users import align_user_name; print(align_user_name(name="uat-a"))'
   uv run python -c 'from framework.users import align_user_name; print(align_user_name(name="uat-b"))'
   ```
4. Sign in with each provider you hold (needs a terminal and a display; no name is typed):
   ```powershell
   uv run python -c 'from framework.users import sign_in; print(sign_in())'
   ```
   Expect `CREATED` with the derived name; repeat with the same account for `TOKEN_REPLACED`; close the window
   early for a clear error and no new entry; check the temporary profile folder is gone.
5. Token entry (hidden prompt; paste the cookie value, never a command line):
   ```powershell
   uv run python -c 'from framework.users import enter_token; print(enter_token())'
   ```
6. No token anywhere: search project files, shell history and the terminal output for the first and last
   characters of a token and for 96-character hex strings; expect nothing outside `aoc-data/accounts.json` and
   the legacy `tokens.json`.
