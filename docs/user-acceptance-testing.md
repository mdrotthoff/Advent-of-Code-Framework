# User acceptance testing: multi-user support (feature 001)

The automated suite (375 tests: unit, integration, and BDD, at 100% branch coverage) proves the behaviour with fakes and a loopback server. It never starts a real browser, never signs in to Advent of Code, and never touches a real account. The tests below need a person and real accounts, so they run by hand and are recorded here. They complete task T053 of `specs/001-multi-user-support/tasks.md` (and record T052).

## Safety rules (read first)

- Use only your own Advent of Code accounts.
- Never paste, screenshot, or commit a token, a cookie, or puzzle input. Evidence fields hold only file modes, pass or fail, provider names, and local user names. Account ids are optional.
- If a token is exposed, treat that session as compromised: replace it with a fresh sign-in (UAT-02) and do not reuse the exposed value.
- The tests create the users `uat-a`, `uat-b`, and `uat-x` and data under `aoc-data/` (gitignored). Nothing here is committed.
- Run every command from the project root. `PYTHONPATH=src` is needed because the workspace is not an installable package.

## Prerequisites

- Branch `main` (or the branch under test) with `uv sync` done; record the commit below.
- Firefox installed and a graphical session (`DISPLAY` or `WAYLAND_DISPLAY`); geckodriver is fetched at run time by Selenium Manager, so the machine needs network access for the real login.
- An interactive terminal inside that graphical session.
- Two Advent of Code accounts, A and B, and a clean `aoc-data/` (or one with none of the users above).
- **Process check:** before and after every case that opens a browser, run `pgrep -af 'geckodriver --port' | wc -l`. The count must be the same after the window closes (no driver left running).
- The first login may download a regular geckodriver (needs network access; it is cached in `~/.cache/selenium`) and prints `Obtaining a regular geckodriver ...` on standard error. This happens because the `geckodriver` on this machine's PATH is a snap (issue #1).
- Snap `geckodriver` processes left over from older runs can only be stopped from a terminal that VS Code did not start (AppArmor refuses the signal otherwise): `pkill -f '^/snap/firefox/[0-9]+/usr/lib/firefox/geckodriver '`.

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
|  | Not run |  |  |  |  |

### UAT-13 Login timeout stores nothing

**Traces:** US3-5, FR-016

**Preconditions:** UAT-11 passed.

**Steps:**

1. `PYTHONPATH=src uv run python -c "from framework.users import refresh_token; refresh_token(name='uat-b', login_timeout=20.0, poll_interval=1.0)"`; when the window opens, do **not** sign in; wait about 20 seconds.

**Expected:** A login-timeout error naming `uat-b` appears; the window closes; `uat-b`'s token and account are unchanged (`list_users()` as in UAT-03).

| Actual result | Outcome | Date | Tester | Evidence | Notes |
|---------------|---------|------|--------|----------|-------|
|  | Not run |  |  |  |  |

### UAT-14 Closing the window early

**Traces:** US3-6, FR-016

**Preconditions:** UAT-11 passed.

**Steps:**

1. `PYTHONPATH=src uv run python -c "from framework.users import refresh_token; refresh_token(name='uat-b')"`; when the window opens, close it yourself without signing in.

**Expected:** A browser-closed error appears promptly (well before 300 seconds); nothing is stored; `uat-b` is unchanged.

| Actual result | Outcome | Date | Tester | Evidence | Notes |
|---------------|---------|------|--------|----------|-------|
|  | Not run |  |  |  |  |

### UAT-15 No terminal and no display start no browser

**Traces:** US3-8, FR-012

**Preconditions:** UAT-11 passed.

**Steps:**

1. No terminal: `PYTHONPATH=src uv run python -c "from framework.users import refresh_token; refresh_token(name='uat-b')" < /dev/null`
2. No display (from a terminal): `env -u DISPLAY -u WAYLAND_DISPLAY PYTHONPATH=src uv run python -c "from framework.users import refresh_token; refresh_token(name='uat-b')"`

**Expected:** Step 1 fails with a not-interactive error; step 2 fails with a no-display error; in both cases no browser window appears and `uat-b` is unchanged.

| Actual result | Outcome | Date | Tester | Evidence | Notes |
|---------------|---------|------|--------|----------|-------|
|  | Not run |  |  |  |  |

### UAT-16 Browser start failure is reported clearly

**Traces:** FR-011, R-09

**Preconditions:** UAT-02 passed on the fixed code (so a start failure can be told apart from a real problem); `uat-b` registered.

**Steps:**

1. Ask for a Firefox binary that does not exist: `PYTHONPATH=src uv run python -c "from functools import partial; from pathlib import Path; from framework.users import refresh_token; from framework.users.acquire import default_driver_factory; refresh_token(name='uat-b', driver_factory=partial(default_driver_factory, binary=Path('/nonexistent/firefox')))"`
2. Run the process check from the prerequisites before and after.

