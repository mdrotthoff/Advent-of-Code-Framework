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
Runtime data (tokens, cached pages, puzzle inputs) lives in `aoc-data/`, organised by account and year (see [Page caching](#page-caching)), and is gitignored; never commit puzzle text or inputs.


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

Also available: `replace_token`, `remove_user(name=..., purge_data=False)` (removing a user never deletes another user's data), `check_token`, and `configure_aocd`. Runtime data lives in the private, gitignored `aoc-data/` folder: `tokens.json` (mode 0600), `users.json` (recorded accounts) and one `<account id>/` folder per account, holding a folder for each puzzle year. See [the quickstart](specs/001-multi-user-support/quickstart.md) for the checks that prove it works.

### Signing in (the browser login)

`refresh_token(name=...)` opens an **ordinary Firefox window** (no automation, a new temporary profile) at the Advent of Code login page. Sign in with any provider, Google included; leave the window alone. As soon as the sign-in finishes (usually within a minute) the tool says `Signed in; closing the window.`, closes it, and deletes the temporary profile. Only the `session` cookie of that profile is read, from a private copy of its cookie files (Firefox keeps the live file locked while it runs). If Firefox does not close within a few seconds you are asked to close it; after about 60 seconds the profile is kept (owner-only) and its path printed. Your own Firefox profile is never opened. If Firefox exits within about two seconds of starting, the error says so, with its exit status and its last error message (`BrowserStartError`); with a snap Firefox the profile is placed under `~/snap/firefox/common/` because a snap cannot use `/tmp`. To choose the program or folder: `partial(plain_firefox_factory, firefox=Path(...))`.

### Signing in with Google

Google works: the window is an ordinary one, not under automation control. An automated browser (Selenium) was tried first and removed, because Google refuses to sign in from a browser that identifies as automated ("This browser or app may not be secure", issue #2) and the tool does not try to hide automation. A manual, hidden-prompt token entry remains planned separately as a fallback.


## Page caching

`user.puzzle(year=..., day=...)` returns a `CachedPuzzle`, an aocd `Puzzle` that keeps its files by account and year. Use it exactly like an aocd puzzle.

```text
aoc-data/                                 private (0700)
├── prose/<year>/<year>_<DD>_prose.0.html           shared: the initial puzzle page, cleaned
├── examples/<year>/<year>_<DD>_examples.json       shared: example inputs and expected answers only
└── <account id>/<year>/                            private to one account
    ├── <year>_<DD>_input.txt   <year>_<DD>a_answer.txt   <year>_<DD>b_answer.txt
    ├── <year>_<DD>_post.json   <year>_<DD>_prose.1.html  <year>_<DD>_prose.2.html
```

- **What is shared.** Only the initial puzzle page (puzzle text without the page header, your name, or any answer) and the example data (example inputs and their expected answers, no page text) are shared between accounts, so the first account to need them pays for the request and the others reuse them. Everything else, including the pages saved after solving a part, contains one account's answers or input and is never read for another account, even by aocd's own cross-account lookups.
- **Nothing expires.** Cached items are never refreshed or removed on their own. Refresh explicitly: `puzzle.refresh_initial_page()` fetches the initial page again (not possible for an account that already solved part one), and `puzzle.refresh_examples()` fetches the account's current page once and replaces the example parts it supplies. Part-two examples appear once an account that solved part one has its solved page saved (for example after `puzzle.answer_a`).
- **Cleaning up.** `remove_user(name=..., purge_data=True)` removes that account's folders only; the other accounts and the shared folders are untouched.
- **Old files.** Files in the flat layout of feature 001 (`aoc-data/<account id>/<year>_<DD>_*`) are ignored, never read, moved or deleted, and can be deleted by hand.
- **Safety.** Folders are owner-only, files are written all-or-nothing, and a damaged or empty cached file is treated as missing. No token is ever written to the cache.
- **Limitation.** Example data keeps inputs and expected answers only; `Example.extra` is not stored.

See [the quickstart](specs/002-page-caching/quickstart.md) for the checks that prove it works.
