# Research: Multi-User Support

Phase 0 findings for [plan.md](plan.md). Library facts were verified by reading the installed
`advent-of-code-data` 2.2.0 source (`.venv/lib/python3.15/site-packages/aocd/`). No
`NEEDS CLARIFICATION` items remain.

## Verified library facts

| # | Fact | Source |
|---|------|--------|
| F-1 | `AOCD_DATA_DIR` and `AOCD_CONFIG_DIR` are read from the `AOCD_DIR` / `AOCD_CONFIG_DIR` environment variables **once, at import** of `aocd.models` | `models.py` L46-48 |
| F-2 | `aocd.cookies` and `aocd.runner` import `AOCD_CONFIG_DIR` **by value** (`from .models import AOCD_CONFIG_DIR`) | `cookies.py` L9, `runner.py` L22 |
| F-3 | `Puzzle(year, day, user=User(token))` accepts an explicit user; data goes to `AOCD_DATA_DIR/<account id>/{year}_{day:02d}_input.txt`, `..a_answer.txt`, `..b_answer.txt`, `.._post.json`, prose files; shared public prose goes to `AOCD_DATA_DIR/prose/` | `models.py` L199-216 |
| F-4 | `User.id` calls `get_owner(token)` (network) the first time and memoizes `token -> owner` in the class attribute `User._token2id` **and** in `AOCD_CONFIG_DIR/token2id.json`, written with `Path.write_text` (default umask permissions) and **keyed by the raw token** | `models.py` L74-101 |
| F-5 | `get_owner(token)` GETs the hard-coded `https://adventofcode.com/settings`, raises `DeadTokenError` unless the response is 200, and returns `"<authtype>.<username>.<userid>"` (unknown parts become `"unknown"`) | `utils.py` L167-205 |
| F-6 | `default_user()` reads `AOC_SESSION` or `AOCD_CONFIG_DIR/token`; `aocd.data`, `aocd.get_data()` and `Puzzle(..., user=None)` use it | `models.py` L166-196, `get.py` |
| F-7 | `get_owner` logs the raw token at INFO level ("session <token> is dead - status_code=..."); loggers are named by module (`aocd.utils`, `aocd.models`, ...) | `utils.py` L174-176 |
| F-8 | `tokens.json` (`name -> token`) is read only by aocd's own CLI runner; nothing selects a user programmatically | `runner.py` L153 |
| F-9 | Exceptions: `aocd.exceptions.DeadTokenError`, `UnknownUserError`, `AocdError` | `exceptions.py` |

## Decisions

### R-01: Configure aocd by redirecting its data directory into `aoc-data/`
- **Decision**: `configure_aocd(*, data_dir)` sets `AOCD_DIR` and `AOCD_CONFIG_DIR` to the project `aoc-data/` (or the explicit test path), and, if aocd is already imported, also patches `aocd.models.AOCD_DATA_DIR` / `AOCD_CONFIG_DIR`, `aocd.cookies.AOCD_CONFIG_DIR`, `aocd.runner.AOCD_CONFIG_DIR`, and resets `User._token2id` to `None`.
- **Rationale**: F-1 and F-2 make an environment variable alone insufficient once aocd is imported (tests, notebooks). Redirecting keeps tokens, caches and mappings out of `~/.config/aocd`, which cannot serve several accounts, and keeps all runtime data in the gitignored folder (constitution IV).
- **Alternatives**: environment variables only (breaks after first import); copying aocd (forbidden by Principle V); a custom `Puzzle` subclass overriding every path (re-implements aocd storage; high drift risk).

### R-02: One gateway module imports aocd, after configuring it
- **Decision**: `framework/users/_aocd.py` calls `paths.configure_aocd()` (default location) and only then imports `User`, `Puzzle`, `DeadTokenError`, `get_owner` from aocd, re-exporting them. Every other module imports aocd names only from `_aocd`. The unavoidable import-order exception (Ruff `E402`) is justified in that one file.
- **Rationale**: Guarantees F-1 is honoured regardless of import order, in one place (DRY).
- **Alternatives**: function-level imports everywhere (repeated, flagged by Ruff `PLC0415`); setting env vars in `__init__.py` before imports (fragile, same `E402` problem in a worse place).

