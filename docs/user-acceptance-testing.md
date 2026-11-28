# User acceptance testing: multi-user support (feature 001), page caching (feature 002), site interaction (feature 003), account identity (feature 004), and the installable framework (feature 005)

The automated suite (1,382 tests at the time of Run 4: unit, integration, and BDD, at 100% branch coverage) proves the behaviour with fakes and a loopback server. It never starts a real browser, never signs in to Advent of Code, and never touches a real account. The tests below need a person and real accounts, so they run by hand and are recorded here. They complete task T053 of `specs/001-multi-user-support/tasks.md` (and record T052).

> **History note (feature 004).** Runs 1 to 4 are signed-off records and are kept as they were. Their commands were valid before feature 004: several call `add_user` (no longer a public function) or read `aoc-data/tokens.json` and `aoc-data/users.json` (replaced by `aoc-data/accounts.json`, migrated at the first read, the old files kept untouched). To repeat the intent of those cases today use Run 5, which has the equivalents: UAT-48 and UAT-49 (migration and names), UAT-50 to UAT-55 (sign-in, token entry, the window closed early), UAT-57 (wait limits and a damaged file) and UAT-58 (no token anywhere, modes and leftovers).

> **History note (feature 005).** The import name of the framework changed from `framework` to `aoc_framework`, and the project is installed as an editable package by `uv sync`. Runs 1 to 5 are signed-off records and keep their commands as they were: they name the earlier module `framework` and set `PYTHONPATH=src`. To repeat their intent today, replace the module name by `aoc_framework` (the `PYTHONPATH=src` is then unnecessary). Run 6 covers the build, the install, the source copy and the data folder of feature 005.

## Safety rules (read first)

- Use only your own Advent of Code accounts.
- Never paste, screenshot, or commit a token, a cookie, or puzzle input. Evidence fields hold only file modes, pass or fail, provider names, and local user names. Account ids are optional.
- If a token is exposed, treat that session as compromised: replace it with a fresh sign-in (UAT-02) and do not reuse the exposed value.
- The tests create the users `uat-a`, `uat-b`, and `uat-x` and data under `aoc-data/` (gitignored). Nothing here is committed.
- Run every command from the project root. Since feature 005 `uv sync` installs the framework as an editable package, so the commands of Run 6 need no `PYTHONPATH`; the commands of Runs 1 to 5 are history and keep `PYTHONPATH=src` and the old module name `framework`.

## Prerequisites

