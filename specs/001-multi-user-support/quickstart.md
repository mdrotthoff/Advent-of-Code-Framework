# Quickstart: Validating Multi-User Support

How to prove the feature works. Contract details are in [contracts/](contracts/); data shapes in
[data-model.md](data-model.md). No automated step uses the network or a real account.

## Prerequisites

- On branch `001-000-multi-user-support` with the dependencies synced: `uv sync`
- For the manual steps only: Firefox installed, a graphical session (`DISPLAY` or `WAYLAND_DISPLAY`), `selenium` (a project dependency, installed by `uv sync`), and your own Advent of Code account.

## 1. Automated checks (offline)

```bash
ruff check . && ruff format --check . && pyrefly check
uv run pytest -m unit                 # fast, isolated
uv run pytest -m integration          # real store + loopback server + fake driver
uv run pytest -m bdd                  # one scenario per spec acceptance scenario
uv run pytest                         # everything; coverage gate >= 90%
```

Expected: all pass; `coverage/html/index.html` is written; no test opens a non-loopback socket
(pytest-socket would fail it).

## 2. Scenario checks (all offline, via the test suite)

| Scenario (spec) | Where it is exercised |
|-----------------|-----------------------|
| Two users, separate cached inputs; request carries only that user's token (US1-1, US1-2) | `tests/framework/users/models/integration/`, `models/bdd/` |
| No user named: error, no fallback to `AOC_SESSION` or a default (US1-3, SC-003) | `registry/unit/`, `registry/integration/test_no_default_user.py`, `registry/bdd/`, `_aocd/bdd/` (environment variable set during the test) |
| Unknown or invalid name rejected, known names listed, nothing written (US1-4, US2-5) | `registry/unit/`, `store/unit/` (hypothesis name round-trip) |
| Token file 0600 in a 0700 folder; atomic write; damaged file refused; lock timeout (US2-1/2, edge cases) | `store/unit/`, `store/integration/` |
| Tokens never in logs, `repr`, errors, including aocd's own INFO log | `redaction/unit/`, `redaction/bdd/`, `errors/unit/`, `paths/integration/`, `registry/integration/test_user_lifecycle.py` |
| Listing shows provider, account name, account id; "not yet verified" otherwise (US2-1a, SC-009) | `registry/unit/`, `registry/bdd/` |
| Remove one user: others untouched; data kept unless `purge_data=True` (US2-3, SC-006) | `registry/integration/`, `registry/bdd/` |
| Expired or missing token: error names `refresh_token(name=...)` (US3-1, US3-2) | `registry/unit/`, `errors/bdd/`, `models/integration/` |
| Refresh: success, same-account rule, mismatch refused, first verification records account, timeout, no terminal, no display, browser always closed, only `get_cookie("session")` read (US3-3..8) | `acquire/unit/`, `acquire/integration/`, `acquire/bdd/` (fake driver) |

## 3. Manual check with your own account (optional, never automated, never committed; task T053)

The detailed, numbered test cases and the record of each run are in [docs/user-acceptance-testing.md](../../docs/user-acceptance-testing.md); the steps below are the short form.

1. Register a name without a token (no network, nothing secret typed): `PYTHONPATH=src uv run python -c "from framework.users import add_user; add_user(name='me')"`.
2. From a terminal in a graphical session run: `PYTHONPATH=src uv run python -c "from framework.users import refresh_token; print(refresh_token(name='me'))"`. A Firefox window opens at the Advent of Code login page; sign in. The window closes and the recorded account (provider, name, id; no token) is printed.
3. `PYTHONPATH=src uv run python -c "from framework.users import list_users; print(list_users())"` shows the account details and no token.
4. Fetch one input for the user and confirm it lands under `aoc-data/<account id>/`, that `aoc-data/` is mode 0700 and `aoc-data/tokens.json` mode 0600 (`stat -c '%a %n' aoc-data aoc-data/tokens.json`), and that `git status` shows nothing from `aoc-data/`.
5. Repeat with a second account; confirm each account's folder and token stay separate.
6. (Automated opt-in only.) If Firefox or geckodriver fails to start, the error message says so and nothing is stored. With the snap-packaged Firefox the tool uses the real browser binary and a regular geckodriver automatically (issue #1); to choose them yourself pass `driver_factory=functools.partial(default_driver_factory, binary=Path('...'), driver=Path('...'))` to `refresh_token`. Why: the snap `geckodriver` runs under the AppArmor profile `snap.firefox.geckodriver`, which refuses signals from processes labelled `vscode` (VS Code terminals and anything started from them, including with `sudo`). The kernel log records it: `apparmor="DENIED" operation="signal" profile="snap.firefox.geckodriver" ... peer="vscode"` (`journalctl -k | grep 'operation="signal"'`). So a snap driver can be left running after a login that was started from such a terminal. If older runs left `geckodriver` processes behind, run it from a terminal that VS Code did not start (check with `cat /proc/self/attr/current`, which should print `unconfined`): `pgrep -af '^/snap/firefox/[0-9]+/usr/lib/firefox/geckodriver '` to list them and `pkill -f '^/snap/firefox/[0-9]+/usr/lib/firefox/geckodriver '` to stop them; logging out or rebooting also clears them. This does not touch your Firefox.
7. The default sign-in is an ordinary (not automated) Firefox window with a new temporary profile, so any provider works, Google included; sign in; the window closes by itself once you are signed in (if it does not, you are asked to close it). Only the `session` cookie of that profile is read; the profile is deleted afterwards (or kept owner-only, with its path printed, if Firefox is still running after about 60 seconds). Google refuses the opt-in automated browser (`driver_factory=default_driver_factory`): there use GitHub, Reddit, or Twitter/X. A manual, hidden-prompt token entry is planned separately as a fallback.

Never paste a token into a shared place; rotate it if one is exposed.