### R-03: Prime aocd's id memo so it never writes `token2id.json` with raw tokens
- **Decision**: Before building any `Puzzle`, `AocUser.puzzle()` makes sure the user's account details are recorded (running one injected `owner_of(token)` lookup if not) and sets `User._token2id[token] = "<provider>.<name>.<id>"`. aocd then never calls `get_owner` or writes `token2id.json` for our users. As defence in depth, `configure_aocd` creates/chmods `aoc-data/` to mode 0700 so even a stray aocd write is unreachable by other local accounts.
- **Rationale**: F-4 shows aocd persists raw tokens as JSON keys with default permissions; this would break FR-005/FR-007. Priming removes the write; the 0700 directory contains any leak.
- **Alternatives**: delete `token2id.json` after every call (races, still briefly exposed); set `os.umask(0o077)` process-wide (side effects on unrelated code); patch `Path.write_text` (invasive).

### R-04: Per-user data stays under aocd's `<account id>/` folders
- **Decision**: `AocUser.data_dir` is `aoc-data/<account id>/`; we do not relocate aocd's folders.
- **Rationale**: aocd already keys caches by account id (F-3), so a token change keeps the cache and two names can never share a folder (the same-account duplicate is refused at add/verify time). Reuses upstream behaviour instead of reimplementing it (FR-018).
- **Alternatives**: keying folders by local user name (cache lost when a user is renamed, two names for one account would duplicate inputs).

### R-05: Token storage format and safety
- **Decision**: `aoc-data/tokens.json` is a flat `{"name": "token"}` object (aocd-compatible, F-8). Writes: take an exclusive `fcntl.flock` on `aoc-data/.tokens.lock` (poll with a non-blocking attempt for up to 5 s, then `LockTimeoutError`); write a temporary file created with `os.open(..., 0o600)` in the same directory; `fsync`; `os.replace`; `fsync` the directory. The directory is 0700 and the file 0600. Reads: a missing file means no users; an empty, unreadable, non-object, or non-string-valued file raises `DamagedTokenFileError` and is never replaced or repaired (clarification 4).
- **Rationale**: Atomic replace prevents partial files (FR-006); the lock prevents lost updates from two writers (clarification 5); `fcntl` is in the standard library.
- **Alternatives**: SQLite (heavy, not aocd-compatible); lock-file existence checks (stale locks after a crash); `portalocker`/`filelock` packages (new dependency for one call).