**Expected:** A `BrowserStartError` that repeats the cause reported by geckodriver or Selenium (Selenium Manager only warns that the path does not exist; the failure comes when the browser is started) and says how to choose the browser or driver (`binary=` / `driver=`); nothing is stored (`uat-b`'s token and account are unchanged); no window appears; the `geckodriver` process count is unchanged.

| Actual result | Outcome | Date | Tester | Evidence | Notes |
|---------------|---------|------|--------|----------|-------|
|  | Not run |  |  |  |  |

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
|  | Not run |  |  |  |  |

### UAT-18 Purging removes only the named user's data

**Traces:** US2-3, SC-006

**Preconditions:** `uat-b` registered and verified (after UAT-11 it holds the GitHub account A). The other (Reddit) account's folder is still present from UAT-06.

**Steps:**

1. `PYTHONPATH=src uv run python -c "from framework.users import remove_user; remove_user(name='uat-b', purge_data=True)"`
2. `ls aoc-data`

**Expected:** The folder of the account `uat-b` holds (the GitHub account) is gone; the Reddit account's folder is still there; no other file is removed except `uat-b`'s entries in `tokens.json` and `users.json`.

| Actual result | Outcome | Date | Tester | Evidence | Notes |
|---------------|---------|------|--------|----------|-------|
|  | Not run |  |  |  |  |

### UAT-19 No token appears anywhere it should not

**Traces:** US2-4, FR-007, SC-002

**Preconditions:** After UAT-01 to UAT-18.

**Steps:**

1. Review the terminal output and scrollback of every step above for any long hexadecimal string.
2. `grep -rlE '[0-9a-f]{96,}' . --exclude-dir=.venv --exclude-dir=.git --exclude-dir=aoc-data` (checks the project tree; prints nothing).
3. `grep -cE '[0-9a-f]{96,}' aoc-data/users.json` (the accounts file holds no token; prints `0`).
4. `git status --short` (nothing from `aoc-data/` or `local/`).

**Expected:** No token-like string in any output, in the project tree outside `aoc-data/`, or in `aoc-data/users.json`; the only file holding tokens is `aoc-data/tokens.json`.

| Actual result | Outcome | Date | Tester | Evidence | Notes |
|---------------|---------|------|--------|----------|-------|
|  | Not run |  |  |  |  |

### UAT-20 CI evidence for the merged change

**Traces:** FR-019, SC-008, tasks T052

**Preconditions:** Feature 001 merged.

**Steps:**

1. `glab ci status` on the branch (or open the pipeline URL) and `glab mr view 5`.

**Expected:** The pipeline for the merged commit is green (lint and test) and the merge request is merged.

| Actual result | Outcome | Date | Tester | Evidence | Notes |
|---------------|---------|------|--------|----------|-------|
|  | Not run |  |  |  |  |

## Run record

| Run | Date | Tester | Branch / commit | Environment | Summary |
|-----|------|--------|-----------------|-------------|---------|
| 1 | 2026-11-08 | David Rotthoff | `main` at `fe281dd` (feature 001, the docs, and the snap-Firefox fix from merge request !7 merged; first attempt of UAT-02 ran on `c50db54`, before the fix) | Linux 6.8.0-149-generic; Mozilla Firefox 158.0 (snap); geckodriver `/snap/bin/geckodriver` (snap-packaged) on PATH; X session (`DISPLAY=:0`); terminal: VS Code integrated terminal (AppArmor label `vscode`) | In progress: UAT-01 to UAT-07 Pass (UAT-02 on the re-test; its first attempt failed, issue #1, fixed in !7); UAT-20 Pass from CI evidence; account roles swapped from UAT-08 (Reddit blocked repeated automated sign-ins); the rest Not run |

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
| UAT-12 | An expired token is reported masked | Not run |  |
| UAT-13 | Login timeout stores nothing | Not run |  |
| UAT-14 | Closing the window early | Not run |  |
| UAT-15 | No terminal and no display start no browser | Not run |  |
| UAT-16 | Browser start failure is reported clearly | Not run |  |
| UAT-17 | Unknown user and missing name are rejected | Not run |  |
| UAT-18 | Purging removes only the named user's data | Not run |  |
| UAT-19 | No token appears anywhere it should not | Not run |  |
| UAT-20 | CI evidence for the merged change | Pass | Pipeline 84 (`lint` and `test` success) on `9fb198b`; merge request !5 merged as `42510eb`. |

## Sign-off

| Accepted by | Date | Run | Open defects (issue numbers) |
|-------------|------|-----|------------------------------|
|  |  |  |  |