- Branch `main` (or the branch under test) with `uv sync` done; record the commit below.
- Firefox installed and a graphical session (`DISPLAY` or `WAYLAND_DISPLAY`). No driver or other download is needed.
- An interactive terminal inside that graphical session.
- Two Advent of Code accounts, A and B, and a clean `aoc-data/` (or one with none of the users above). Any sign-in provider works, Google included.
- **Leftover check:** before and after every case that opens a browser, run `ls -d "$HOME"/snap/firefox/common/aoc-* /tmp/aoc-* 2>&1`. It must show nothing (no temporary profile or snapshot left behind), and your own Firefox must stay untouched.
- Run 1 (before issue #2) used a Selenium login: its cases refer to a geckodriver process count and to a downloaded geckodriver. That login was removed in feature branch 001-007; those records are history.

## How to record a run

1. Add a row to the run table and a results section for the run (copy the case tables below).
2. For each case, fill the actual result, set the outcome to **Pass**, **Fail**, **Blocked** (with the reason), or leave **Not run**, and add date, tester, and non-secret evidence.
3. Failures become issues (`/gl-issue`); note the issue number in Notes.
4. The record is changed on a branch and merged like any other change. The assistant updates it only from outcomes the owner reports and never marks a case **Pass** on its own.

## Test cases

Run them in order; later cases depend on earlier ones.

**Role swap (decided 2026-11-08):** Reddit blocked repeated automated sign-ins during the first attempt of UAT-08. From UAT-08 on, the user under test is `uat-b` (the Reddit account) and the other account is signed in through GitHub (account A). UAT-01 to UAT-07 used the original roles and remain valid. UAT-13 to UAT-18 use `uat-b` as their target user. The product rules covered are the same; only the providers are reversed.

### UAT-01 Register a user without a token

**Traces:** US2-1, FR-008

**Preconditions:** Clean `aoc-data/` (or one that has no `uat-a`).

**Steps:**

1. `PYTHONPATH=src uv run python -c "from framework.users import add_user, list_users; add_user(name='uat-a'); print(list_users())"`

**Expected:** No network access and no browser; the output shows `uat-a` with no account (not yet verified) and no token.

| Actual result | Outcome | Date | Tester | Evidence | Notes |
|---------------|---------|------|--------|----------|-------|
| Terminal printed `[UserSummary(name='uat-a', account=None)]`; no Firefox window opened; `aoc-data/tokens.json` was created with one entry for `uat-a` and no token. | Pass | 2026-11-08 | David Rotthoff | Terminal output as quoted; no browser launched; `tokens.json` has one token-less entry (contents described by the tester, not read by the assistant). | "No network access" was not independently observed; `add_user` makes no request by design. Clean `aoc-data/` before this run (folder removed and recreated by the command). |

### UAT-02 Assisted login for account A

**Traces:** US3-3, FR-011, FR-013, FR-014, FR-016

**Preconditions:** UAT-01 done; interactive terminal in a graphical session; Firefox and geckodriver installed.

**Steps:**

1. `PYTHONPATH=src uv run python -c "from framework.users import refresh_token; print(refresh_token(name='uat-a'))"`
2. A Firefox window opens at the Advent of Code login page with a fresh profile (none of your saved sign-ins). Sign in with account A yourself.
3. Watch the terminal: it prints the provider, account name, and account id, and no token. The window closes by itself.

**Expected:** The recorded account for `uat-a` is printed (provider, account name, id); the browser window is closed; no token is shown anywhere. The line `Obtaining a regular geckodriver ...` may appear on standard error. No `PermissionError` messages, and the `geckodriver` process count is the same afterwards (see the process check). Attempt 1 failed before the fix (issue #1); attempt 2 is the re-test on the fixed code.

| Actual result | Outcome | Date | Tester | Evidence | Notes |
|---------------|---------|------|--------|----------|-------|
| No Firefox window opened. The command ended with `framework.users.errors.BrowserStartError: The browser could not be started: Message: binary is not a Firefox executable ... Check that Firefox is installed and a display is available; nothing was stored.` (raised from `default_driver_factory`; the underlying Selenium error is `InvalidArgumentException: binary is not a Firefox executable`). Selenium also logged `Error terminating service process` with `PermissionError: [Errno 13] Permission denied` several times. | Fail | 2026-11-08 | David Rotthoff | Terminal traceback as described (no token in it). Read-only checks afterwards: no `geckodriver` process was left running; `/usr/bin/firefox` is a POSIX shell script (launcher), the real browser is the snap `firefox 158.0-2`; `/snap/bin/geckodriver` is a snap-confined binary; Selenium 4.52.0. | Environment-related defect, not yet fixed: the default factory starts Firefox with default options, and on this machine Selenium ends up pointing geckodriver at the shell-script launcher rather than the real Firefox binary (suspected, not yet confirmed). The failure behaved as designed in two respects: a clear `BrowserStartError` and nothing stored (tester to confirm `tokens.json` is unchanged). Issue to be raised with `/gl-issue`; blocks UAT-03 to UAT-11 until fixed. Also relevant to UAT-16. |
| (attempt 2, after the fix) Sign-in with account A succeeded. The terminal printed `AccountDetails(provider='github', account_name='mdrotthoff', ...)` (account id omitted here; optional). The Firefox window opened with a fresh profile and closed by itself. No `PermissionError` or `Error terminating service process` messages appeared. The line `Obtaining a regular geckodriver ...` appeared on standard error, as designed for a snap `geckodriver` on the PATH. | Pass | 2026-11-08 | David Rotthoff | Terminal output as described (no token shown). Process check: tester did not run it; the assistant checked read-only afterwards: 0 geckodriver processes remained and the tester's own Firefox (PID 8008) was untouched. Code under test: `main` at `fe281dd`. | **Separate finding, not a failure of this case:** Google sign-in could not be used in the automated Firefox (tester reported the page needed JavaScript); GitHub worked. Not yet investigated; may need an issue. Consequence: account B for UAT-06 must be an account that can sign in with a provider that works here (GitHub or another). |

### UAT-03 Listing shows details and no token

**Traces:** US2-1a, FR-020, SC-009

**Preconditions:** UAT-02 passed.

**Steps:**

1. `PYTHONPATH=src uv run python -c "from framework.users import list_users; print(list_users())"`

**Expected:** `uat-a` is shown with provider, account name, and account id; no token appears.

| Actual result | Outcome | Date | Tester | Evidence | Notes |
|---------------|---------|------|--------|----------|-------|
| `list_users()` printed one entry: `UserSummary(name='uat-a', account=AccountDetails(provider='github', account_name='mdrotthoff', ...))` (account id shown by the tool; omitted here, it is optional). | Pass | 2026-11-08 | David Rotthoff | Terminal output as described; the tester found no token-like string anywhere in the output. | The tester's pasted line lacked the leading `[` of the list; taken as a copy artifact. |

### UAT-04 A real input lands only in A's folder

**Traces:** US1-1, FR-001, SC-001

**Preconditions:** UAT-02 passed.

**Steps:**

1. `PYTHONPATH=src uv run python -c "from framework.users import get_user; p = get_user(name='uat-a').puzzle(year=2015, day=1); print(len(p.input_data))"` (prints only a length, never the input).
2. `ls aoc-data` (names only).

**Expected:** A number is printed; `aoc-data/` contains a folder named after A's account id holding `2015_01_input.txt`, and no other user's folder.

| Actual result | Outcome | Date | Tester | Evidence | Notes |
|---------------|---------|------|--------|----------|-------|
| The command printed `7000` (the length of the input; the input itself was never printed). `ls aoc-data` listed exactly: a folder named after A's account id, `tokens.json`, and `users.json`; no other user's folder. | Pass | 2026-11-08 | David Rotthoff | Terminal output as described. The tester reports the cached file is the expected size. | The file name inside the account folder was not listed in the report, so `2015_01_input.txt` is not independently confirmed (the assistant does not read `aoc-data/`). The account id folder name is omitted here (optional). |

### UAT-05 Private modes and nothing leaks into git

**Traces:** US2-1, FR-005, FR-017, SC-006

**Preconditions:** UAT-04 passed.

**Steps:**

1. `stat -c '%a %n' aoc-data aoc-data/tokens.json aoc-data/users.json`
2. `git status --short`

**Expected:** `aoc-data` is `700`, `tokens.json` and `users.json` are `600`; `git status` shows nothing from `aoc-data/`.

| Actual result | Outcome | Date | Tester | Evidence | Notes |
|---------------|---------|------|--------|----------|-------|
| `stat` printed `700 aoc-data`, `600 aoc-data/tokens.json`, `600 aoc-data/users.json`. `git status --short` showed only the modified UAT document (an uncommitted edit by the assistant); nothing from `aoc-data/`. | Pass | 2026-11-08 | David Rotthoff | Terminal output as described. | The modified UAT document in `git status` is the record itself, not a leak. |

### UAT-06 A second account stays separate

**Traces:** US1-1, US1-2, FR-001, FR-003, SC-004

**Preconditions:** UAT-05 passed; you have a second account B.

**Steps:**

1. `PYTHONPATH=src uv run python -c "from framework.users import add_user; add_user(name='uat-b')"`
2. `PYTHONPATH=src uv run python -c "from framework.users import refresh_token; print(refresh_token(name='uat-b'))"` and sign in with account B.
3. `PYTHONPATH=src uv run python -c "from framework.users import get_user; p = get_user(name='uat-b').puzzle(year=2015, day=1); print(len(p.input_data))"`
4. `PYTHONPATH=src uv run python -c "from framework.users import list_users; print(list_users())"` and `ls aoc-data`.

**Expected:** Two different account folders exist, one per user; the listing shows two different accounts; A's folder and token are unchanged by B's steps.

| Actual result | Outcome | Date | Tester | Evidence | Notes |
|---------------|---------|------|--------|----------|-------|
| Not run: blocked. | Blocked | 2026-11-08 | David Rotthoff | None. | No second Advent of Code account that can sign in through the automated Firefox is available (the tester's second account is Google-based, and Google sign-in is unusable in the automated browser). To be raised as an issue; re-run when an account B exists. |
| (re-planned, account B exists) `uat-b` was added without a token, then `refresh_token(name='uat-b')` printed `AccountDetails(provider='reddit', account_name='drotthoff', ...)` (id omitted; optional): the Reddit sign-in worked in the automated Firefox, the window closed by itself, and the geckodriver count was 0 before and after. B's input fetch printed `7000`. `list_users()` showed two users with different accounts: `uat-a` (github, mdrotthoff) and `uat-b` (reddit, drotthoff). `ls aoc-data` showed exactly two account folders (one per account), `tokens.json`, and `users.json`. | Pass | 2026-11-08 | David Rotthoff | Terminal output as described; the `Obtaining a regular geckodriver ...` line appeared. Code under test: `main` at `fe281dd`. | A's account folder is still present and A's entry in the listing is unchanged; A's token itself was not inspected (the assistant does not read `aoc-data/`). Reddit sign-in works here, unlike Google. |

### UAT-07 Refreshing with the same account succeeds

**Traces:** US3-3, US3-4a, FR-015

**Preconditions:** UAT-02 passed (this case needs only account A; it does not depend on UAT-06).

**Steps:**

1. `PYTHONPATH=src uv run python -c "from framework.users import refresh_token; print(refresh_token(name='uat-a'))"` and sign in with account A again.

**Expected:** The refresh succeeds and prints A's account; the account folder is the same as before.

| Actual result | Outcome | Date | Tester | Evidence | Notes |
|---------------|---------|------|--------|----------|-------|
| Refresh with the same GitHub account succeeded. The terminal printed `AccountDetails(provider='github', account_name='mdrotthoff', ...)` with the same account id as in UAT-02 (id omitted here; optional). The window closed by itself and no `PermissionError` or `Error terminating service process` messages appeared. | Pass | 2026-11-08 | David Rotthoff | Terminal output: `Obtaining a regular geckodriver ...` line appeared, then `Opening Firefox for user 'uat-a' ...`, then the account line. Process check (tester): anchored geckodriver count 0 before and 0 after. Code under test: `main` at `fe281dd`. | Needs only account A (does not depend on UAT-06). |

### UAT-08 An account held by another local user is refused

**Traces:** FR-015

**Preconditions:** UAT-07 passed; `uat-a` and `uat-b` are both registered.

**Steps:**

1. `PYTHONPATH=src uv run python -c "from framework.users import refresh_token; refresh_token(name='uat-b')"` and sign in with the **GitHub** account A (which `uat-a` already holds).

**Expected:** The refresh is refused with a message naming `uat-a` as the user that holds the account; `uat-b`'s token is unchanged; the window closes; the geckodriver count is unchanged.

| Actual result | Outcome | Date | Tester | Evidence | Notes |
|---------------|---------|------|--------|----------|-------|
| Not run: blocked. | Blocked | 2026-11-08 | David Rotthoff | None. | No second Advent of Code account that can sign in through the automated Firefox is available (the tester's second account is Google-based, and Google sign-in is unusable in the automated browser). To be raised as an issue; re-run when an account B exists. |
| Original roles (sign in as the Reddit account B for `uat-a`): Reddit showed an error or block page; the run was abandoned. | Blocked | 2026-11-08 | David Rotthoff | None (no sign-in completed; no driver process or extra Firefox was left, checked read-only by the assistant). | Details of the page and of the terminal output were not reported. Likely cause reported by the tester: signing in too often with automation. Not a product failure; the roles were swapped (see the note under Test cases). |
| (roles swapped) `refresh_token(name='uat-b')`, signing in with the GitHub account A (held by `uat-a`), was refused: `framework.users.errors.AccountAlreadyRegisteredError: That account is already registered as user 'uat-a'; nothing was stored for 'uat-b'.` The raise came from `record_verified` in `store.py`, called from `refresh_token`. The Firefox window closed by itself. | Pass | 2026-11-08 | David Rotthoff | Terminal output as described (no token in the message or the traceback). Process check (tester): anchored geckodriver count 0 before and 0 after. Code under test: `main` at `fe281dd`. | `uat-b`'s token itself was not inspected (the assistant does not read `aoc-data/`); the message states that nothing was stored. The GitHub sign-in worked again from the automated Firefox. |

### UAT-09 Removing a user keeps the data

**Traces:** US2-3, FR-001, SC-006

**Preconditions:** UAT-08 passed.

**Steps:**

1. `PYTHONPATH=src uv run python -c "from framework.users import remove_user, list_users; remove_user(name='uat-a'); print(list_users())"`
2. `ls aoc-data`

**Expected:** Only `uat-b` is listed; A's account folder is still there; B's folder and token are untouched.

| Actual result | Outcome | Date | Tester | Evidence | Notes |
|---------------|---------|------|--------|----------|-------|
| Not run: blocked. | Blocked | 2026-11-08 | David Rotthoff | None. | No second Advent of Code account that can sign in through the automated Firefox is available (the tester's second account is Google-based, and Google sign-in is unusable in the automated browser). To be raised as an issue; re-run when an account B exists. |
| (roles swapped) `remove_user(name='uat-a')` then `list_users()` printed exactly one user: `UserSummary(name='uat-b', account=AccountDetails(provider='reddit', account_name='drotthoff', ...))` (id omitted; optional). `ls aoc-data` still listed both account folders (one per account), `tokens.json`, and `users.json`. | Pass | 2026-11-08 | David Rotthoff | Terminal output as described. Code under test: `main` at `fe281dd`. | The removed user's cached data was kept (its folder is still present), as the case requires. The contents of the folders were not inspected (the assistant does not read `aoc-data/`). |

### UAT-10 A different account is refused naming both

**Traces:** US3-4, FR-015, SC-004

**Preconditions:** UAT-09 passed (account A is now unregistered).

**Steps:**

1. `PYTHONPATH=src uv run python -c "from framework.users import refresh_token; refresh_token(name='uat-b')"` and sign in with the **GitHub** account A.

**Expected:** The refresh is refused; the message names both accounts (expected reddit and its account name, found github and its account name) and no token; nothing is stored; the window closes.

| Actual result | Outcome | Date | Tester | Evidence | Notes |
|---------------|---------|------|--------|----------|-------|
| Not run: blocked. | Blocked | 2026-11-08 | David Rotthoff | None. | No second Advent of Code account that can sign in through the automated Firefox is available (the tester's second account is Google-based, and Google sign-in is unusable in the automated browser). To be raised as an issue; re-run when an account B exists. |
| (roles swapped) `refresh_token(name='uat-b')`, signing in with the GitHub account A (no longer held by any local user), was refused: `framework.users.errors.AccountMismatchError: The new token belongs to github/mdrotthoff but user 'uat-b' is recorded as reddit/drotthoff; nothing was stored. Pass allow_owner_change=True to switch accounts.` The Firefox window closed by itself. | Pass | 2026-11-08 | David Rotthoff | Terminal output as described: the stderr lines `Obtaining a regular geckodriver ...` and `Opening Firefox for user 'uat-b' ...`, then the traceback ending in the message above; no token in the message or traceback. Process check (tester): anchored geckodriver count 0 before and 0 after. Code under test: `main` at `fe281dd`. | Both accounts are named by provider and account name, as the case requires. `uat-b`'s stored token and account were not inspected (the assistant does not read `aoc-data/`); the message states that nothing was stored. |

### UAT-11 A different account is accepted only when allowed

**Traces:** US3-4, FR-015

**Preconditions:** UAT-10 passed.

**Steps:**

1. `PYTHONPATH=src uv run python -c "from framework.users import refresh_token; print(refresh_token(name='uat-b', allow_owner_change=True))"` and sign in with the **GitHub** account A.
2. `PYTHONPATH=src uv run python -c "from framework.users import list_users; print(list_users())"` (no restore: UAT-12 to UAT-19 only need a registered user with a token).

**Expected:** Step 1 succeeds and prints the GitHub account; step 2 shows `uat-b` with the github account (it no longer shows reddit).

| Actual result | Outcome | Date | Tester | Evidence | Notes |
|---------------|---------|------|--------|----------|-------|
| Not run: blocked. | Blocked | 2026-11-08 | David Rotthoff | None. | No second Advent of Code account that can sign in through the automated Firefox is available (the tester's second account is Google-based, and Google sign-in is unusable in the automated browser). To be raised as an issue; re-run when an account B exists. |
| (roles swapped) `refresh_token(name='uat-b', allow_owner_change=True)`, signing in with the GitHub account A, succeeded and printed `AccountDetails(provider='github', account_name='mdrotthoff', ...)` (id omitted; optional). The Firefox window closed by itself. The recorded account for `uat-b` is now github/mdrotthoff (shown from `users.json`, which holds account details only). | Pass | 2026-11-08 | David Rotthoff | Terminal output as described: stderr lines `Obtaining a regular geckodriver ...` and `Opening Firefox for user 'uat-b' ...`, then the account line. Process check (tester): anchored geckodriver count 0 before and 0 after. Code under test: `main` at `fe281dd`. | Step 2 was shown by the tester pasting `users.json` (one entry, `uat-b`, github/mdrotthoff, no token) instead of `list_users()`; same facts. No restore step (by design after the role swap): `uat-b` now holds the GitHub account for UAT-12 to UAT-19. |

### UAT-12 An expired token is reported masked

**Traces:** US3-1, FR-007, FR-010

**Preconditions:** A throwaway user with a made-up token (never a real one).

**Steps:**

1. `PYTHONPATH=src uv run python -c "from framework.users import add_user, check_token; add_user(name='uat-x', token='0123456789abcdef' * 8); check_token(name='uat-x')"`
2. Clean up: `PYTHONPATH=src uv run python -c "from framework.users import remove_user; remove_user(name='uat-x')"`

**Expected:** Step 1 fails with an expired-token message that names `uat-x`, shows at most the last four characters (`...cdef`), and names `refresh_token(name='uat-x')`; the full made-up value is not shown.

| Actual result | Outcome | Date | Tester | Evidence | Notes |
|---------------|---------|------|--------|----------|-------|
| `check_token(name='uat-x')` for a throwaway user with a made-up token was refused: `framework.users.errors.ExpiredTokenError: The token ...cdef for user 'uat-x' has expired. Run refresh_token(name='uat-x') to sign in again.` The chained cause (aocd's `DeadTokenError`) also showed only `...cdef`. The full made-up value did not appear in the output. The cleanup (`remove_user(name='uat-x')`) succeeded. | Pass | 2026-11-08 | David Rotthoff | Terminal output as described (the made-up value is not a real token). Code under test: `main` at `fe281dd`. | The traceback echoes the source line of the `python -c` command (here `'0123456789abcdef' * 8`, the made-up value as written), so a real token must never be typed into a `-c` command; tokens are only gathered with `refresh_token`. This case sent one request with the made-up token to adventofcode.com and touched no real account. |

### UAT-13 Login timeout stores nothing

**Traces:** US3-5, FR-016

**Preconditions:** UAT-11 passed.

**Steps:**

1. `PYTHONPATH=src uv run python -c "from framework.users import refresh_token; refresh_token(name='uat-b', login_timeout=20.0, poll_interval=1.0)"`; when the window opens, do **not** sign in; wait about 20 seconds.

**Expected:** A login-timeout error naming `uat-b` appears; the window closes; `uat-b`'s token and account are unchanged (`list_users()` as in UAT-03).

| Actual result | Outcome | Date | Tester | Evidence | Notes |
|---------------|---------|------|--------|----------|-------|
| With no sign-in, the 20-second wait ended in `framework.users.errors.LoginTimeoutError: No sign-in for 'uat-b' within 20 seconds; nothing was stored. Run refresh_token(name='uat-b') again.` The Firefox window closed by itself. `list_users()` afterwards still showed `uat-b` as github/mdrotthoff (unchanged). | Pass | 2026-11-08 | David Rotthoff | Terminal output as described, including the stderr lines `Obtaining a regular geckodriver ...` and `Opening Firefox for user 'uat-b' ... waiting up to 20 seconds.` Process check (tester): anchored geckodriver count 0 before (first line) and 0 after. Code under test: `main` at `fe281dd`. | Run with the swapped roles (target user `uat-b`). The 300-second default is covered by the unit tests; this case used the short `login_timeout=20.0` on purpose. |

### UAT-14 Closing the window early

**Traces:** US3-6, FR-016

**Preconditions:** UAT-11 passed.

**Steps:**

1. `PYTHONPATH=src uv run python -c "from framework.users import refresh_token; refresh_token(name='uat-b')"`; when the window opens, close it yourself without signing in.

**Expected:** A browser-closed error appears promptly (well before 300 seconds); nothing is stored; `uat-b` is unchanged.

| Actual result | Outcome | Date | Tester | Evidence | Notes |
|---------------|---------|------|--------|----------|-------|
| After the tester closed the Firefox window without signing in, the command ended promptly with `framework.users.errors.BrowserClosedError: The browser was closed before sign-in finished for 'uat-b'; nothing was stored. Run refresh_token(name='uat-b') again.` `list_users()` afterwards still showed `uat-b` as github/mdrotthoff (unchanged). | Pass | 2026-11-08 | David Rotthoff | Terminal output as described, including the stderr lines `Obtaining a regular geckodriver ...` and `Opening Firefox for user 'uat-b' ... waiting up to 300 seconds.` The error came from the closed-window path in `_wait_for_session`, not from the timeout. Process check (tester): anchored geckodriver count 0 before and 0 after. Code under test: `main` at `fe281dd`. | The tester reports the error appeared promptly after closing the window (not timed precisely). Run with the swapped roles (target user `uat-b`). |

### UAT-15 No terminal and no display start no browser

**Traces:** US3-8, FR-012

**Preconditions:** UAT-11 passed.

**Steps:**

1. No terminal: `PYTHONPATH=src uv run python -c "from framework.users import refresh_token; refresh_token(name='uat-b')" < /dev/null`
2. No display (from a terminal): `env -u DISPLAY -u WAYLAND_DISPLAY PYTHONPATH=src uv run python -c "from framework.users import refresh_token; refresh_token(name='uat-b')"`

**Expected:** Step 1 fails with a not-interactive error; step 2 fails with a no-display error; in both cases no browser window appears and `uat-b` is unchanged.

| Actual result | Outcome | Date | Tester | Evidence | Notes |
|---------------|---------|------|--------|----------|-------|
| No browser window opened in either part. Part 1 (`< /dev/null`) failed at once with `framework.users.errors.NotInteractiveError: refresh_token needs an interactive terminal; run it from a terminal session.` raised by `_require_terminal`. Part 2 (`env -u DISPLAY -u WAYLAND_DISPLAY`) failed at once with `framework.users.errors.NoDisplayError: refresh_token needs a display (DISPLAY or WAYLAND_DISPLAY is not set); run it from a desktop session.` raised by `_require_display`. `list_users()` afterwards still showed `uat-b` as github/mdrotthoff (unchanged). | Pass | 2026-11-08 | David Rotthoff | Terminal output as described. Process check (tester): anchored geckodriver count 0 before and 0 after. Code under test: `main` at `fe281dd`. | Run with the swapped roles (target user `uat-b`). Both errors are raised before any driver is started, so no `Obtaining a regular geckodriver` line appeared. |

### UAT-16 Browser start failure is reported clearly

**Traces:** FR-011, R-09

**Preconditions:** UAT-02 passed on the fixed code (so a start failure can be told apart from a real problem); `uat-b` registered.

**Steps:**

1. Ask for a Firefox binary that does not exist: `PYTHONPATH=src uv run python -c "from functools import partial; from pathlib import Path; from framework.users import refresh_token; from framework.users.acquire import default_driver_factory; refresh_token(name='uat-b', driver_factory=partial(default_driver_factory, binary=Path('/nonexistent/firefox')))"`
2. Run the process check from the prerequisites before and after.

**Expected:** A `BrowserStartError` that repeats the cause reported by Selenium Manager, geckodriver, or Selenium (for a missing binary, Selenium Manager fails with `Browser path does not exist: <path>`; found in the first run of this case) and says how to choose the browser or driver (`binary=` / `driver=`); nothing is stored (`uat-b`'s token and account are unchanged); no window appears; the `geckodriver` process count is unchanged.

| Actual result | Outcome | Date | Tester | Evidence | Notes |
|---------------|---------|------|--------|----------|-------|
| No window appeared. After the stderr line `Obtaining a regular geckodriver ...`, the command ended with `framework.users.errors.BrowserStartError: The browser could not be started: Message: Unsuccessful command executed: <selenium-manager command line> ... code: 65 {'code': 65, 'message': 'Browser path does not exist: /nonexistent/firefox', ...}. Check that Firefox is installed and a display is available; nothing was stored. To choose the browser or driver yourself, pass driver_factory=functools.partial(default_driver_factory, binary=..., driver=...).` `list_users()` afterwards still showed `uat-b` as github/mdrotthoff (unchanged). | Pass | 2026-11-08 | David Rotthoff | Terminal output as described (the chained tracebacks show the failure came from Selenium Manager inside `default_driver_factory`). Process check (tester): anchored geckodriver count 0 before and 0 after. Code under test: `main` at `fe281dd`. | The failure happens one step earlier than this case's original wording assumed: Selenium Manager rejects the missing browser path (code 65) before geckodriver is asked to start it; the Expected text was corrected accordingly. Observation, not a failure: the message embeds the full Selenium Manager command line and is long. Run with the swapped roles (target user `uat-b`). |

### UAT-17 Unknown user and missing name are rejected

**Traces:** US1-3, US1-4, FR-002

**Preconditions:** `uat-b` registered.

**Steps:**

1. `PYTHONPATH=src uv run python -c "from framework.users import get_user; get_user(name='ghost')"`
2. `PYTHONPATH=src uv run python -c "from framework.users import get_user; get_user(name='')"`
3. With `AOC_SESSION=anything` set in the environment: `AOC_SESSION=anything PYTHONPATH=src uv run python -c "from framework.users import get_user; get_user(name='')"`

**Expected:** Each fails before any network access; step 1 lists the known users (`uat-b`); steps 2 and 3 say a user name is required; the environment variable has no effect.

| Actual result | Outcome | Date | Tester | Evidence | Notes |
|---------------|---------|------|--------|----------|-------|
| Step 1 (`name='ghost'`): `framework.users.errors.UnknownUserError: Unknown user 'ghost'. Known users: uat-b.` Step 2 (`name=''`): `UnknownUserError: A user name is required; none was given. Known users: uat-b.` Step 3 (same call with `AOC_SESSION=anything` set): the identical message; the value `anything` appears nowhere and has no effect. | Pass | 2026-11-08 | David Rotthoff | Terminal output as described. All three tracebacks end in the registry lookup (`token_for` for step 1, the empty-name check in `get_user` for steps 2 and 3). Code under test: `main` at `fe281dd`. | "Before any network access" was inferred from the immediate failure and the code path (no browser or request is started before these checks), not measured. Run with the swapped roles (the known user is `uat-b`). |

### UAT-18 Purging removes only the named user's data

**Traces:** US2-3, SC-006

**Preconditions:** `uat-b` registered and verified (after UAT-11 it holds the GitHub account A). The other (Reddit) account's folder is still present from UAT-06.

**Steps:**

1. `PYTHONPATH=src uv run python -c "from framework.users import remove_user; remove_user(name='uat-b', purge_data=True)"`
2. `ls aoc-data`

**Expected:** The folder of the account `uat-b` holds (the GitHub account) is gone; the Reddit account's folder is still there; no other file is removed except `uat-b`'s entries in `tokens.json` and `users.json`.

| Actual result | Outcome | Date | Tester | Evidence | Notes |
|---------------|---------|------|--------|----------|-------|
| Before the purge both account folders were present. `remove_user(name='uat-b', purge_data=True)` then `list_users()` printed `[]`. Afterwards `ls aoc-data` showed only the Reddit account's folder, `tokens.json`, and `users.json`: the folder of the account `uat-b` held (the GitHub account) was gone and the other account's folder remained. | Pass | 2026-11-08 | David Rotthoff | Terminal output as described (folder names are the accounts' ids; omitted here, optional). Code under test: `main` at `fe281dd`. | Run with the swapped roles: `uat-b` held the GitHub account after UAT-11, so the GitHub folder was the one removed. File contents were not inspected (the assistant does not read `aoc-data/`). After this case no registered user remains. |

### UAT-19 No token appears anywhere it should not

**Traces:** US2-4, FR-007, SC-002

**Preconditions:** After UAT-01 to UAT-18.

**Steps:**

1. Review the terminal output and scrollback of every step above for any long hexadecimal string.
2. `grep -rlE '[0-9a-f]{96,}' . --exclude-dir=.venv --exclude-dir=.git --exclude-dir=aoc-data` (checks the project tree; prints nothing).
3. `grep -cE '[0-9a-f]{96,}' aoc-data/users.json` (the accounts file holds no token; prints `0`).
4. `git status --short` (nothing from `aoc-data/` or `local/`).
5. Shell history (the specification says a token is never kept in shell history): `grep -cE '[0-9a-f]{96,}' ~/.bash_history` (or your shell's history file, for example `~/.zsh_history`); prints `0`. This prints only a count, never the lines.

**Expected:** No token-like string in any output, in the project tree outside `aoc-data/`, in `aoc-data/users.json`, or in your shell history; the only file that ever holds tokens is `aoc-data/tokens.json` (it holds none after UAT-18 removed every user).

| Actual result | Outcome | Date | Tester | Evidence | Notes |
|---------------|---------|------|--------|----------|-------|
| Command 1 (`grep -rlE '[0-9a-f]{96,}' . --exclude-dir=.venv --exclude-dir=.git --exclude-dir=aoc-data`) printed nothing. Command 2 (`aoc-data/users.json`) printed `0`. `git status --short` showed only ` M docs/user-acceptance-testing.md` (the uncommitted record itself); nothing from `aoc-data/` or `local/`. The shell-history count printed `0`. The tester's review of the terminal output and scrollback of the whole run found no long hexadecimal string or token. | Pass | 2026-11-08 | David Rotthoff | Terminal output as described; the only token-like text seen during the run was the masked form `...cdef` for the made-up value in UAT-12. Code under test: `main` at `fe281dd`. | `aoc-data/tokens.json` holds no tokens at this point (every user was removed in UAT-09 and UAT-18), so the check of that file is satisfied trivially. Tokens were never typed into any command; they were only gathered with `refresh_token`. |

### UAT-20 CI evidence for the merged change

**Traces:** FR-019, SC-008, tasks T052

**Preconditions:** Feature 001 merged.

**Steps:**

1. `glab ci status` on the branch (or open the pipeline URL) and `glab mr view 5`.

**Expected:** The pipeline for the merged commit is green (lint and test) and the merge request is merged.

| Actual result | Outcome | Date | Tester | Evidence | Notes |
|---------------|---------|------|--------|----------|-------|
| Merge requests !5 (feature 001), !6 (docs), and !7 (snap-Firefox fix) are merged. Their pipelines succeeded (lint and test): pipeline 84 on `9fb198b` (!5, merged as `42510eb`), pipeline 86 on `2e2e685` (!6, merged as `c50db54`), pipeline 88 on `6a2f8cc` (!7, merged as `fe281dd`). | Pass | 2026-11-08 | assistant (via `/gl-ci status`, run by David Rotthoff) | `glab ci status` output for each pipeline and `glab mr view` showing state merged. | Evidence was observed by the assistant, not typed in by the tester; it is not an interactive test. Pipelines on the merge commits themselves were not inspected. |

### UAT-21 Google sign-in through the default plain window (Run 2)

**Traces:** US3-9, FR-011, FR-014, FR-021, issue #2

**Preconditions:** Branch `001-006-plain-browser-signin`; a registered user whose Advent of Code account signs in with Google (use `uat-a`, registered with `add_user(name='uat-a')`, or an existing user whose account you accept to replace).

**Steps:**

1. `PYTHONPATH=src uv run python -c "from framework.users import refresh_token; print(refresh_token(name='uat-a'))"`.
2. In the ordinary Firefox window that opens, sign in with **Google**; the window then closes by itself (if it does not within about 5 seconds, close it yourself).

**Expected:** The opening line says the window is not automated and any provider works; Google lets you sign in (no "This browser or app may not be secure"); the command prints the account (provider google) and no token; afterwards no folder named `aoc-firefox-*` remains under `~/snap/firefox/common/` and `/tmp`.

| Actual result | Outcome | Date | Tester | Evidence | Notes |
|---------------|---------|------|--------|----------|-------|
| Run from a terminal outside VS Code. Before-check: no `aoc-firefox-*` folder in `~/snap/firefox/common/` or `/tmp`. `uat-a` registered without a token. The opening line read `Opening an ordinary Firefox window for user 'uat-a' (this window is not automated). Sign in to Advent of Code with any provider, then close the window; waiting up to 300 seconds.` Signing in with Google succeeded (no "This browser or app may not be secure"). The command printed `AccountDetails(provider='google', account_name='David Rotthoff', account_id='1656784')` and no token. The Firefox window did not close by itself; the tester closed it after about 30 seconds. After-check: no `aoc-firefox-*` folder in either location. `list_users()` showed `uat-a` as google / David Rotthoff / 1656784. | Pass | 2026-11-08 | David Rotthoff | Terminal output as described. Code under test: branch `001-006-plain-browser-signin` at `e1d8519`. | Attempt 1 failed on `8888abb`: the profile was placed in `/tmp`, which the snap Firefox cannot use, so Firefox exited at once and the tool reported a closed browser; fixed in `fdddf2e` (launcher-script detection) and `e1d8519` (immediate exit reported as a start failure). The window did not close by itself because the tool could not see the cookie: probes run by the tester showed that Firefox keeps `cookies.sqlite` locked while it runs, so the cookie was readable only after the window was closed (SIGTERM to the started process does close the snap Firefox). Fix on the branch: the cookie is read from a private snapshot copy of the cookie files and the tool closes the window itself; re-test with UAT-27. Three empty leftover profile folders seen before attempt 2 came from the assistant's own test runs, not from the tester's attempts. |

### UAT-22 Closing the plain window before signing in (Run 2)

**Traces:** US3-10, FR-016

**Steps:** Run the command from UAT-21; close the window without signing in.

**Expected:** A browser-closed error without any Google hint; nothing is stored; the user is unchanged; no `aoc-firefox-*` folder remains.

| Actual result | Outcome | Date | Tester | Evidence | Notes |
|---------------|---------|------|--------|----------|-------|
| Not run in Run 2; its intent is carried by UAT-54 (window closed early) and UAT-58 check 6 in Run 5. | Superseded by Run 5 | 2026-11-25 | David Rotthoff | See Run 5. | The owner folded these cases into Run 5; this is not a Pass. |

### UAT-23 The temporary profile is removed and nothing is left running (Run 2)

**Traces:** US3-11, FR-016, FR-021

**Steps:** After UAT-21, run `ls -d "$HOME"/snap/firefox/common/aoc-firefox-* /tmp/aoc-firefox-* 2>&1` and `pgrep -af 'aoc-firefox-'`. Also confirm your own Firefox window (used for GitLab) is still open and unchanged.

**Expected:** No profile folder and no Firefox started by the tool remain; your own Firefox is untouched. If the tool printed a "kept" message instead (Firefox did not close within about 60 seconds), the path it printed was owner-only (mode 700) and you removed it after closing the window.

| Actual result | Outcome | Date | Tester | Evidence | Notes |
|---------------|---------|------|--------|----------|-------|
| Not run in Run 2; its intent is carried by UAT-54 and UAT-58 check 6 (no leftover profile or process; the owner's own Firefox untouched) in Run 5. | Superseded by Run 5 | 2026-11-25 | David Rotthoff | See Run 5. | The owner folded these cases into Run 5; this is not a Pass. |

### UAT-24 GitHub or Reddit also work in the plain window (Run 2)

**Traces:** US3-9, FR-011

**Steps:** Run the UAT-21 command for the user holding a GitHub or Reddit account (add `allow_owner_change=True` only if you intend to change that user's account), signing in with that provider.

**Expected:** Same behaviour as UAT-21 with the other provider; the same-account rule still applies.

| Actual result | Outcome | Date | Tester | Evidence | Notes |
|---------------|---------|------|--------|----------|-------|
| Not run in Run 2; its intent is carried by UAT-50, UAT-51 and UAT-52 (GitHub, Reddit and Google sign-ins) in Run 5. | Superseded by Run 5 | 2026-11-25 | David Rotthoff | See Run 5. | The owner folded these cases into Run 5; this is not a Pass. |

### UAT-25 No token in output, history, or project files (Run 2)

**Traces:** FR-007, SC-002

**Steps:** After UAT-21 to UAT-24: repeat the checks of UAT-19 (project-tree grep, `users.json`, shell history, terminal output).

**Expected:** No token-like string anywhere it should not be; the cookie value never appears in output.

| Actual result | Outcome | Date | Tester | Evidence | Notes |
|---------------|---------|------|--------|----------|-------|
| Not run in Run 2; its intent is carried by UAT-58 (no token anywhere) in Run 5. | Superseded by Run 5 | 2026-11-25 | David Rotthoff | See Run 5. | The owner folded these cases into Run 5; this is not a Pass. |

### UAT-26 Re-verification on the new default (Run 2)

**Traces:** FR-011, FR-013 to FR-016; cases UAT-02, 07, 08, 10, 11, 13, 14, 15, 16 of Run 1

**Steps:** Repeat those cases with the default plain window where the browser is involved (UAT-02, 07, 08, 10, 11, 13, 14). UAT-15 (no terminal or display) must still start no browser. For UAT-16 (start failure) use `partial(plain_firefox_factory, firefox=Path('/nonexistent/firefox'))`.

**Expected:** The documented outcome of each case still holds; messages name the plain window and carry no provider advice.

| Actual result | Outcome | Date | Tester | Evidence | Notes |
|---------------|---------|------|--------|----------|-------|
| Not run in Run 2; its intent is carried by UAT-50 to UAT-53 (the sign-in re-verification) in Run 5. | Superseded by Run 5 | 2026-11-25 | David Rotthoff | See Run 5. | The owner folded these cases into Run 5; this is not a Pass. |

### UAT-27 The window closes by itself after sign-in (Run 2)

**Traces:** US3-9, FR-016, FR-021, issue #2

**Preconditions:** The fix commit for the snapshot reader is on the branch; `uat-a` is registered.

**Steps:**

1. Before-check: `ls -d "$HOME"/snap/firefox/common/aoc-* /tmp/aoc-* 2>&1` shows nothing.
2. Run the UAT-21 command; sign in with Google and do **not** close the window.
3. Note how many seconds pass between finishing the sign-in and the line `Signed in; closing the window.`, whether the window closes by itself, and what the command prints.
4. After-check: the same `ls` shows nothing.

**Expected:** The line `Signed in; closing the window.` appears, the window closes by itself within a few seconds, the account line is printed (no token), and the "Close the Firefox window to finish" line does not appear; no profile or snapshot folder remains; your own Firefox is untouched.

| Actual result | Outcome | Date | Tester | Evidence | Notes |
|---------------|---------|------|--------|----------|-------|
| Before-check: no `aoc-*` folder in `~/snap/firefox/common/` or `/tmp`. The command printed the opening line, then `Signed in; closing the window.`, then the account line (provider google; no token). The "Close the Firefox window to finish" line did not appear. The tester signed in with Google and left the window open; it closed by itself within about 5 seconds of the sign-in finishing. After-check: no `aoc-*` folder in either location. | Pass | 2026-11-08 | David Rotthoff | Terminal output as described, run from a terminal outside VS Code. Code under test: branch `001-006-plain-browser-signin` at `a3cf883`. | At the time of this test the opening line still said "then close the window", which is no longer what the owner has to do; fixed afterwards in `6f0017f` (the line now says the window closes by itself once the owner is signed in). That wording change is not covered by this run. The "about 5 seconds" is the tester's estimate, not a timed measurement. |

### UAT-28 Smoke test after the Selenium removal (Run 2)

**Traces:** FR-011, FR-016, FR-021; constitution v1.4.0

**Preconditions:** The branch that removes Selenium is checked out and `uv sync` has been run; `uat-a` is registered.

**Steps:**

1. `uv run python -c "import selenium"` and note the result.
2. Leftover check: `ls -d "$HOME"/snap/firefox/common/aoc-* /tmp/aoc-* 2>&1` shows nothing.
3. Run the UAT-21 command; sign in with Google and leave the window open.
4. Leftover check again.

**Expected:** Step 1 fails with `ModuleNotFoundError: No module named 'selenium'`. In step 3 the opening line says the window is not automated and closes by itself, `Signed in; closing the window.` appears, the window closes by itself within a few seconds, and the account line (no token) is printed. Both leftover checks show nothing.

| Actual result | Outcome | Date | Tester | Evidence | Notes |
|---------------|---------|------|--------|----------|-------|
| `uv sync` reported nothing to change; `uv run python -c "import selenium"` failed with `ModuleNotFoundError: No module named 'selenium'`. The first leftover check printed no `aoc-*` folder in `/tmp`; in the snap folder it was not valid (the tester's shell did not expand `~`). The command printed the opening line ("... not automated ... the window closes by itself once you are signed in. Waiting up to 300 seconds."), then `Signed in; closing the window.`, then the account line (provider google; no token). The tester reports the window closed by itself. The second leftover check, repeated with `"$HOME"` after the run, found no `aoc-*` folder in `~/snap/firefox/common/` or `/tmp`. | Pass | 2026-11-08 | David Rotthoff | Terminal output as described. Code under test: branch `001-007-remove-selenium` at `ebdcf90`. | The snap-folder check before the run was not valid because `~` was not expanded; the repeated check after the run was, and the run's own cleanup is what matters. The commands in this record now use `"$HOME"`. The time the window took to close was not measured. |

### Run 3: page caching (feature 002)

These cases cover `specs/002-page-caching`. They are added **not run**; the record is updated only from outcomes the owner reports. The expected location in UAT-04 is the feature-001 layout (`<account id>/2015_01_input.txt`) and stays as recorded history; since feature 002 the same file is `<account id>/2015/2015_01_input.txt`. Replace `<account id of A>` and `<account id of B>` with the folder names you see, and Y/D with your own year and day.

### UAT-29 Layout by year on a real account (Run 3)

**Traces:** US1-1, US1-2, US1-3, FR-001, SC-001

**Preconditions:** UAT-02 passed (`uat-a` registered and signed in); the branch under test is checked out and `uv sync` done.

**Steps:**

1. `PYTHONPATH=src uv run python -c "from framework.users import get_user; u = get_user(name='uat-a'); print([len(u.puzzle(year=y, day=d).input_data) for y, d in [(2015, 1), (2015, 2), (2016, 1)]])"` (prints only lengths).
2. `find aoc-data -maxdepth 3 | sort` (names only; do not paste file contents anywhere).
3. `ls aoc-data/<account id of A>` (use the folder name from step 2).

**Expected:** Three numbers are printed. The account folder contains only year folders (`2015`, `2016`) and, from the old run, possibly flat feature-001 files (see UAT-30); `2015` holds `2015_01_input.txt` and `2015_02_input.txt`, `2016` holds `2016_01_input.txt`; no year folder holds a file of another year.

| Actual result | Outcome | Date | Tester | Evidence | Notes |
|---------------|---------|------|--------|----------|-------|
| The command printed three lengths: 7000, 8116 and 556. `find aoc-data -maxdepth 3` showed the account folder holding only `2015` and `2016`; `2015` held `2015_01_input.txt` and `2015_02_input.txt`, `2016` held `2016_01_input.txt`; no file sat directly in the account folder and no year folder held another year's file. | Pass | 2026-11-15 | David Rotthoff | Terminal output as described (names and lengths only). | The lengths match the Run 1 record for 2015 day 1 (7000). No `prose/` or `examples/` folder existed yet, as expected, because an input fetch does not request the puzzle page. |

### UAT-30 Old flat files are ignored (Run 3)

**Traces:** US1-5, FR-014

**Preconditions:** UAT-29 done. The flat file `aoc-data/<account id of A>/2015_01_input.txt` from Run 1 (UAT-04) still exists; if it was deleted, create a made-up one with `printf 'made-up' > aoc-data/<account id of A>/2015_01_input.txt`.

**Steps:**

1. Note the flat file's size and time: `stat -c '%s %y' aoc-data/<account id of A>/2015_01_input.txt`.
2. Repeat the UAT-29 step 1 command.
3. Run the `stat` command of step 1 again and `ls aoc-data/<account id of A>/2015`.

**Expected:** The flat file's size and time are identical before and after (not read, moved, or deleted); `2015/2015_01_input.txt` is the real input (its size differs from a made-up flat file) and was not taken from the flat file.

| Actual result | Outcome | Date | Tester | Evidence | Notes |
|---------------|---------|------|--------|----------|-------|
| Run against `uat-b` (see Notes). The flat file `2015_01_input.txt` stayed byte-for-byte as it was: size 7000 and time `2026-11-08 09:16:24` before and after. Fetching 2015 day 1 printed 7000 and created `2015/2015_01_input.txt` in the year folder, beside the untouched flat file. | Pass | 2026-11-15 | David Rotthoff | Terminal output as described (size, time, names). | `uat-a`'s flat file from Run 1 was gone after the Run 1 purge, so the case ran against `uat-b`'s real flat file from Run 1 instead of a made-up one. The rule under test is the same. Content equality of the two files was not compared; the new file is a fresh fetch. |

### UAT-31 A second account sees nothing of the first (Run 3)

**Traces:** US2-1, US2-2, US2-3, FR-008, SC-002

**Preconditions:** UAT-06 passed (`uat-b` signed in with a different account than A); UAT-29 done.

**Steps:**

1. `PYTHONPATH=src uv run python -c "from framework.users import get_user; p = get_user(name='uat-b').puzzle(year=2015, day=1); print(len(p.input_data), len(p.title), len(p.examples))"`.
2. `find aoc-data -maxdepth 3 -newer aoc-data/users.json | sort` and `ls aoc-data/<account id of B>/2015` (names only).

**Expected:** Numbers are printed. B's folder `<account id of B>/2015` holds B's own `2015_01_input.txt` and nothing else that comes from A; the shared `prose/2015` and `examples/2015` folders exist. B's input differs from A's (their sizes may differ; never compare by pasting).

| Actual result | Outcome | Date | Tester | Evidence | Notes |
|---------------|---------|------|--------|----------|-------|
| `uat-b` asked for 2015 day 1 and printed `7000 14 9` (input length, title length, number of examples). `uat-b`'s `2015` folder held only its own input; `uat-a`'s `2015` folder was unchanged (two inputs). `cmp` printed `different`. `aoc-data/examples/2015/2015_01_examples.json` and `aoc-data/prose/2015/2015_01_prose.0.html` now existed as shared items. | Pass | 2026-11-15 | David Rotthoff | Terminal output as described (names, lengths, one word from `cmp`). | `uat-b` was still in the initial state for this puzzle, so the shared initial page was published from its page and no solved page or answer files were written. The case's caveat that `prose/2015` might not appear therefore did not apply. |

### UAT-32 The shared initial page holds the puzzle text and no display name (Run 3)

**Traces:** US3-6, US3-8, FR-004, FR-021

**Preconditions:** UAT-29 done.

**Steps:**

1. `ls aoc-data/prose/2015` (names only).
2. Open `aoc-data/prose/2015/2015_01_prose.0.html` yourself (editor or browser) and look at the first lines and the whole page. Do not paste or share it.

**Expected:** The file is a complete page that shows the puzzle text and nothing else: no page header, no menu, no account name or star count, no input link or form, and no "Your puzzle answer was" line; the browser shows it without errors.

| Actual result | Outcome | Date | Tester | Evidence | Notes |
|---------------|---------|------|--------|----------|-------|
| Both `grep` counts were 0 (the account name and the page furniture and answer lines). The file was mode 600 and 1974 bytes. The tester opened it and saw the puzzle text and nothing else, displayed without errors. | Pass | 2026-11-15 | David Rotthoff | Terminal output as described; the visual check was done by the tester and nothing was pasted. | Caveat from the tester: the cleaned page has no link or form for submitting an answer, so it cannot be used to submit one. This is by design (FR-004 removes the page's forms and links); the question of keeping a link back to the live puzzle page is recorded in the to-do list under TODO-010. |

### UAT-33 The shared example file holds example data only (Run 3)

**Traces:** US3-3, FR-006, SC-004, SC-005

**Preconditions:** UAT-31 done (examples requested).

**Steps:**

1. `PYTHONPATH=src uv run python -c "import json; d = json.load(open('aoc-data/examples/2015/2015_01_examples.json')); print(sorted(d), {k: [sorted(e) for e in v] for k, v in d['parts'].items()})"` (prints key names only).
2. `grep -rIlE '[0-9a-f]{96,}' aoc-data/examples aoc-data/prose` (lists files containing a token-like string).

**Expected:** Step 1 prints `['parts', 'version']` and, for each part present, only entries with the keys `['answer', 'input_data']` (and no `extra`). Step 2 prints nothing.

| Actual result | Outcome | Date | Tester | Evidence | Notes |
|---------------|---------|------|--------|----------|-------|
| The key-name command printed `['parts', 'version']` and part `a` with 9 entries, each with only the keys `answer` and `input_data` (no `extra`). The token-like-string search printed nothing. Modes: `examples` 700, `examples/2015` 700, the file 600. | Pass | 2026-11-15 | David Rotthoff | Terminal output as described (key names, counts, modes). | The values were never printed or pasted. |

### UAT-34 Part-two examples appear after solving part one (Run 3)

**Traces:** US3-4, US3-7, FR-005, FR-007

**Preconditions:** UAT-33 done. Choose a puzzle you were going to solve anyway with A, where A has not solved part one; call its year and day Y and D. (Run 3 used 2025 day 1.)

**Steps:**

1. Create the part-one-only state: `PYTHONPATH=src uv run python -c "from framework.users import get_user; p = get_user(name='uat-a').puzzle(year=Y, day=D); print(len(p.examples))"`, then the Python command of UAT-33 for year Y and day D (should list only part `a`) and `ls aoc-data/prose/Y aoc-data/<account id of A>/Y`.
2. Solve part one of Y/D on the Advent of Code website with account A.
3. `PYTHONPATH=src uv run python -c "from framework.users import get_user; p = get_user(name='uat-a').puzzle(year=Y, day=D); p.input_data; p.answer_a; print(len(p.examples))"` (fill in Y and D; nothing but the count is printed).
4. Run the UAT-33 Python command again, `ls aoc-data/<account id of A>/Y`, and check that A's answer and input are not in the shared file: `python3 -c "import pathlib; t = pathlib.Path('aoc-data/examples/Y/Y_DD_examples.json').read_text(); a = [p.read_text().strip() for p in pathlib.Path('aoc-data/<account id of A>/Y').glob('Y_DD?_answer.txt')]; i = pathlib.Path('aoc-data/<account id of A>/Y/Y_DD_input.txt').read_text().strip(); print(len(a), any(x and x in t for x in a), i in t)"` (replace Y and DD).

**Expected:** After step 3 the shared example file for Y/D lists parts `a` and `b`; the part `a` entries are the same as in step 1 (compare the counts and the entry key names; do not paste values). Account B (not solved) still reads the same file.

| Actual result | Outcome | Date | Tester | Evidence | Notes |
|---------------|---------|------|--------|----------|-------|
| Run on 2025 day 1 with `uat-a`. Before solving: 1 example, shared file holding part `a` only (1 entry, keys `answer` and `input_data`), the shared page in `prose/2025`, and `uat-a`'s `2025` folder empty. After solving part one on the website and running the command: the shared file listed parts `a` (1 entry) and `b` (1 entry), `examples` returned 1; `uat-a`'s `2025` folder held `2025_01_input.txt`, `2025_01_prose.1.html` and `2025_01a_answer.txt`; the check printed `1 False False` (the account's answer and input do not appear in the shared file). | Pass | 2026-11-15 | David Rotthoff | Terminal output as described (counts, key names, file names, True/False). | The step list above is reworded to what was run: the input was fetched too, and the answer and input check was added. A first attempt on 2015 day 1 was dropped because both parts were already solved there. "Part one unchanged" is evidenced by the entry count and key names, not values (the automated tests compare the stored entries exactly). |

### UAT-35 Explicit refresh (Run 3)

**Traces:** US4-3, FR-010

**Preconditions:** UAT-34 done.

**Steps:**

1. `PYTHONPATH=src uv run python -c "from framework.users import get_user; p = get_user(name='uat-a').puzzle(year=Y, day=D); print(len(p.refresh_examples()))"` (use the Y and D of UAT-34).
2. `PYTHONPATH=src uv run python -c "from framework.users import get_user; get_user(name='uat-a').puzzle(year=Y, day=D).refresh_initial_page()"` (A has solved part one of Y/D).
3. With a puzzle that `uat-b` has not solved (2015 day 25 below; use your own): `PYTHONPATH=src uv run python -c "from framework.users import get_user; get_user(name='uat-b').puzzle(year=2015, day=25).refresh_initial_page()"`, then `stat -c '%y' aoc-data/prose/2015/2015_25_prose.0.html`.

**Expected:** Step 1 prints the number of examples without error. Step 2 fails with `InitialPageUnavailableError` saying the account already solved part one and that the shared page was not changed. Step 3 succeeds for an unsolved puzzle and the shared page's modification time moves to now; no other shared file changed.

| Actual result | Outcome | Date | Tester | Evidence | Notes |
|---------------|---------|------|--------|----------|-------|
| `refresh_examples()` for `uat-a` on 2025 day 1 printed 1; the examples file's time did not change (identical extraction, no rewrite) and neither did the 2025 shared page. `refresh_initial_page()` for `uat-a` was refused with `InitialPageUnavailableError` (the account already solved part one; the shared page was not changed). `refresh_initial_page()` for `uat-b` on 2015 day 1 printed nothing and the shared page's time moved from 10:29 to 11:03; it stayed mode 600 and 1974 bytes. `uat-a`'s `2025` folder and `uat-b`'s `2015` folder held no staging file. | Pass | 2026-11-15 | David Rotthoff | Terminal output as described (times, sizes, modes, the error class and message). | The refresh of the initial page ran for `uat-b` on 2015 day 1, which was in the initial state (shown in UAT-31), instead of the 2015 day 25 example in the steps. The pasted final `ls` had a typo in one path; the listings it printed were the intended ones. |

### UAT-36 Purging removes only the named account's folders (Run 3)

**Traces:** US4-1, US4-2, FR-019

**Preconditions:** UAT-31 done: `uat-a` and `uat-b` both have cached data.

**Steps:**

1. `find aoc-data -maxdepth 1 | sort` and note both account folder names.
2. `PYTHONPATH=src uv run python -c "from framework.users import remove_user; remove_user(name='uat-b', purge_data=True)"`.
3. `find aoc-data -maxdepth 2 | sort` (names only).

**Expected:** B's account folder (all its year folders) is gone; A's folder, `aoc-data/prose`, `aoc-data/examples`, `tokens.json`, and `users.json` remain.

| Actual result | Outcome | Date | Tester | Evidence | Notes |
|---------------|---------|------|--------|----------|-------|
| `uat-b` was removed with its data. The account folder of B disappeared, including its `2015` folder and the old flat input. The account folder of A, `prose/`, `examples/`, `tokens.json`, `users.json` and `.tokens.lock` remained. The user list showed only `uat-a`. | Pass | 2026-11-15 | David Rotthoff | `find aoc-data -maxdepth 2` before and after, and the printed user list. | `uat-b` is no longer registered after this case (it must be added and signed in again if needed). |

### UAT-37 Modes, leftovers, and tokens (Run 3)

**Traces:** FR-015, FR-016, FR-018, SC-005

**Preconditions:** UAT-29 to UAT-36 done.

**Steps:**

1. `find aoc-data -type d -printf '%m %p\n' | sort | awk '$1 != 700'` (lists folders that are not 700).
2. `find aoc-data -type f -printf '%m %p\n' | sort | awk '$1 != 600'` (lists files that are not 600).
3. `find aoc-data -name '.*.tmp'` (temporary files).
4. `grep -rIlE '[0-9a-f]{96,}' aoc-data --exclude=tokens.json` (token-like strings outside the token store).
5. `git status --short` (nothing from `aoc-data/` is listed).

**Expected:** Steps 1 to 4 print nothing; step 5 lists no `aoc-data/` path.

| Actual result | Outcome | Date | Tester | Evidence | Notes |
|---------------|---------|------|--------|----------|-------|
| **First attempt (before the fix):** steps 2 to 4 printed nothing: every file is mode 600, there are no leftover temporary files, and no token-like string exists outside `tokens.json`. Step 1 printed `775` for the account folder `aoc-data/<account id of A>`: the folder is group- and world-readable instead of owner-only (700). Step 5 listed only the tester's own untracked solution file (`src/aoc/y2025/day_01_manual.py`), no `aoc-data/` path. | Fail | 2026-11-15 | David Rotthoff | Terminal output as described (modes and names). | Issue #4. Cause: `CachedPuzzle` creates the year folder with `ensure_private_dir`, which sets 700 only on the leaf, so the account folder gets the default umask mode (reproduced in a temp folder with umask 002). Violates FR-015. The files (600) and year folders (700) are correct. To be fixed on its own branch and this case re-run afterwards. |
| **Re-run after the fix (issue #4, merge request !15, `eaa571f`):** all five commands printed nothing: no folder that is not mode 700, no file that is not mode 600, no temporary file, no token-like string outside `tokens.json`, and no `aoc-data/` path in `git status --short`. | Pass | 2026-11-15 | David Rotthoff | Terminal output as described: none of the five commands printed anything. | The existing account folder was tightened by hand with `chmod 700` before the re-run, so the re-run shows a clean final state; it does not show the code tightening it (the new unit tests cover tightening an existing folder and creating a new one under a permissive umask). The first paste of the first command had a typo (a missing `f`), which was a copy and paste error; the check itself was run correctly. |

### Run 4: site interaction (feature 003)

These cases cover `specs/003-site-interaction`. They are added **not run**; the record is updated only from outcomes the owner reports. They complete task T054 of `specs/003-site-interaction/tasks.md`. Cases UAT-42 and UAT-43 are optional because they cost a real wait and submit deliberately wrong values for a puzzle part you have not solved. UAT-44 and UAT-45 move the real `config.json` aside and put it back.

**Commands are for PowerShell 7 (`pwsh`) on Linux**, run from the project root. Python snippets are single-quoted here-strings piped into `uv run python -`, so no quoting needs care: paste the whole block, and keep the closing `'@` at the start of its line. Cases UAT-01 to UAT-37 keep their original Bash commands (history). `$env:PYTHONPATH` stays set for the whole PowerShell session; reset it at the end with `Remove-Item Env:PYTHONPATH`. File modes are shown with `[Convert]::ToString([int](Get-Item <path>).UnixFileMode, 8)` (for example `600`).

**Safety for this run:** no command below prints a token or an answer. Answers are read from files inside the script and never printed; only counts, kinds, modes, sizes, and timings are shown. Do not type a real answer anywhere. The wrong values used in UAT-42 and UAT-43 are made-up marker texts.

**Logging setup (needed by UAT-42, UAT-43, and UAT-46).** Create the helper once (it is in the gitignored `local/` folder):

```powershell
New-Item -ItemType Directory -Force local | Out-Null
@'
import logging

root = logging.getLogger()
root.setLevel(logging.DEBUG)
root.addHandler(logging.FileHandler("local/uat-debug.log"))  # everything, at DEBUG
console = logging.StreamHandler()
console.setLevel(logging.INFO)  # the terminal shows INFO and above
root.addHandler(console)
'@ | Set-Content -Path local/uat_logging.py
Remove-Item -Force -ErrorAction SilentlyContinue local/uat-debug.log
```

The cases that use it set `$env:PYTHONPATH = "src:local"` and start their Python code with `import uat_logging`.

### UAT-38 Identification of a real request (Run 4)

**Traces:** US1-1, FR-001, FR-002, SC-001

**Preconditions:** `uat-a` registered and signed in; the branch under test is checked out and `uv sync` done.

**Steps:**

1. One real request to the account page, then print the header:

```powershell
$env:PYTHONPATH = "src"
@'
from framework.users import check_token
from aocd.utils import http

check_token(name="uat-a")
print(http.pool_manager.headers["User-Agent"])
'@ | uv run python -
```

**Expected:** One line: `advent-of-code/0.1.0 (drotthoff@gmail.com)`. It holds the project name, the version, and the address in parentheses, and no web address, user name, or token.

| Actual result | Outcome | Date | Tester | Evidence | Notes |
|---------------|---------|------|--------|----------|-------|
| The command printed one line: `advent-of-code/0.1.0 (drotthoff@gmail.com)`. | Pass | 2026-11-15 | David Rotthoff | Terminal output as described (the header only). |  |

### UAT-39 Real requests are spaced by the gap (Run 4)

**Traces:** US1-2, US1-3, US1-5, FR-003, SC-002

**Preconditions:** `uat-a` and `uat-b` registered and signed in (UAT-36 removed `uat-b`; add it and sign in again if needed). Choose three days of 2015 whose inputs neither account has fetched yet (check with `Get-ChildItem aoc-data/<account id>/2015`); the example uses days 3, 4, and 5. The gap is the default 2 seconds.

**Steps:**

1. Fetch the inputs for both accounts, noting when each request starts:

```powershell
$env:PYTHONPATH = "src"
@'
import time

from aocd.utils import http

from framework.users import get_user

marks = []
original = http.pool_manager.request


def timed(*args, **kwargs):
    marks.append(time.monotonic())
    return original(*args, **kwargs)


http.pool_manager.request = timed
for name in ("uat-a", "uat-b"):
    user = get_user(name=name)
    for day in (3, 4, 5):
        user.puzzle(year=2015, day=day).input_data
gaps = [later - earlier for earlier, later in zip(marks, marks[1:])]
print(len(marks), round(min(gaps), 2))
'@ | uv run python -
```

**Expected:** `6` and a number of at least `2.0` (the shortest time between the starts of two consecutive requests). The first request was not delayed (the run starts at once; nothing waits before it).

| Actual result | Outcome | Date | Tester | Evidence | Notes |
|---------------|---------|------|--------|----------|-------|
| The program printed `6 2.0`: six real requests (three 2015 inputs for each of `uat-a` and `uat-b`), and the shortest time between the starts of two consecutive requests was 2.0 seconds (rounded to two decimals). | Pass | 2026-11-15 | David Rotthoff | Terminal output as described. The pre-check for days 3, 4 and 5 printed nothing for either account. | `uat-b` had been removed in UAT-36 and was registered again and signed in with Reddit before this case (that sign-in output was not reported). That the first request was not delayed is not shown by the output and the tester did not report it, so only the spacing is recorded. |

### UAT-40 A locked puzzle makes no request (Run 4)

**Traces:** US4-1, FR-005, FR-006, SC-003

**Preconditions:** `uat-a` registered and signed in. A puzzle of year 2099 never opens.

**Steps:**

1. Ask for the input of a puzzle that has not opened, and count the requests made:

```powershell
$env:PYTHONPATH = "src"
@'
from aocd.utils import http

from framework.users import get_user

puzzle = get_user(name="uat-a").puzzle(year=2099, day=1)
before = sum(http.req_count.values())
try:
    puzzle.input_data
except Exception as error:
    print(type(error).__name__, error)
print("requests:", sum(http.req_count.values()) - before, puzzle.is_unlocked())
'@ | uv run python -
```

**Expected:** `PuzzleNotUnlockedError` and a message that names `2099 day 01` and says how long is left (days, hours, minutes, seconds), then `requests: 0 False`. Building the puzzle object creates an empty folder `aoc-data/<account id>/2099` (no request is involved); it is harmless and can be deleted.

| Actual result | Outcome | Date | Tester | Evidence | Notes |
|---------------|---------|------|--------|----------|-------|
| The command printed `PuzzleNotUnlockedError Puzzle 2099 day 01 has not opened yet; it opens in 26678 d 06 h 40 min 14 s (midnight New York time). No request was made; try again after that.` and then `requests: 0 False`. The empty folder `2099` was created in the account folder, as the case says. | Pass | 2026-11-15 | David Rotthoff | Terminal output as described; the folder was seen by the tester. | The empty `2099` folder is harmless and can be deleted. |

### UAT-41 A known answer is not sent again and no browser opens (Run 4)

**Traces:** US2-5, US2-6, US2-7, FR-007, FR-009

**Preconditions:** `uat-a` has solved part one of 2025 day 1 with this workspace or aocd (UAT-34), so its answer file exists. Never print the answer.

**Steps:**

1. Submit the recorded answer, and a value that cannot be right, and count the requests (the answer is read from its file inside the script and never printed):

```powershell
$env:PYTHONPATH = "src"
@'
from aocd.utils import http

from framework.users import get_user

puzzle = get_user(name="uat-a").puzzle(year=2025, day=1)
known = puzzle.answer_a_path.read_text(encoding="utf-8").strip()
before = sum(http.req_count.values())
same = puzzle.submit_answer(part="a", value=known)
other = puzzle.submit_answer(part="a", value=known + "0")
print(same.kind.name, other.kind.name, sum(http.req_count.values()) - before)
'@ | uv run python -
```

2. Watch the screen while it runs.

**Expected:** `KNOWN_RIGHT KNOWN_WRONG 0` (no request was made for either call); no browser window opened; nothing else printed.

| Actual result | Outcome | Date | Tester | Evidence | Notes |
|---------------|---------|------|--------|----------|-------|
| The command printed `KNOWN_RIGHT KNOWN_WRONG 0`. Nothing else was printed and no browser window opened. | Pass | 2026-11-15 | David Rotthoff | Terminal output as described; the tester watched the screen. |  |

### UAT-42 (optional) A second try within a minute is waited out (Run 4)

**Traces:** US2-2, US3-1, US3-4, FR-010, FR-011, SC-006

**Preconditions:** The logging setup above is done. Choose a puzzle part of `uat-a` that is **not solved**; the example uses 2025 day 2, part `a` (use your own year and day). The default wait limit (120 seconds) is in force and `uat-a` has no own limit. Costs one wait of about a minute.

**Steps:**

1. Submit two made-up marker values within a minute, then count the recorded attempts:

```powershell
$env:PYTHONPATH = "src:local"
@'
import uat_logging  # noqa: F401  (must come first: it sets up the logging)
import json

from framework.users import get_user

puzzle = get_user(name="uat-a").puzzle(year=2025, day=2)
print(puzzle.submit_answer(part="a", value="uat-marker-1").kind.name)
print(puzzle.submit_answer(part="a", value="uat-marker-2").kind.name)
records = json.loads(puzzle.submit_results_path.read_text(encoding="utf-8"))
too_soon = sum(
    r["message"].startswith("You gave an answer too recently") for r in records
)
print(len(records), too_soon)
'@ | uv run python -
```

**Expected:** The first call prints a `WRONG...` kind. The second call logs a line such as `waiting 61 seconds before submitting 2025/02 part a again` (it names the puzzle and the part, not the value), pauses, then prints a `WRONG...` kind. The last line is `2 0`: two recorded attempts and none that is a "too recently" reply.

| Actual result | Outcome | Date | Tester | Evidence | Notes |
|---------------|---------|------|--------|----------|-------|
| Run with 2025 day 1 part `b` (part `a` is solved; part `b` was unsolved) and the markers `uat-marker-1` and `uat-marker-2`. The output was: `WRONG`; then a log line `waiting 59 seconds before submitting 2025/01 part b again` (it names the puzzle and part, not the value); then `WRONG`; then `2 0` (two recorded part `b` attempts, none a too-recently reply). | Pass | 2026-11-15 | David Rotthoff | Terminal output as described. | Differs from the written example (2025 day 2 part `a`) only in the chosen puzzle part; the script counts part `b` records only because that folder already held the part `a` record from UAT-34. The wait of 59 seconds is the site's 58 plus the one-second margin. |

### UAT-43 (optional) A lowered limit gives the error (Run 4)

**Traces:** US3-2, US3-5, US3-7, FR-011, FR-012, FR-025

**Preconditions:** UAT-42 done; run this within a minute of its second answer so the site still asks for a wait.

**Steps:**

1. Lower the limit, submit, and clear the limit again:

```powershell
$env:PYTHONPATH = "src:local"
@'
import uat_logging  # noqa: F401  (must come first: it sets up the logging)

from framework.site import SubmissionTooSoonError, clear_wait_limit, set_wait_limit
from framework.users import get_user

puzzle = get_user(name="uat-a").puzzle(year=2025, day=2)
set_wait_limit(name="uat-a", seconds=5)
try:
    puzzle.submit_answer(part="a", value="uat-marker-3")
except SubmissionTooSoonError as error:
    print("refused", error.remaining, error.limit)
finally:
    clear_wait_limit(name="uat-a")
'@ | uv run python -
```

2. Count how many records of `users.json` still hold a wait limit (valid before feature 004; the equivalent today is UAT-57):

```powershell
(Select-String -Path aoc-data/users.json -Pattern wait_limit | Measure-Object).Count
```

**Expected:** Step 1 prints `refused <seconds the site asked for> 5.0` without waiting. Step 2 prints `0` (the limit was cleared again; every other field of the record is untouched). If more than a minute had passed, the answer is simply judged and nothing is printed in step 1.

| Actual result | Outcome | Date | Tester | Evidence | Notes |
|---------------|---------|------|--------|----------|-------|
| Run as one program after three earlier attempts missed the site's wait window (each time the answer was simply judged, because more than the wait had passed between the two programs). Final run: the lowered limit was set first, then up to two marker answers were submitted; the output was `refused 220.0 5.0`, and the count of `wait_limit` entries in `users.json` afterwards was `0`. | Pass | 2026-11-15 | David Rotthoff | Terminal output as described. | The site asked for 220 seconds; the account's own limit of 5.0 was used, not the default 120; nothing waited; the limit was cleared again. An earlier combined attempt showed the default limit refusing at once: `The site asks for 185 seconds before the next answer, which does not fit in the wait limit of 120 seconds`. Observation: the site's wait grew with repeated wrong answers (185 s, then 220 s after several), so the default limit of 120 s can refuse them; it is raised with `set_default_wait_limit` or `set_wait_limit`. |

### UAT-44 `config.json` is created with the defaults, owner-only (Run 4)

**Traces:** US1-8, FR-004, FR-024

**Preconditions:** The branch under test is checked out. If `aoc-data/config.json` exists, it is moved aside and restored at the end.

**Steps:**

1. Move the file aside and check that it is gone:

```powershell
if (Test-Path aoc-data/config.json) { Move-Item aoc-data/config.json local/config.json.saved }
Test-Path aoc-data/config.json
```

2. Read the settings (this creates the file), then show its mode and content:

```powershell
$env:PYTHONPATH = "src"
@'
from framework.site import current_settings

print(current_settings())
'@ | uv run python -
[Convert]::ToString([int](Get-Item aoc-data/config.json).UnixFileMode, 8)
Get-Content aoc-data/config.json | ConvertFrom-Json | Format-List
```

3. Restore your own file:

```powershell
if (Test-Path local/config.json.saved) { Move-Item -Force local/config.json.saved aoc-data/config.json }
```

**Expected:** Step 1 prints `False`. Step 2 prints `SiteSettings(request_gap=2.0, default_wait_limit=120.0, contact_email='drotthoff@gmail.com')`, then `600`, then the three properties `contact_email : drotthoff@gmail.com`, `default_wait_limit : 120` and `request_gap : 2`, and nothing else.

| Actual result | Outcome | Date | Tester | Evidence | Notes |
|---------------|---------|------|--------|----------|-------|
| Step 1 printed `False`. Step 2 printed `SiteSettings(request_gap=2.0, default_wait_limit=120.0, contact_email='drotthoff@gmail.com')`, then `600`, then the three properties `contact_email : drotthoff@gmail.com`, `default_wait_limit : 120` and `request_gap : 2`. Step 3 restored the tester's file. | Pass | 2026-11-15 | David Rotthoff | Terminal output as described (names and numbers only). |  |

### UAT-45 A damaged `config.json` is left alone (Run 4)

**Traces:** US1-8, FR-004, FR-024, FR-025

**Preconditions:** UAT-44 done. The real file is saved aside and restored at the end.

**Steps:**

1. Save your file, damage it, and note its size and time:

```powershell
Copy-Item aoc-data/config.json local/config.json.saved
Set-Content -NoNewline -Path aoc-data/config.json -Value '{broken'
$file = Get-Item aoc-data/config.json
"before: $($file.Length) $($file.LastWriteTimeUtc.Ticks)"
```

2. Read the settings and try to change one:

```powershell
$env:PYTHONPATH = "src"
@'
import logging

logging.basicConfig(level=logging.WARNING)

from framework.site import current_settings, set_request_gap

print(current_settings())
try:
    set_request_gap(seconds=3)
except Exception as error:
    print(type(error).__name__)
'@ | uv run python -
```

3. Note the size and time again, then restore your file:

```powershell
$file = Get-Item aoc-data/config.json
"after: $($file.Length) $($file.LastWriteTimeUtc.Ticks)"
Move-Item -Force local/config.json.saved aoc-data/config.json
```

**Expected:** Step 2 prints one warning that names `config.json` and says it is damaged and the defaults are used (it does not show the file's content), then the defaults (`SiteSettings(request_gap=2.0, ...)`), then `SettingsFileDamagedError`. The `before:` and `after:` lines are identical: the file was neither repaired nor overwritten.

| Actual result | Outcome | Date | Tester | Evidence | Notes |
|---------------|---------|------|--------|----------|-------|
| Step 1 printed `before: 7 639303784350513677`. Step 2 printed the warning `the settings file config.json is damaged; using the defaults` (no content shown), the defaults line, and `SettingsFileDamagedError`. Step 3 printed `after: 7 639303784350513677`, identical to the first line; the file was restored. | Pass | 2026-11-15 | David Rotthoff | Terminal output as described. |  |

### UAT-46 No token and no submitted answer in the DEBUG log (Run 4)

> Valid before feature 004: step 2 reads the token from `aoc-data/tokens.json`, which is now `accounts.json` (never open it by hand; UAT-58 is the equivalent check).

**Traces:** US2-8, FR-013, SC-007

**Preconditions:** UAT-42 and UAT-43 were run with the logging setup, so `local/uat-debug.log` holds a DEBUG log of real submissions. If you skipped them, run UAT-41 with `import uat_logging` first (and `$env:PYTHONPATH = "src:local"`).

**Steps:**

1. Count the secrets in the log (the token is read inside the script and never printed; only counts are shown):

```powershell
@'
import json

token = json.load(open("aoc-data/tokens.json"))["uat-a"]
log = open("local/uat-debug.log", encoding="utf-8").read()
print(log.count(token), log.count("uat-marker"), len(log) > 0)
'@ | uv run python -
```

2. Remove the log:

```powershell
Remove-Item -Force local/uat-debug.log
```

**Expected:** `0 0 True`: the log is not empty, and neither the token nor any of the submitted marker values appears in it.

| Actual result | Outcome | Date | Tester | Evidence | Notes |
|---------------|---------|------|--------|----------|-------|
| The count script printed `0 0 True`: the DEBUG log of the real submissions of UAT-42 and UAT-43 (markers 1 to 9) was not empty, and neither the token nor any marker value appeared in it. | Pass | 2026-11-15 | David Rotthoff | Terminal output as described (counts only; the token was read inside the script). |  |

### UAT-47 Modes, leftovers, and tokens (Run 4)

> Valid before feature 004: it names `tokens.json`; UAT-58 is the equivalent today.

**Traces:** FR-017, FR-018, SC-007

**Preconditions:** UAT-38 to UAT-46 done (or the ones you chose to run).

**Steps:**

1. Run all six checks (each prints only paths, and only for a problem):

```powershell
function Mode($item) { [Convert]::ToString([int]$item.UnixFileMode, 8) }
# 1. folders that are not 700 (aoc-data itself included)
@(Get-Item aoc-data) + @(Get-ChildItem aoc-data -Recurse -Directory -Force) |
    Where-Object { (Mode $_) -ne '700' } | ForEach-Object { "$(Mode $_) $($_.FullName)" }
# 2. files that are not 600 (this includes aoc-data/config.json)
Get-ChildItem aoc-data -Recurse -File -Force |
    Where-Object { (Mode $_) -ne '600' } | ForEach-Object { "$(Mode $_) $($_.FullName)" }
# 3. leftover temporary files
Get-ChildItem aoc-data -Recurse -File -Force -Filter '.*.tmp' | ForEach-Object FullName
# 4. token-like text outside tokens.json
Get-ChildItem aoc-data -Recurse -File -Force | Where-Object Name -ne 'tokens.json' |
    Select-String -Pattern '[0-9a-f]{96,}' -List | ForEach-Object Path
# 5. nothing from aoc-data in git status
git status --short | Select-String 'aoc-data'
# 6. no temporary profile or snapshot left behind
Get-ChildItem "$HOME/snap/firefox/common/aoc-*", '/tmp/aoc-*' -Force -ErrorAction SilentlyContinue
```

**Expected:** Nothing is printed by any of the six checks.

| Actual result | Outcome | Date | Tester | Evidence | Notes |
|---------------|---------|------|--------|----------|-------|
| All six checks printed nothing: no folder that is not mode 700, no file that is not mode 600 (`config.json` included), no temporary file, no token-like text outside `tokens.json`, no `aoc-data/` path in `git status`, and no temporary profile or snapshot left behind. | Pass | 2026-11-15 | David Rotthoff | The checks printed nothing, as reported by the tester. | Run after the other cases, so it covered the log, the new records and the empty `2099` folder. |

### Run 5: account identity and sign-in (feature 004)

These cases cover `specs/004-account-identity`. They are added **not run**; the record is updated only from outcomes the owner reports. They complete task T045 of `specs/004-account-identity/tasks.md` (T046 to T049 follow the owner's run). They also carry the intent of the unrun Run 2 cases UAT-22 to UAT-26 (window closed early, profile removed, other providers, no token anywhere), which the owner decided to fold into this run (see the Run 2 rows).

**Commands are for Bash**, run from the project root, as chosen for this run (Runs 3 and 4 used PowerShell 7). Python snippets that need no terminal input are quoted here-documents, so paste the whole block as it is. The cases that sign in or prompt (UAT-50 to UAT-55) use `python -c "..."` instead: a here-document replaces standard input, and `sign_in()` and `enter_token()` refuse to run unless standard input is a terminal (`NotInteractiveError`, FR-012). Start every session with:

```bash
cd /home/mdrotthoff/Advent-of-Code/Advent-of-Code
export PYTHONPATH=src
```

**Safety for this run:** no command below prints a token. Snippets print local names, outcomes, booleans, counts, modes and the first 12 hex digits of a file fingerprint, never file contents. **Never `cat`, open or paste `aoc-data/accounts.json`** (it holds every token). The only time you handle a token is UAT-55, in a hidden prompt.

**Leftover check (used by the browser cases).** Before and after every case that opens a browser, run it; it must not list any folder, so "No such file or directory" lines are the good result:

```bash
ls -d "$HOME"/snap/firefox/common/aoc-* /tmp/aoc-* 2>&1
pgrep -af '[a]oc-firefox-'
```

**Setup (once, before UAT-48).** This run changes your real `aoc-data/` (it creates `accounts.json` and renames entries). Keep a copy of the old files so you can put everything back:

```bash
mkdir -p -m 700 local/uat5-backup
cp -p aoc-data/tokens.json aoc-data/users.json local/uat5-backup/
cp -p aoc-data/config.json local/uat5-backup/ 2>/dev/null
ls -l local/uat5-backup
```

Delete `local/uat5-backup/` when the run is signed off (it holds a copy of your tokens; it is gitignored and never committed). To go back before the run is finished: delete `aoc-data/accounts.json`; the next read migrates the untouched old files again.

### UAT-48 The first read migrates the two old files and keeps them untouched (Run 5)

**Traces:** US2-9, FR-026, SC-008

**Preconditions:** Setup done. `aoc-data/tokens.json` and `aoc-data/users.json` exist from the earlier runs (`uat-a` and `uat-b`), and `aoc-data/accounts.json` does not exist yet.

**Steps:**

1. Fingerprint the old files (first 12 hex digits only) and check that the new file is absent:

```bash
sha256sum aoc-data/tokens.json aoc-data/users.json | cut -c1-12,65-
test -e aoc-data/accounts.json; echo $?
```

2. List the accounts (this first read creates `accounts.json`):

```bash
uv run python - <<'PY'
from framework.users import list_users

for user in list_users():
    print(user.name, user.needs_sign_in, user.matches_account)
PY
```

3. Check the new file's mode and that the old files are unchanged:

```bash
stat -c '%a %n' aoc-data aoc-data/accounts.json
sha256sum aoc-data/tokens.json aoc-data/users.json | cut -c1-12,65-
```

**Expected:** Step 1 prints two fingerprint lines and `1` (the new file is absent). Step 2 prints one line per entry: an entry that was verified earlier prints `<name> False False` (verified, but its hand-chosen name does not match its account), for example `uat-a False False` and `uat-b False False`; an entry that was never verified would print `True False`. Step 3 prints `700 aoc-data` and `600 aoc-data/accounts.json`, then the same two fingerprint lines as step 1.

| Actual result | Outcome | Date | Tester | Evidence | Notes |
|---------------|---------|------|--------|----------|-------|
| Step 1: fingerprints `fb2671c83c83` (tokens.json) and `1bc6574e048a` (users.json), then `1` (new file absent). Step 2: `uat-a False False`, `uat-b False False`. Step 3: `700 aoc-data`, `600 aoc-data/accounts.json`, the same two fingerprints. | Pass | 2026-11-25 | David Rotthoff | Terminal output as described. | Code under test: `004-000-account-identity` at `a28c4d9`. The old files were backed up first (`local/uat5-backup/`). |

### UAT-49 `align_user_name` brings `uat-a` and `uat-b` to their derived names (Run 5)

**Traces:** US2-1, US2-2, FR-017, FR-018, SC-005

**Preconditions:** UAT-48 done. Cached data exists under the two account folders from the earlier runs.

**Steps:**

1. Print the two account ids and fingerprint each account folder (a hash of the hashes of its files; no file content is shown):

```bash
uv run python - <<'PY'
from framework.users import list_users

for user in list_users():
    print(user.name, user.account.account_id if user.account else "-")
PY
fp() { find "aoc-data/$1" -type f | sort | xargs -r sha256sum | sha256sum | cut -c1-12; }
fp ID_OF_UAT_A; fp ID_OF_UAT_B
```

(replace `ID_OF_UAT_A` and `ID_OF_UAT_B` with the ids printed by the first command).

2. Align both names, then list again:

```bash
uv run python - <<'PY'
from framework.users import align_user_name, list_users

for old in ("uat-a", "uat-b"):
    print(align_user_name(name=old))
for user in list_users():
    print(user.name, user.needs_sign_in, user.matches_account)
PY
```

3. Fingerprint the two folders again (same `fp` function and ids as in step 1).

**Expected:** Step 2 prints one `AlignResult(old='uat-a', new='<provider>-<account name>', changed=True)` line per name (with the earlier accounts: `new='google-david-rotthoff'` for `uat-a` and `new='reddit-drotthoff'` for `uat-b`; the names follow the real accounts), then each renamed entry with `False True`. Step 3 prints the same two fingerprints as step 1 (the cached data did not move or change). A second `align_user_name` for a name that already matches prints `changed=False`.

| Actual result | Outcome | Date | Tester | Evidence | Notes |
|---------------|---------|------|--------|----------|-------|
| Before: folder fingerprints `184fea803cb6` (id 1656784) and `9ad37d44ca48` (id 5762008). `AlignResult(old='uat-a', new='google-david-rotthoff', changed=True)` and `AlignResult(old='uat-b', new='reddit-drotthoff', changed=True)`; both listed `False True`. After: the same two fingerprints. A second align of `google-david-rotthoff` printed `changed=False`. | Pass | 2026-11-25 | David Rotthoff | Terminal output as described. | Account `uat-a` is a Google account (the document had assumed GitHub), so its derived name is `google-david-rotthoff`. |

### UAT-50 Signing in with GitHub creates the derived name (Run 5)

**Traces:** US1-1, FR-008, FR-009, SC-001

**Preconditions:** UAT-49 done. You hold a GitHub account that is not registered yet (account `uat-a` turned out to be the Google account). Interactive terminal in a graphical session; Firefox installed. Leftover check clean.

**Steps:**

1. Sign in with the GitHub account when the window opens (this creates a third entry):

```bash
uv run python -c "
from framework.users import sign_in

registration = sign_in()
print(registration.name, registration.outcome.name, registration.account.describe())
"
```

2. Run the leftover check and list the entries (`name needs_sign_in matches_account`; expect three lines, each `False True`).

**Expected:** The window opens at the login page with a fresh profile and closes by itself after you sign in; the program prints `github-mdrotthoff CREATED github/mdrotthoff` (the derived name of your GitHub account) and no token; you typed no name. The leftover check lists nothing, and the listing shows three entries, each `False True`.

| Actual result | Outcome | Date | Tester | Evidence | Notes |
|---------------|---------|------|--------|----------|-------|
| Leftover check clean before and after. `github-mdrotthoff CREATED github/mdrotthoff`; no token printed; the window closed by itself. Listing: `github-mdrotthoff`, `google-david-rotthoff`, `reddit-drotthoff`, each `False True`. | Pass | 2026-11-25 | David Rotthoff | Terminal output as described. | First attempt as a here-document stopped at `NotInteractiveError` before anything ran (standard input was not a terminal; nothing opened or changed); re-run with `python -c`. Run as a sign-in with a separate GitHub account, creating a third entry (no remove step). |

### UAT-51 Signing in with Reddit creates the derived name (Run 5)

**Traces:** US1-1, FR-009, SC-001

**Preconditions:** UAT-49 done (account B, the Reddit account, is registered as `reddit-drotthoff`). Leftover check clean.

**Steps:**

1. Remove the entry (cached data is kept) so that the sign-in has to create it, then sign in with the Reddit account. If the sign-in fails after the removal, run `sign_in()` again; nothing else is lost:

```bash
uv run python -c "
from framework.users import remove_user, sign_in

remove_user(name='reddit-drotthoff')
registration = sign_in()
print(registration.name, registration.outcome.name, registration.account.describe())
"
```

2. Run the leftover check.

**Expected:** Same as UAT-50 with the Reddit account: `reddit-drotthoff CREATED reddit/drotthoff`, no token, nothing left behind.

| Actual result | Outcome | Date | Tester | Evidence | Notes |
|---------------|---------|------|--------|----------|-------|
| `reddit-drotthoff CREATED reddit/drotthoff`; no token printed; the window closed by itself; leftover check clean. | Pass | 2026-11-25 | David Rotthoff | Terminal output as described. | The entry was removed first; the cached data under the account folder was kept. Reddit did not block the sign-in this time. |

### UAT-52 (optional) Signing in with Google creates a derived name made of words (Run 5)

**Traces:** US1-2, FR-003, SC-001

**Preconditions:** You hold an Advent of Code account that signs in with Google. Leftover check clean.

**Steps:**

1. Sign in with the Google account:

```bash
uv run python -c "
from framework.users import list_users, sign_in

registration = sign_in()
print(registration.name, registration.outcome.name, registration.account.describe())
print(len(list_users()))
"
```

2. Run the leftover check.

**Expected:** The name is `google-` followed by the words of your Google display name, lower case and joined by hyphens (for example `google-david-rotthoff`), the outcome is `CREATED` (or `TOKEN_REPLACED` if that account was registered before), the account line shows `google/<display name>`, and the count is one more than before for `CREATED`.

| Actual result | Outcome | Date | Tester | Evidence | Notes |
|---------------|---------|------|--------|----------|-------|
| `google-david-rotthoff TOKEN_REPLACED google/David Rotthoff`; count `3`; window closed by itself; leftover check clean. | Pass | 2026-11-25 | David Rotthoff | Terminal output as described. | Outcome `TOKEN_REPLACED` because the account was already registered (UAT-49). |

### UAT-53 Signing in again with the same account replaces the token under the same name (Run 5)

**Traces:** US1-3, FR-010, SC-004

**Preconditions:** UAT-50 done. Leftover check clean.

**Steps:**

1. Count the entries, sign in with the same GitHub account again, and count again:

```bash
uv run python -c "
from framework.users import list_users, sign_in

before = len(list_users())
registration = sign_in()
print(registration.name, registration.outcome.name, registration.account.describe())
print(before, len(list_users()))
"
```

**Expected:** `github-mdrotthoff TOKEN_REPLACED github/mdrotthoff`, then two equal numbers (`3 3` with the three entries of this run; no second entry was created).

| Actual result | Outcome | Date | Tester | Evidence | Notes |
|---------------|---------|------|--------|----------|-------|
| `github-mdrotthoff TOKEN_REPLACED github/mdrotthoff`, then `3 3`; leftover check clean. | Pass | 2026-11-25 | David Rotthoff | Terminal output as described. |  |

### UAT-54 Closing the window before signing in stores nothing (Run 5)

**Traces:** US1-6, FR-009, SC-002 (the intent of UAT-22 and UAT-23)

**Preconditions:** UAT-50 done. Your own Firefox window (for example this repository's GitLab page) is open. Leftover check clean.

**Steps:**

1. Fingerprint the accounts file (first 12 hex digits), run `sign_in()`, and **close the new window at once without signing in**:

```bash
sha256sum aoc-data/accounts.json | cut -c1-12
uv run python -c "
from framework.users import sign_in

try:
    sign_in()
except Exception as error:
    print(type(error).__name__)
    print(error)
"
sha256sum aoc-data/accounts.json | cut -c1-12
```

2. Run the leftover check and look at your own Firefox window.

**Expected:** The program prints `BrowserClosedError` and a message that says the browser was closed before sign-in finished, that nothing was stored, and names `sign_in()`; the two fingerprints are equal; the leftover check lists nothing and `pgrep` prints nothing; your own Firefox window is still open and unchanged.

| Actual result | Outcome | Date | Tester | Evidence | Notes |
|---------------|---------|------|--------|----------|-------|
| Accounts-file fingerprint `6405300cf3b4` before and after; `BrowserClosedError` with the message "The browser was closed before sign-in finished; nothing was stored. Run sign_in() or enter_token() again."; leftover check clean; the owner's own Firefox window stayed open. | Pass | 2026-11-25 | David Rotthoff | Terminal output as described. |  |

### UAT-55 Token entry from the hidden prompt (Run 5)

**Traces:** US3-1, US3-2, FR-013, FR-014

**Preconditions:** UAT-50 done. In your own Firefox, signed in to adventofcode.com, open the developer tools, Storage, Cookies, `adventofcode.com`, and be ready to copy the value of the `session` cookie. Run this in a real terminal (not in an editor's output panel). The token stays on your clipboard afterwards: copy something else when done.

**Steps:**

1. Start the entry and paste the cookie value at the prompt (nothing is shown as you paste), then press Enter:

```bash
uv run python -c "
from framework.users import enter_token

registration = enter_token()
print(registration.name, registration.outcome.name, registration.account.describe())
"
```

2. Run it again and press Enter without typing anything:

```bash
uv run python -c "
from framework.users import enter_token

try:
    enter_token()
except Exception as error:
    print(type(error).__name__)
    print(error)
"
```

**Expected:** Step 1 prints `<name> TOKEN_REPLACED <provider>/<account name>` for the registered account your Firefox is signed in as (in Run 5 the Google account: `google-david-rotthoff TOKEN_REPLACED google/David Rotthoff`) and nothing you pasted is echoed or printed. Step 2 prints `NoTokenEnteredError` and `No token was entered; nothing was stored.`

| Actual result | Outcome | Date | Tester | Evidence | Notes |
|---------------|---------|------|--------|----------|-------|
| Step 1: prompt `Advent of Code session token (hidden):`, nothing echoed; `google-david-rotthoff TOKEN_REPLACED google/David Rotthoff`. Step 2 (Enter only): `NoTokenEnteredError`, `No token was entered; nothing was stored.` | Pass | 2026-11-25 | David Rotthoff | Terminal output as described; no token appeared on screen. | The owner's Firefox is signed in as the Google account. The clipboard was cleared afterwards by the owner. |

### UAT-56 An entry that needs a sign-in is marked, cannot be aligned, and can be removed (Run 5)

**Traces:** US2-6, FR-017, FR-019, FR-021

**Preconditions:** None beyond the setup. No network is used and no real token is typed: the made-up value below is not a token.

**Steps:**

1. Create an unverified entry through the internal function, list it, try to align it, and remove it:

```bash
uv run python - <<'PY'
from framework.users import align_user_name, list_users, remove_user
from framework.users.errors import NeedsSignInError
from framework.users.registry import add_user

add_user(name="uat-x", token="made-up-not-a-real-token")
print([(u.name, u.needs_sign_in) for u in list_users() if u.name == "uat-x"])
try:
    align_user_name(name="uat-x")
except NeedsSignInError as error:
    print(type(error).__name__)
remove_user(name="uat-x")
print([u.name for u in list_users() if u.name == "uat-x"])
PY
```

**Expected:** `[('uat-x', True)]`, then `NeedsSignInError`, then `[]`.

| Actual result | Outcome | Date | Tester | Evidence | Notes |
|---------------|---------|------|--------|----------|-------|
| `[('uat-x', True)]`, `NeedsSignInError`, `[]`. | Pass | 2026-11-25 | David Rotthoff | Terminal output as described. |  |

### UAT-57 The wait-limit settings work from `accounts.json`, and a damaged file is left alone (Run 5)

**Traces:** FR-016, FR-020, FR-026 (the intent of UAT-43 step 2, UAT-44 and UAT-45 for the account file)

**Preconditions:** UAT-50 done (`github-mdrotthoff` exists). The setup backup exists.

**Steps:**

1. Set, read and clear the account's own wait limit:

```bash
uv run python - <<'PY'
from framework.site import clear_wait_limit, set_wait_limit, wait_limit_for

print(wait_limit_for(name="github-mdrotthoff"))
set_wait_limit(name="github-mdrotthoff", seconds=45)
print(wait_limit_for(name="github-mdrotthoff"))
clear_wait_limit(name="github-mdrotthoff")
print(wait_limit_for(name="github-mdrotthoff"))
PY
```

2. Save a copy of `accounts.json`, damage the file, read it, and put the copy back:

```bash
cp -p aoc-data/accounts.json local/uat5-backup/accounts.json.saved
sha256sum aoc-data/accounts.json | cut -c1-12
printf '{broken' > aoc-data/accounts.json
uv run python - <<'PY'
from framework.users import list_users
from framework.users.errors import DamagedTokenFileError

try:
    list_users()
except DamagedTokenFileError as error:
    print(type(error).__name__, "accounts.json" in str(error))
PY
cat aoc-data/accounts.json; echo
cp -p local/uat5-backup/accounts.json.saved aoc-data/accounts.json
sha256sum aoc-data/accounts.json | cut -c1-12
```

**Expected:** Step 1 prints your current limit (the default, `120.0`, unless the account has its own), then `45.0`, then the default again. Step 2 prints a fingerprint, then `DamagedTokenFileError True`, then `{broken` (the damaged file was left exactly as it was, not repaired), then the same fingerprint as the first line after the restore.

| Actual result | Outcome | Date | Tester | Evidence | Notes |
|---------------|---------|------|--------|----------|-------|
| Step 1: `120.0`, `45.0`, `120.0`. Step 2: fingerprint `55a782bc3d53`, `DamagedTokenFileError True`, `{broken` (left as it was), fingerprint `55a782bc3d53` after the restore. | Pass | 2026-11-25 | David Rotthoff | Terminal output as described. | The saved copy is `local/uat5-backup/accounts.json.saved` (holds tokens; gitignored; delete after sign-off). |

### UAT-58 No token anywhere, modes, leftovers and git (Run 5)

**Traces:** FR-023, SC-006 (the intent of UAT-19, UAT-25, UAT-26 and UAT-47)

**Preconditions:** UAT-48 to UAT-57 done (UAT-52 optional).

**Steps:**

1. Run every check; each one is expected to print nothing unless noted:

```bash
# 1. token-like text in the project tree outside the data and scratch folders
grep -rIlE '[0-9a-f]{96,}' . --exclude-dir=.venv --exclude-dir=.git --exclude-dir=aoc-data --exclude-dir=local
# 2. token-like text in aoc-data outside the two token-holding files
grep -rIlE '[0-9a-f]{96,}' aoc-data --exclude=accounts.json --exclude=tokens.json
# 3. long hex strings in your shell history (count only; expected 0)
grep -cE '[0-9a-f]{64,}' ~/.bash_history
# 4. folders that are not 700, and files that are not 600
find aoc-data ! -perm 700 -type d
find aoc-data ! -perm 600 -type f
# 5. leftover temporary files in aoc-data
find aoc-data -name '.*.tmp'
# 6. leftover browser profiles
ls -d "$HOME"/snap/firefox/common/aoc-* /tmp/aoc-* 2>&1
pgrep -af '[a]oc-firefox-'
# 7. nothing from aoc-data or local in git status
git status --short | grep -E 'aoc-data|local/'
```

2. Look through this session's terminal output for any long hex string.

**Expected:** Checks 1, 2, 4, 5 and 7 print nothing; check 3 prints `0`; check 6 prints only "No such file or directory" lines (no folder, no process); no token appears anywhere on screen. If check 3 is not `0`, find the line with `grep -nE '[0-9a-f]{64,}' ~/.bash_history | cut -c1-40` and treat that session as compromised (sign in again, UAT-50).

| Actual result | Outcome | Date | Tester | Evidence | Notes |
|---------------|---------|------|--------|----------|-------|
| Re-run: checks 1, 2, 4, 5 and 7 printed nothing; check 3 printed `0`; check 6 printed only the two "No such file or directory" lines. First run: same except check 3 printed `2`. | Pass | 2026-11-25 | David Rotthoff | Terminal output as described; no long hex string on screen. | The first run's check 3 found two old `export AOC_SESSION=...` lines in the owner's shell history (they pre-date Run 5; the project rule is never to use `AOC_SESSION`). The owner deleted them and cleared history in all open terminals; the re-run was clean. Signing in again does not revoke the old token; re-issuing it is the owner's call. |

### Run 6: the installable framework (feature 005)

These cases cover `specs/005-installable-framework`. They are added **not run**; the record is updated only from outcomes the owner reports, and no case is marked Pass by the assistant. They complete the Run 6 cases of task T033 (the owner's run is T040 and T041 of `specs/005-installable-framework/tasks.md`).

**Commands are for Bash**, run as written and only after you have confirmed the shell for this run (Runs 3 and 4 used PowerShell 7, Run 5 used Bash). The scenario is passed as one `python -c` string, never a here-document on standard input. Every case starts with its own definitions (`REPO`, `WHEEL`, `SP`, `SCENARIO`, whichever it uses), so each can be pasted into a fresh shell. **Every temporary path of this run starts with `/tmp/aocfw-run6-`**, so the leftover check of the earlier runs (`/tmp/aoc-*`) stays valid; UAT-63 removes them all.

No command prints a token. The run needs no sign-in and no real account: the framework never reaches the network in these cases.

**The shared scenario** (the same text in every case that uses it; it prints the Python version, the version, the identification text, the data folder, the registered users, where the code was loaded from and whether a checkout was found):

```bash
SCENARIO=$(cat <<'PY'
import sys
import aoc_framework
from aoc_framework.site.identity import user_agent
from aoc_framework.users import list_users
from aoc_framework.users.paths import data_dir, find_checkout_root

print("python", sys.version_info[:3])
print("version", aoc_framework.__version__)
print("agent", user_agent(contact_email=""))
print("data", data_dir())
print("users", list_users())
print("file", aoc_framework.__file__)
print("checkout", find_checkout_root())
PY
)
```

**Setup (once, before UAT-59).** Nothing here touches `aoc-data/`. `REPO` is the project root:

```bash
cd /home/mdrotthoff/Advent-of-Code/Advent-of-Code
REPO=$PWD
git status --short                # expected: nothing, or only your own work
ls -d /tmp/aocfw-run6-* 2>&1      # expected: "No such file or directory"
```

### UAT-59 The package builds as documented, its contents are right, and it installs (Run 6)

**Traces:** FR-009, FR-010, FR-011, FR-016, FR-025, SC-003, SC-004 (the build instructions are in the README, section "The framework package")

**Preconditions:** `uv sync` done on the branch under test; `REPO` set as in the setup.

**Steps:**

1. Build as the README says, and name the wheel by its absolute path:

```bash
cd "$REPO"
rm -rf dist
uv build
WHEEL=$(ls "$PWD"/dist/advent_of_code_framework-*.whl)
echo "$WHEEL"
```

2. Inspect the wheel and the source distribution:

```bash
unzip -l "$WHEEL"
unzip -p "$WHEEL" '*/METADATA' | grep -E '^(Name|Version|License-Expression|License-File|Requires-Python|Requires-Dist|Classifier):'
unzip -p "$WHEEL" '*/licenses/LICENSE' | head -3
tar -tzf dist/advent_of_code_framework-*.tar.gz | sed 's#^[^/]*/##' | awk -F/ '{print $1"/"$2}' | sort -u
```

3. Install the wheel into a throwaway environment outside the repository and import it there:

```bash
WHEEL=$(ls "$REPO"/dist/advent_of_code_framework-*.whl)
uv venv --python 3.15 /tmp/aocfw-run6-venv
uv pip install --python /tmp/aocfw-run6-venv/bin/python "$WHEEL"
(cd /tmp && /tmp/aocfw-run6-venv/bin/python -c "import aoc_framework; print(aoc_framework.__version__, aoc_framework.__file__)")
```

**Expected:** `uv build` writes one wheel and one `.tar.gz` and publishes nothing. The wheel lists only files under `aoc_framework/` (including `py.typed`, no `__pycache__`) and under one `advent_of_code_framework-<version>.dist-info/` folder (including `licenses/LICENSE`). `Name: advent-of-code-framework`, `Version: 0.2.0` (the version of the package at the time of the run), `License-Expression: MIT`, `License-File: LICENSE`, `Requires-Python: >=3.15`, the classifier `Operating System :: POSIX` and exactly three `Requires-Dist` lines (`advent-of-code-data>=2.2.0,<3`, `aocd-example-parser>=2025.12.12`, `urllib3>=2`). The licence file starts with `MIT License`. The source distribution shows only `LICENSE/`, `PKG-INFO/`, `pyproject.toml/`, `pyproject.toml.orig/` and `src/aoc_framework`, and nothing from `src/aoc`, `src/utils`, `tests`, `specs`, `docs`, `aoc-data`, `local` or `.claude`. The installation succeeds and the import prints `0.2.0` and a path under `/tmp/aocfw-run6-venv/`.

| Actual result | Outcome | Date | Tester | Evidence | Notes |
|---------------|---------|------|--------|----------|-------|
|  | Not run |  |  |  |  |

### UAT-60 A copy of the source works with no installation and no project file (Run 6)

**Traces:** FR-007, FR-008, SC-002

**Preconditions:** `REPO` set; `/tmp/aocfw-run6-data` is a new folder created by the first step.

**Steps:**

1. Copy only the package, find the third-party libraries of the project interpreter, and run the scenario with `-S` (so the editable installation is not applied):

```bash
cd "$REPO"
SCENARIO=$(cat <<'PY'
import sys
import aoc_framework
from aoc_framework.site.identity import user_agent
from aoc_framework.users import list_users
from aoc_framework.users.paths import data_dir, find_checkout_root

print("python", sys.version_info[:3])
print("version", aoc_framework.__version__)
print("agent", user_agent(contact_email=""))
print("data", data_dir())
print("users", list_users())
print("file", aoc_framework.__file__)
print("checkout", find_checkout_root())
PY
)
mkdir -m 700 /tmp/aocfw-run6-data
rm -rf /tmp/aocfw-run6-src && mkdir -p /tmp/aocfw-run6-src && cp -r src/aoc_framework /tmp/aocfw-run6-src/
SP=$(.venv/bin/python -c "import sysconfig; print(sysconfig.get_paths()['purelib'])")
(cd /tmp && AOC_FRAMEWORK_DATA_DIR=/tmp/aocfw-run6-data PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=/tmp/aocfw-run6-src:$SP "$REPO"/.venv/bin/python -S -c "$SCENARIO")
```

2. Check that nothing was written into the data folder or the copy's neighbourhood: `ls -A /tmp/aocfw-run6-data` and `ls -A /tmp/aocfw-run6-src`.

**Expected:** seven lines: the Python version, `version 0.2.0`, `agent advent-of-code-framework/0.2.0`, `data /tmp/aocfw-run6-data`, `users []`, `file /tmp/aocfw-run6-src/aoc_framework/__init__.py` and `checkout None`. The data folder is empty and the copy holds only `aoc_framework`.

| Actual result | Outcome | Date | Tester | Evidence | Notes |
|---------------|---------|------|--------|----------|-------|
|  | Not run |  |  |  |  |

### UAT-61 The data folder: the variable, the error with none, a raw `AOCD_DIR` ignored, a foreign folder refused (Run 6)

**Traces:** FR-018, FR-019, SC-007 (the rules are in the README, "Choosing the data folder")

**Preconditions:** UAT-60 done (the copy in `/tmp/aocfw-run6-src` and the folder `/tmp/aocfw-run6-data` exist); `REPO` set.

**Steps:**

1. Define the paths, then ask for the data folder with the variable set:

```bash
cd "$REPO"
SP=$(.venv/bin/python -c "import sysconfig; print(sysconfig.get_paths()['purelib'])")
PY="$REPO/.venv/bin/python"
COPYPATH=/tmp/aocfw-run6-src:$SP
(cd /tmp && AOC_FRAMEWORK_DATA_DIR=/tmp/aocfw-run6-data PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=$COPYPATH $PY -S -c "import aoc_framework.users; from aoc_framework.users.paths import data_dir; print(data_dir())")
```

2. Nothing chosen (a temporary `HOME` shows that nothing is created): the import succeeds, the operation stops:

```bash
mkdir -p /tmp/aocfw-run6-home
(cd /tmp && HOME=/tmp/aocfw-run6-home PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=$COPYPATH $PY -S -c "
import aoc_framework.users as u
print('imported')
try: u.list_users()
except u.DataFolderNotFoundError as e: print(type(e).__name__, '-', e)")
ls -A /tmp/aocfw-run6-home /tmp/aocfw-run6-data
```

3. A raw `AOCD_DIR` is ignored:

```bash
(cd /tmp && AOCD_DIR=/tmp/aocfw-run6-other PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=$COPYPATH $PY -S -c "
import aoc_framework.users as u
try: u.list_users()
except u.DataFolderNotFoundError as e: print(type(e).__name__)")
ls -d /tmp/aocfw-run6-other 2>&1
```

4. A folder that is not ours is refused before anything is written:

```bash
(cd /tmp && AOC_FRAMEWORK_DATA_DIR=/tmp PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=$COPYPATH $PY -S -c "
import aoc_framework.users as u
try: u.list_users()
except u.DataFolderRejectedError as e: print(type(e).__name__, '-', e)")
```

**Expected:** step 1 prints `/tmp/aocfw-run6-data`. Step 2 prints `imported`, then `DataFolderNotFoundError - No data folder could be chosen. Call configure_aocd(data_dir=...) or set the environment variable AOC_FRAMEWORK_DATA_DIR to an absolute folder path.`, and the `ls` prints nothing (no folder was created under the temporary `HOME` or in the data folder). Step 3 prints `DataFolderNotFoundError` and `ls` says "No such file or directory" (the raw variable was not used). Step 4 prints `DataFolderRejectedError - The data folder '/tmp' (from AOC_FRAMEWORK_DATA_DIR) cannot be used: not owned by the user. Choose a folder you own.`, and `/tmp` keeps its mode.

| Actual result | Outcome | Date | Tester | Evidence | Notes |
|---------------|---------|------|--------|----------|-------|
|  | Not run |  |  |  |  |

### UAT-62 The identification text is the same in the checkout, a source copy and an installed package (Run 6)

**Traces:** FR-012, FR-015, SC-005

**Preconditions:** UAT-59 and UAT-60 done (the throwaway environment `/tmp/aocfw-run6-venv`, the copy and the data folder exist); `REPO` set.

**Steps:**

1. Run the scenario in the three situations and keep each output:

```bash
cd "$REPO"
SCENARIO=$(cat <<'PY'
import sys
import aoc_framework
from aoc_framework.site.identity import user_agent
from aoc_framework.users import list_users
from aoc_framework.users.paths import data_dir, find_checkout_root

print("python", sys.version_info[:3])
print("version", aoc_framework.__version__)
print("agent", user_agent(contact_email=""))
print("data", data_dir())
print("users", list_users())
print("file", aoc_framework.__file__)
print("checkout", find_checkout_root())
PY
)
SP=$(.venv/bin/python -c "import sysconfig; print(sysconfig.get_paths()['purelib'])")
AOC_FRAMEWORK_DATA_DIR=/tmp/aocfw-run6-data .venv/bin/python -c "$SCENARIO" > /tmp/aocfw-run6-out-checkout.txt
(cd /tmp && AOC_FRAMEWORK_DATA_DIR=/tmp/aocfw-run6-data PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=/tmp/aocfw-run6-src:$SP "$REPO"/.venv/bin/python -S -c "$SCENARIO") > /tmp/aocfw-run6-out-copy.txt
(cd /tmp && AOC_FRAMEWORK_DATA_DIR=/tmp/aocfw-run6-data /tmp/aocfw-run6-venv/bin/python -c "$SCENARIO") > /tmp/aocfw-run6-out-wheel.txt
```

2. Compare everything except the lines that show where the code was loaded from:

```bash
cd /tmp
for f in checkout copy wheel; do grep -vE '^(file|checkout) ' aocfw-run6-out-$f.txt > aocfw-run6-cmp-$f.txt; done
diff aocfw-run6-cmp-checkout.txt aocfw-run6-cmp-copy.txt && diff aocfw-run6-cmp-copy.txt aocfw-run6-cmp-wheel.txt && echo SAME
grep '^agent ' aocfw-run6-out-*.txt
grep -E '^(file|checkout) ' aocfw-run6-out-*.txt
```

**Expected:** `diff` prints nothing and `SAME` appears. The three `agent` lines are all `agent advent-of-code-framework/0.2.0` (the version of the package at the time of the run). The `file` lines name three different places (the repository, `/tmp/aocfw-run6-src`, the throwaway environment); `checkout` is the repository path only in the checkout run and `None` in the other two.

| Actual result | Outcome | Date | Tester | Evidence | Notes |
|---------------|---------|------|--------|----------|-------|
|  | Not run |  |  |  |  |

### UAT-63 No token anywhere, modes, leftovers, git, and cleanup (Run 6)

**Traces:** SC-007, SC-008 (the intent of UAT-58)

**Preconditions:** UAT-59 to UAT-62 done; `REPO` and `WHEEL` as below.

**Steps:**

1. Unpack the two archives and run every scan; each is expected to print nothing:

```bash
cd "$REPO"
WHEEL=$(ls "$REPO"/dist/advent_of_code_framework-*.whl)
rm -rf /tmp/aocfw-run6-unpack && mkdir -p /tmp/aocfw-run6-unpack/wheel /tmp/aocfw-run6-unpack/sdist
unzip -q "$WHEEL" -d /tmp/aocfw-run6-unpack/wheel
tar -xzf dist/advent_of_code_framework-*.tar.gz -C /tmp/aocfw-run6-unpack/sdist
# 1. token-like text in the working tree (the 96-character pattern of Run 5; uv.lock holds shorter package hashes)
grep -rlE '[0-9a-f]{96,}' . --exclude-dir=.venv --exclude-dir=.git --exclude-dir=aoc-data --exclude-dir=local
# 2. token-like text and session cookies in the unpacked archives
grep -rEn '[0-9a-f]{64,}|session=' /tmp/aocfw-run6-unpack
# 3. a session cookie in the framework source
grep -rn 'session=' src/aoc_framework
# 4. the shutdown snapshots, which scan 1 excludes together with local/
grep -rliE '[0-9a-f]{96,}' local/session-state
```

2. Modes and leftovers:

```bash
find /tmp/aocfw-run6-data ! -perm 700 -type d
find /tmp/aocfw-run6-data ! -perm 600 -type f
git status --short | grep -E 'aoc-data|local/|dist/'
```

3. Clean up everything this run created and check that nothing is left:

```bash
rm -rf /tmp/aocfw-run6-* "$REPO"/dist
ls -d /tmp/aocfw-run6-* /tmp/aoc-* 2>&1
git status --short
```

**Expected:** the four scans and the three checks of step 2 print nothing (the data folder is empty or holds only 0600 files and 0700 folders). After the cleanup `ls` says only "No such file or directory", and `git status` shows nothing from this run (`dist/` is git-ignored and removed). No token appears on the screen at any point.

| Actual result | Outcome | Date | Tester | Evidence | Notes |
|---------------|---------|------|--------|----------|-------|
|  | Not run |  |  |  |  |

### UAT-64 A planted violation of the boundary is caught with file, line and rule (Run 6)

**Traces:** FR-001, FR-007, SC-001

**Preconditions:** `REPO` set; no earlier copy of the repository in `/tmp/aocfw-run6-repo`.

**Steps:**

1. Copy the sources and the tests, plant an import of the helper package into a framework module of the copy, and run only the guards against the copy:

```bash
cd "$REPO"
rm -rf /tmp/aocfw-run6-repo && mkdir /tmp/aocfw-run6-repo
cp -r src tests pyproject.toml uv.lock LICENSE /tmp/aocfw-run6-repo/
echo "import utils" >> /tmp/aocfw-run6-repo/src/aoc_framework/users/paths.py
BOUNDARY_SCAN_ROOT=/tmp/aocfw-run6-repo uv run pytest --no-cov tests/aoc_framework/package
```

2. Run the same guards against the real tree and clean up:

```bash
uv run pytest --no-cov tests/aoc_framework/package
rm -rf /tmp/aocfw-run6-repo
```

**Expected:** step 1 fails, and the failure text contains `users/paths.py:<line>: forbidden import of utils (rule B1)` with the line of the planted import (the last line of the copy's file). Step 2 passes with no failure. The repository itself is unchanged (`git status` shows nothing).

| Actual result | Outcome | Date | Tester | Evidence | Notes |
|---------------|---------|------|--------|----------|-------|
|  | Not run |  |  |  |  |

### UAT-65 (optional) A version mismatch is caught by guard V1 (Run 6)

**Traces:** FR-014, SC-006

**Preconditions:** `REPO` set; `/tmp/aocfw-run6-repo` does not exist (UAT-64 removed it).

**Steps:**

1. Copy what the guard reads, change the version in the copy's project file only, and run the guard against the copy:

```bash
cd "$REPO"
rm -rf /tmp/aocfw-run6-repo && mkdir /tmp/aocfw-run6-repo
cp -r src pyproject.toml uv.lock LICENSE /tmp/aocfw-run6-repo/
sed -i 's/^version = "0.2.0"/version = "0.2.1"/' /tmp/aocfw-run6-repo/pyproject.toml
REPOSITORY_ROOT=/tmp/aocfw-run6-repo uv run pytest --no-cov tests/repository/unit/test_project_consistency.py
rm -rf /tmp/aocfw-run6-repo
```

**Expected:** the run fails and the failure text contains `V1: _about.py=advent-of-code-framework 0.2.0, pyproject.toml=advent-of-code-framework 0.2.1, uv.lock=advent-of-code-framework 0.2.0; edit _about.py and pyproject.toml together, then run uv lock`. (If the package has been bumped since, the numbers differ but the two files disagree in the same way.) The repository itself is unchanged.

| Actual result | Outcome | Date | Tester | Evidence | Notes |
|---------------|---------|------|--------|----------|-------|
|  | Not run |  |  |  |  |

## Run record

| Run | Date | Tester | Branch / commit | Environment | Summary |
|-----|------|--------|-----------------|-------------|---------|
| 1 | 2026-11-08 | David Rotthoff | `main` at `fe281dd` (feature 001, the docs, and the snap-Firefox fix from merge request !7 merged; first attempt of UAT-02 ran on `c50db54`, before the fix) | Linux 6.8.0-149-generic; Mozilla Firefox 158.0 (snap); geckodriver `/snap/bin/geckodriver` (snap-packaged) on PATH; X session (`DISPLAY=:0`); terminal: VS Code integrated terminal (AppArmor label `vscode`) | Complete: UAT-01 to UAT-20 all Pass (UAT-02 on the re-test after the snap-Firefox fix, issue #1 / !7; account roles swapped from UAT-08 after Reddit blocked repeated automated sign-ins). Open findings: issues #2 (Google sign-in unusable in the automated Firefox) and #3 (very long `BrowserStartError` message) |
| 2 | 2026-11-08 | David Rotthoff | branch `001-006-plain-browser-signin` (UAT-21 at `e1d8519`, UAT-27 at `a3cf883`; merged as merge request !11, `8bf2bac`) and branch `001-007-remove-selenium` (UAT-28 at `ebdcf90`; merged as merge request !12, `62d368e`) | Run from a terminal outside VS Code; see the case rows for the account and the checks | Incomplete: UAT-21, UAT-27 and UAT-28 Pass; UAT-22 to UAT-26 not run, marked superseded by Run 5 on 2026-11-25. Signed off by the owner on 2026-11-25 as closed and superseded by Run 5. |
| 3 | 2026-11-15 | David Rotthoff | `main` at `1a6aac6` (feature 002 merged, merge request !13); results recorded on branch `002-001-uat-run-3` | Linux 6.8.0-149-generic; accounts: `uat-a` (Google) and `uat-b` (Reddit); no sign-in in this run (tokens already stored) | All nine cases Pass; UAT-37 failed first (issue #4: the account folder was created mode 775, not 700), was fixed in merge request !15 (`eaa571f`) and passed on re-run (2026-11-15). Signed off by the owner on 2026-11-15. |
| 4 | 2026-11-15 | David Rotthoff | branch `003-000-site-interaction` at `54b21a1` (feature 003, merged as `539d190`, merge request !17) | Linux 6.8.0-149-generic; PowerShell 7.7.0 (`pwsh`); accounts `uat-a` (Google) and `uat-b` (Reddit, signed in again before UAT-39) | All ten cases Pass (UAT-42 and UAT-43, the optional ones, were run; UAT-43 needed four attempts because the site's wait expired between programs). Signed off by the owner on 2026-11-15. |
| 5 | 2026-11-25 | David Rotthoff | branch `004-000-account-identity` at `a28c4d9` (feature 004) | Linux 6.8.0-151-generic; Bash; Firefox (snap) opened from a normal terminal outside VS Code; accounts `google-david-rotthoff` (Google, was `uat-a`), `reddit-drotthoff` (Reddit, was `uat-b`) and `github-mdrotthoff` (GitHub, added in UAT-50) | All eleven cases Pass (UAT-52, the optional one, was run). The interactive cases first failed as here-documents (`NotInteractiveError`), were re-run with `python -c`, and their commands are corrected. UAT-58 passed on a re-run after the owner removed two old `AOC_SESSION` lines from the shell history. Findings: the `NotInteractiveError` and `NoDisplayError` messages name `refresh_token` even when `sign_in()` or `enter_token()` raised them (follow-up, not fixed here). Signed off by the owner on 2026-11-25. |
| 6 | not run yet | | `main` at `dd42cad` (feature 005 merged as merge requests !21 to !24) | | Planned: UAT-59 to UAT-65 are written and **not run**; feature 005 was merged before the run, at the owner's choice, and every case is still Not run. |

### Run 1 results

| Case | Title | Outcome | Evidence |
|------|-------|---------|----------|
| UAT-01 | Register a user without a token | Pass | Output `account=None`, no browser, token-less entry in `tokens.json`. |
| UAT-02 | Assisted login for account A | Pass (attempt 2) | Attempt 1 (before the fix) failed: `BrowserStartError` "binary is not a Firefox executable", issue #1, fixed in !7. Attempt 2 on `fe281dd`: GitHub sign-in succeeded, the `Obtaining a regular geckodriver ...` line appeared, window closed by itself, no error noise, 0 driver processes left (assistant check). Google sign-in unusable in the automated browser (separate finding). |
| UAT-03 | Listing shows details and no token | Pass | One user `uat-a` with provider github and account name mdrotthoff; no token-like string in the output. |
| UAT-04 | A real input lands only in A's folder | Pass | Length 7000 printed; one account folder plus `tokens.json` and `users.json`; file reported as the expected size; file name not listed. |
| UAT-05 | Private modes and nothing leaks into git | Pass | `aoc-data` 700, `tokens.json` and `users.json` 600; `git status` shows nothing from `aoc-data/`. |
| UAT-06 | A second account stays separate | Pass | `uat-b` (reddit) signed in; two users with different accounts listed; two account folders; A's entry unchanged; driver count 0 before and after. |
| UAT-07 | Refreshing with the same account succeeds | Pass | Same GitHub account (same id as UAT-02); window closed by itself; no error messages; geckodriver count 0 before and after. |
| UAT-08 | An account held by another local user is refused | Pass | Roles swapped: `uat-b` refresh with GitHub account A refused, naming `uat-a`; nothing stored; window closed by itself; driver count 0 before and after. |
| UAT-09 | Removing a user keeps the data | Pass | `uat-a` removed; only `uat-b` (reddit) listed; both account folders still present. |
| UAT-10 | A different account is refused naming both | Pass | `uat-b` (reddit/drotthoff) refused a GitHub (github/mdrotthoff) sign-in with `AccountMismatchError` naming both; nothing stored; window closed by itself; driver count 0 before and after. |
| UAT-11 | A different account is accepted only when allowed | Pass | `allow_owner_change=True` accepted the GitHub account for `uat-b`; `uat-b` now recorded as github/mdrotthoff; window closed by itself; driver count 0 before and after. |
| UAT-12 | An expired token is reported masked | Pass | `ExpiredTokenError` for `uat-x` showing only `...cdef` and naming `refresh_token(name='uat-x')`; full made-up value not shown; cleanup done. |
| UAT-13 | Login timeout stores nothing | Pass | `LoginTimeoutError` after 20 s naming `uat-b`; nothing stored; listing unchanged; window closed by itself; driver count 0 before and after. |
| UAT-14 | Closing the window early | Pass | `BrowserClosedError` appeared promptly after the window was closed; nothing stored; listing unchanged; driver count 0 before and after. |
| UAT-15 | No terminal and no display start no browser | Pass | `NotInteractiveError` and `NoDisplayError` raised at once; no window; listing unchanged; driver count 0 before and after. |
| UAT-16 | Browser start failure is reported clearly | Pass | `BrowserStartError` repeated "Browser path does not exist", said how to choose the browser or driver and that nothing was stored; no window; listing unchanged; driver count 0 before and after. |
| UAT-17 | Unknown user and missing name are rejected | Pass | Unknown user listed the known users (`uat-b`); empty name said a user name is required; `AOC_SESSION` had no effect and did not appear. |
| UAT-18 | Purging removes only the named user's data | Pass | Purge removed only the purged account's folder; the other account's folder, `tokens.json`, and `users.json` remained; listing empty. |
| UAT-19 | No token appears anywhere it should not | Pass | No token-like string in the project tree, `users.json`, shell history, or the run's output. |
| UAT-20 | CI evidence for the merged change | Pass | Pipeline 84 (`lint` and `test` success) on `9fb198b`; merge request !5 merged as `42510eb`. |

### Run 2 results

| Case | Title | Outcome | Evidence |
|------|-------|---------|----------|
| UAT-21 | Google sign-in through the default plain window | Pass | 2026-11-08, code at `e1d8519`; see the case row. |
| UAT-22 | Closing the plain window before signing in | Superseded by Run 5 | Carried by UAT-54 (window closed early) and UAT-58 check 6. |
| UAT-23 | The temporary profile is removed and nothing is left running | Superseded by Run 5 | Carried by UAT-54 and UAT-58 check 6 (no leftover profile or process; the owner's own Firefox untouched). |
| UAT-24 | GitHub or Reddit also work in the plain window | Superseded by Run 5 | Carried by UAT-50, UAT-51 and UAT-52 (GitHub, Reddit and Google sign-ins). |
| UAT-25 | No token in output, history, or project files | Superseded by Run 5 | Carried by UAT-58 (no token anywhere). |
| UAT-26 | Re-verification on the new default | Superseded by Run 5 | Carried by UAT-50 to UAT-53 (the sign-in re-verification). |
| UAT-27 | The window closes by itself after sign-in | Pass | 2026-11-08, code at `a3cf883`; see the case row. |
| UAT-28 | Smoke test after the Selenium removal | Pass | 2026-11-08, code at `ebdcf90`; see the case row. |

### Run 3 results

| Case | Title | Outcome | Evidence |
|------|-------|---------|----------|
| UAT-29 | Layout by year on a real account | Pass | Three lengths printed; account folder holds only `2015` and `2016`; inputs in the right year folders. |
| UAT-30 | Old flat files are ignored | Pass | Flat file unchanged (size and time); new copy in `2015/`; ran against `uat-b`'s real flat file. |
| UAT-31 | A second account sees nothing of the first | Pass | `uat-b`'s folder holds only its own input; `uat-a`'s folder unchanged; inputs differ; shared page and example file created. |
| UAT-32 | The shared initial page holds the puzzle text and no display name | Pass (caveat) | Counts 0, mode 600, 1974 bytes, visual check done. Caveat: no submit link or form on the cached page (by design; TODO-010). |
| UAT-33 | The shared example file holds example data only | Pass | Keys `parts` and `version`; entries only `answer` and `input_data`; no token-like string; modes 700, 700, 600. |
| UAT-34 | Part-two examples appear after solving part one | Pass | 2025 day 1: part `a` only, then parts `a` and `b`; private files in `uat-a`'s folder; `1 False False`. |
| UAT-35 | Explicit refresh | Pass | `refresh_examples` returned 1 and left the file untouched; refusal for the solved account; shared page replaced for `uat-b`. |
| UAT-36 | Purging removes only the named account's folders | Pass | `uat-b`'s folder gone; `uat-a`, `prose/`, `examples/` and the token files remained. |
| UAT-37 | Modes, leftovers, and tokens | **Fail**, then **Pass** on re-run | First attempt: account folder mode 775 instead of 700 (issue #4). Fixed in merge request !15 (`eaa571f`); re-run on 2026-11-15: all five checks printed nothing. |

### Run 4 results

| Case | Title | Outcome | Evidence |
|------|-------|---------|----------|
| UAT-38 | Identification of a real request | Pass | The header line was `advent-of-code/0.1.0 (drotthoff@gmail.com)`. |
| UAT-39 | Real requests are spaced by the gap | Pass | Six requests; shortest gap 2.0 s. |
| UAT-40 | A locked puzzle makes no request | Pass | `PuzzleNotUnlockedError` naming 2099 day 01 and the time left; 0 requests; empty `2099` folder created. |
| UAT-41 | A known answer is not sent again and no browser opens | Pass | `KNOWN_RIGHT KNOWN_WRONG 0`; nothing else printed; no window. |
| UAT-42 | (optional) A second try within a minute is waited out | Pass | 2025 day 1 part b; waited 59 s once; `2 0`. |
| UAT-43 | (optional) A lowered limit gives the error | Pass | `refused 220.0 5.0` after three attempts that missed the site's wait window; limit cleared (`0`). |
| UAT-44 | `config.json` is created with the defaults, owner-only | Pass | File created with mode 600 and exactly the three defaults. |
| UAT-45 | A damaged `config.json` is left alone | Pass | Warning naming `config.json`; `SettingsFileDamagedError`; size and time unchanged. |
| UAT-46 | No token and no submitted answer in the DEBUG log | Pass | `0 0 True`. |
| UAT-47 | Modes, leftovers, and tokens | Pass | All six checks printed nothing. |

### Run 5 results

| Case | Title | Outcome | Evidence |
|------|-------|---------|----------|
| UAT-48 | The first read migrates the two old files and keeps them untouched | Pass | Old-file fingerprints unchanged; `accounts.json` created, mode 600; `uat-a`/`uat-b` `False False`. |
| UAT-49 | `align_user_name` brings `uat-a` and `uat-b` to their derived names | Pass | `google-david-rotthoff` and `reddit-drotthoff`, `changed=True`; folder fingerprints unchanged; second align `changed=False`. |
| UAT-50 | Signing in with GitHub creates the derived name | Pass | `github-mdrotthoff CREATED github/mdrotthoff`; window closed by itself; no leftovers; three entries `False True`. |
| UAT-51 | Signing in with Reddit creates the derived name | Pass | `reddit-drotthoff CREATED reddit/drotthoff`; no leftovers. |
| UAT-52 | (optional) Signing in with Google creates a derived name made of words | Pass | `google-david-rotthoff TOKEN_REPLACED google/David Rotthoff`; count 3. |
| UAT-53 | Signing in again with the same account replaces the token under the same name | Pass | `github-mdrotthoff TOKEN_REPLACED github/mdrotthoff`; `3 3`. |
| UAT-54 | Closing the window before signing in stores nothing | Pass | `BrowserClosedError` naming `sign_in()`; accounts-file fingerprint unchanged; own Firefox survived. |
| UAT-55 | Token entry from the hidden prompt | Pass | Hidden prompt, nothing echoed, `TOKEN_REPLACED`; empty entry gives `NoTokenEnteredError`. |
| UAT-56 | An entry that needs a sign-in is marked, cannot be aligned, and can be removed | Pass | `[('uat-x', True)]`, `NeedsSignInError`, `[]`. |
| UAT-57 | The wait-limit settings work from `accounts.json`, and a damaged file is left alone | Pass | `120.0`, `45.0`, `120.0`; damaged file reported and left alone; restore fingerprint equal. |
| UAT-58 | No token anywhere, modes, leftovers and git | Pass | Pass on the re-run (check 3 `0`, all others clean); the first run found two old `AOC_SESSION` history lines, removed. |

### Run 6 results

| Case | Title | Outcome | Evidence |
|------|-------|---------|----------|
| UAT-59 | The package builds as documented, its contents are right, and it installs | Not run | |
| UAT-60 | A copy of the source works with no installation and no project file | Not run | |
| UAT-61 | The data folder: the variable, the error with none, a raw `AOCD_DIR` ignored, a foreign folder refused | Not run | |
| UAT-62 | The identification text is the same in the checkout, a source copy and an installed package | Not run | |
| UAT-63 | No token anywhere, modes, leftovers, git, and cleanup | Not run | |
| UAT-64 | A planted violation of the boundary is caught with file, line and rule | Not run | |
| UAT-65 | (optional) A version mismatch is caught by guard V1 | Not run | |

## Sign-off

| Accepted by | Date | Run | Open defects (issue numbers) |
|-------------|------|-----|------------------------------|
| David Rotthoff | 2026-11-08 | Run 1 | #2 (Google sign-in is unusable in the automated Firefox); #3 (`BrowserStartError` message embeds the whole Selenium Manager command line). Issue #1 (snap Firefox start) was fixed in merge request !7 and is closed. Since closed: #2 (fixed by the plain-browser sign-in, merge request !11) and #3 (moot after the Selenium removal, merge request !12); all four issues are closed. |
| David Rotthoff | 2026-11-15 | Run 3 | None. UAT-37 failed first (issue #4: the account folder was created mode 775); it was fixed in merge request !15 (`eaa571f`) and passed on re-run. Issue #4 is closed. |
| David Rotthoff | 2026-11-15 | Run 4 | None. All ten cases passed; no issue was raised. Kept in the record: UAT-43 needed four attempts because the site's wait had expired between separate programs, and the site's waits grew with repeated wrong answers (see the README). |
| David Rotthoff | 2026-11-25 | Run 2 | None. Closed as superseded: UAT-21, UAT-27 and UAT-28 passed in Run 2; UAT-22 to UAT-26 were not run and their intent is carried by Run 5. |
| David Rotthoff | 2026-11-25 | Run 5 | None. All eleven cases passed (UAT-52, the optional one, was run; UAT-58 on a re-run). Follow-ups, not defects: the `NotInteractiveError` and `NoDisplayError` messages name `refresh_token` even when `sign_in()` or `enter_token()` raised them; one Hypothesis test failed once in the merge-request checks and passed in later runs. |