### R-06: Recorded account details live in a separate file
- **Decision**: `aoc-data/users.json` maps `name -> {"provider", "account_name", "account_id"}`; written with the same lock/atomic helper (one generic JSON store class reused for both files, DRY). Tokens never appear in it. `list_users()` joins the two files by name and shows `"not yet verified"` where no entry exists.
- **Rationale**: Keeps the aocd-compatible token map unchanged while adding FR-020 data; either file can be inspected or deleted independently.
- **Alternatives**: extend `tokens.json` values to objects (breaks aocd's `tokens.json` readers); store details inside aocd's `token2id.json` (keyed by raw token, see R-03).

### R-07: Parsing aocd's owner string
- **Decision**: Parse `"<provider>.<account_name>.<account_id>"` by splitting on the first `.` for the provider and the last `.` for the id, taking the middle as the account name (names can contain dots). Any missing or `"unknown"` part is stored as `"unknown"`; the id must be digits to count as a known account (an `"unknown.unknown.0"` result is treated as "cannot determine account" and is an error for refresh comparison but still allows `check_token` to report a live token).
- **Rationale**: Handles the real format from F-5 without assuming names are dot-free; satisfies the "unknown details" edge case.
- **Alternatives**: `str.split('.')` (breaks on dotted names).

### R-08: Account mismatch comparison uses the account id only
- **Decision**: A refresh is accepted when the new token's account id equals the recorded id; display name or provider changes with the same id are accepted and the recorded details are updated (edge case "renamed account"). A different id raises `AccountMismatchError` naming both accounts unless `allow_owner_change=True`. With no recorded account, the verified account is recorded.
- **Rationale**: The id is stable (aocd's own design note in `User.id`); names can change.
- **Alternatives**: compare provider and name too (false refusals after a rename).

### R-09: Assisted login with Firefox (originally Selenium)
- **Superseded in 001-007 (2026-11-08)**: the Selenium automated login described in the bullets below was removed. Google refuses automated browsers (issue #2), the plain Firefox window with a throwaway profile works with every provider, and the automated path needed a downloaded third-party driver and could not be tested automatically. The constitution (v1.4.0) no longer approves `selenium`, and the dependency, `default_driver_factory`, the snap-geckodriver workarounds and the Selenium Manager error parsing are gone. The bullets are kept as the record of how the design changed; the current behaviour is in the decision of the "Known limitation and decision" bullet and in the contract.
- **Decision**: `refresh_token` requires `sys.stdin.isatty()` and a display (`DISPLAY` or `WAYLAND_DISPLAY`), starts Firefox through Selenium with a fresh temporary profile (Selenium's default), opens `https://adventofcode.com/auth/login`, polls `driver.get_cookie("session")` every `poll_interval` seconds until it appears or `login_timeout` (default 300 s) expires, verifies it with the injected `owner_of`, applies R-08, stores the token, and always calls `driver.quit()` in a `finally`. `get_cookies()` is never called (spy test), so no other cookie is read. The driver factory, `sleep`, and `owner_of` are injectable so tests use a fake driver and never need a browser or the network. The default factory is one function, `default_driver_factory()`, the only code that imports `selenium`.
- **Rationale**: Advent of Code login is OAuth only (GitHub, Google, Twitter, Reddit), so the owner must sign in themselves; assisted login never touches their credentials (FR-014). Selenium is pure Python (deps: `certifi`, `trio`, `trio-websocket`, `typing_extensions`, `urllib3[socks]`, `websocket-client`), declares Python 3.15 support, and Selenium Manager fetches geckodriver at run time. Firefox is the installed browser on the target machine.
- **Alternatives**: Playwright (downloads its own browsers, pulls `greenlet`, a C extension with no confirmed Python 3.15 wheels); `browser-cookie3` (reads the cookie store, may trigger keychain prompts; rejected by the owner); copy/paste (rejected by the owner); scripting the OAuth form (provider bot detection, would require handling credentials).
- **Known risk (found in UAT-02, issue #1)**: with the snap-packaged Firefox on Ubuntu, `firefox` on the `PATH` is a shell-script launcher, which Selenium Manager passes to geckodriver ("binary is not a Firefox executable"). Separately, the snap `geckodriver` can be left running after `driver.quit()`: AppArmor refuses `signal=term` to the profile `snap.firefox.geckodriver` from processes labelled `vscode` (VS Code terminals and tools started from them, including `sudo`), so Selenium logs `PermissionError` and the process stays; the same `pkill` worked from a terminal outside VS Code, so the leftover depends on where the login is started. **Resolution**: `browser.py` picks the real binary (an explicit `binary=` wins; a launcher script is replaced by `/snap/firefox/current/usr/lib/firefox/firefox`), and when the `PATH` driver is a snap the factory obtains a regular geckodriver through Selenium Manager (`--skip-driver-in-path`), which has no such restriction. Verified by experiment on one machine (Firefox 158.0 snap, geckodriver 0.37.1, Selenium 4.52.0), run from a VS Code terminal: session started, no leftover process. The downloaded driver is a third-party binary fetched over HTTPS from the official `mozilla/geckodriver` releases; Selenium Manager offers no signature check beyond that. Cleanup of drivers left by older runs: run it from a terminal that VS Code did not start (check with `cat /proc/self/attr/current`, which should print `unconfined`): `pgrep -af '^/snap/firefox/[0-9]+/usr/lib/firefox/geckodriver '` to list them and `pkill -f '^/snap/firefox/[0-9]+/usr/lib/firefox/geckodriver '` to stop them; logging out or rebooting also clears them. This does not touch your Firefox. The real-browser path is still not testable in automated runs (no network, no browser); the unit, integration, and BDD tests use a fake Selenium and real files.
- **Known limitation and decision (found in UAT, issue #2)**: Google refuses automated browsers: Google answered with "This browser or app may not be secure" right after the username was submitted, because an automated browser identifies itself as automated (page JavaScript runs and `navigator.webdriver` is `True`; the refusal comes after the username is submitted, also from a terminal outside VS Code). **Decision (2026-11-08): option A** documented and warned early (merged); then **option B** as the default sign-in. **Option B**: `plain_browser.py` starts an ordinary `firefox --no-remote --profile <new temporary folder> <login url>` with no Marionette, remote-debugging, headless, or preference option and no Selenium or geckodriver, so the window is not automated and every provider including Google works. Only the `session` cookie for `adventofcode.com` is selected, as soon as it appears (expiry about 13 months). **Correction (UAT-21 probes):** Firefox keeps `cookies.sqlite` locked exclusively while it runs, so a direct read-only open fails with "database is locked" and the cookie became readable only when Firefox exited; the earlier experiment result "readable about a minute in" was wrong. The reader therefore copies `cookies.sqlite` and `cookies.sqlite-wal` into a private temporary folder and queries the copy (a new cookie sits in the write-ahead log until shutdown); a copy taken mid-write just fails and is retried. In a probe the cookie appeared in the copy about 30 seconds into the sign-in, and SIGTERM to the one process the tool starts closed the snap Firefox in under a second. After the cookie is captured the tool closes the window itself; only if Firefox is still running after a few seconds is the owner asked to close it, with a bounded wait (about 60 s) after which the profile is deleted, or kept owner-only with its path printed if Firefox is still running. The owner's own profile is never opened. A snap Firefox can only read folders under its own `common` folder, so the profile goes under `~/snap/firefox/common/` there; the `firefox` on the `PATH` of a snap installation is a launcher script outside the snap folder, so a script counts as the snap when the snap's own program exists (UAT-21 attempt 1: a profile in `/tmp` made Firefox exit at once). An exit within about 2 seconds of the start is reported as a start failure with Firefox's exit status and last error line, not as a closed window. The automated browser stays as the explicit opt-in `driver_factory=default_driver_factory`. **Not done on purpose (option E)**: hiding `navigator.webdriver`, spoofing the user agent, or any other attempt to look unautomated: open-ended trial and error on the owner's real account, repeated breakage, and the browser would state something false about itself. **Still planned (option C)**: a manual hidden-prompt `enter_token` (TODO-006) as a fallback.
- **Readable start failures (found in UAT-16, issue #3)**: Selenium's error text for a failed start can be a long block (the whole Selenium Manager command line, a result dictionary, a stack trace). `BrowserStartError` now carries a one-line summary, and the full text stays on `__cause__` and in the debug log; no new data is read.

### R-10: Redaction of tokens in logs and messages
- **Decision**: `redaction.mask_token(token)` returns `"...abcd"` (last four characters; shorter tokens return `"..."`). A `logging.Filter` subclass holds the set of currently registered tokens and replaces each occurrence in `record.getMessage()` and `record.args` with its masked form; `configure_aocd` attaches it to the `aocd` logger tree (F-7) via a handler-independent logger filter on `logging.getLogger("aocd")` and each existing child logger. Every error message in `errors.py` formats tokens only through `mask_token`; `AocUser.__repr__` shows the name only.
- **Rationale**: Closes F-7; satisfies FR-007 and SC-002.
- **Alternatives**: raising the aocd log level (hides useful warnings, does not mask DEBUG/INFO at other levels); trusting callers to never log.

### R-11: Errors name the fix
- **Decision**: One base `UserError` plus specific subclasses (see [contracts/errors.md](contracts/errors.md)); messages state the user name, the cause, and the fix (for example `refresh_token(name='alex')`), and never contain more than `mask_token(token)`.
- **Alternatives**: reuse aocd's `DeadTokenError` directly (message contains no user name or fix; wrong abstraction level).

### R-12: Testing strategy that stays offline
- **Decision**: No test touches the network (pytest-socket, loopback only). Owner lookups use an injected `owner_of`; puzzle fetches go to a loopback `pytest-httpserver` with `aocd.models.URL` monkeypatched; the browser is a fake driver; time uses injected `sleep` and `time-machine`; aocd global state (env vars, module constants, `User._token2id`, logger filters) is saved and restored by fixtures so tests are xdist and random-order safe. BDD features (one per user story) cover every spec acceptance scenario. A hypothesis test round-trips any valid name through the store.
- **Rationale**: Constitution Principle VIII; spec FR-019.
- **Alternatives**: recording real responses (real puzzle text and tokens must never be committed).

## Open items

None blocking. Items deliberately left to implementation tasks: exact lock helper naming, whether
`AccountStore` and `TokenStore` share a base class (preferred: one generic `JsonStore`), and the
final wording of error messages (tests assert required content, not exact prose).
