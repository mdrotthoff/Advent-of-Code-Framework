# Advent-of-Code

Workspace for developing [Advent of Code](https://adventofcode.com) solutions. Not an installable package.

## Development

Python 3.15, managed with [uv](https://docs.astral.sh/uv/). Ruff, Pyrefly, Spec Kit (`specify`) and pre-commit are used from the global install.

```bash
uv sync                          # create .venv and install dependencies
uv run pytest                    # tests (tests/)
ruff check . && ruff format .    # lint + format
pyrefly check                    # secondary type check
pre-commit install               # enable git hooks
```

Layout: `src/aoc` (solutions in `yYYYY/day_NN.py` with `part1`/`part2`, plus common solution code), `src/framework` (local aocd enhancements: `users`, `cache`, `site`), `src/utils` (shared helpers for solving puzzles), tests in `tests/` mirroring `src/`, project documents in `docs/`.
Runtime data (tokens, cached pages, puzzle inputs) lives in `aoc-data/` and is gitignored; never commit puzzle text or inputs.


## Multi-user support

Several Advent of Code accounts can be managed side by side; each user has a short local name (`^[a-z][a-z0-9_-]{0,31}$`), its own token, and its own cached puzzle data. Every call names its user: there is no default user, and `AOC_SESSION` and aocd's own token file are never used. Tokens are never printed or logged (at most the last four characters appear in messages), and the owner always signs in themselves in a real browser window.

Run these from the project root (`PYTHONPATH=src` is needed because this workspace is not an installable package):

```bash
# register a user without a token (no network, nothing secret typed)
PYTHONPATH=src uv run python -c "from framework.users import add_user; add_user(name='me')"
# explicit assisted login: needs an interactive terminal and a display; a Firefox window opens
PYTHONPATH=src uv run python -c "from framework.users import refresh_token; print(refresh_token(name='me'))"
PYTHONPATH=src uv run python -c "from framework.users import list_users; print(list_users())"
```

In solution or framework code:

```python
from framework.users import get_user, guard_dead_token

user = get_user(name="me")  # name is required
puzzle = user.puzzle(year=2025, day=1)  # an aocd Puzzle bound to this user only
with guard_dead_token(user=user):  # an expired token names refresh_token(name='me')
    data = puzzle.input_data
```

Also available: `replace_token`, `remove_user(name=..., purge_data=False)` (removing a user never deletes another user's data), `check_token`, and `configure_aocd`. Runtime data lives in the private, gitignored `aoc-data/` folder: `tokens.json` (mode 0600), `users.json` (recorded accounts) and one `<account id>/` folder of cached data per user. See [the quickstart](specs/001-multi-user-support/quickstart.md) for the checks that prove it works.

### The two browser logins

`refresh_token(name=...)` opens an **ordinary Firefox window** (no automation, a new temporary profile) at the Advent of Code login page. Sign in with any provider, Google included; leave the window alone. As soon as the sign-in finishes (usually within a minute) the tool says `Signed in; closing the window.`, closes it, and deletes the temporary profile. Only the `session` cookie of that profile is read, from a private copy of its cookie files (Firefox keeps the live file locked while it runs). If Firefox does not close within a few seconds you are asked to close it; after about 60 seconds the profile is kept (owner-only) and its path printed. Your own Firefox profile is never opened. If Firefox exits within about two seconds of starting, the error says so, with its exit status and its last error message (`BrowserStartError`); with a snap Firefox the profile is placed under `~/snap/firefox/common/` because a snap cannot use `/tmp`. To choose the program or folder: `partial(plain_firefox_factory, firefox=Path(...))`.

The **automated** login (`driver_factory=default_driver_factory`, Selenium) is an explicit opt-in; Google refuses it.

### Troubleshooting the automated browser login

This applies only to `driver_factory=default_driver_factory`, which starts Firefox through Selenium. With Firefox installed as a snap it uses the real browser binary and a regular geckodriver automatically, and says so on standard error. To choose them yourself:

```python
from functools import partial
from pathlib import Path

from framework.users import refresh_token
from framework.users.acquire import default_driver_factory

refresh_token(
    name="me",
    driver_factory=partial(
        default_driver_factory,
        binary=Path("/path/to/firefox"),
        driver=Path("/path/to/geckodriver"),
    ),
)
```

Why: the snap `geckodriver` runs under the AppArmor profile `snap.firefox.geckodriver`, which refuses signals from processes labelled `vscode` (VS Code terminals and anything started from them, including with `sudo`). The kernel log records it: `apparmor="DENIED" operation="signal" profile="snap.firefox.geckodriver" ... peer="vscode"` (`journalctl -k | grep 'operation="signal"'`). So a snap driver can be left running after a login that was started from such a terminal.

If earlier runs left `geckodriver` processes behind, run it from a terminal that VS Code did not start (check with `cat /proc/self/attr/current`, which should print `unconfined`): `pgrep -af '^/snap/firefox/[0-9]+/usr/lib/firefox/geckodriver '` to list them and `pkill -f '^/snap/firefox/[0-9]+/usr/lib/firefox/geckodriver '` to stop them; logging out or rebooting also clears them. This does not touch your Firefox.

### Signing in with Google

Google refuses automated browsers: during the user acceptance tests (issue #2) Google answered with "This browser or app may not be secure" right after the username was submitted, because an automated browser identifies itself as automated. The default plain window is not automated, so Google sign-in works there. The tool does not try to hide automation. Use the automated login only with GitHub, Reddit, or Twitter/X. A manual, hidden-prompt token entry remains planned separately as a fallback.
