# Quickstart: Validating Page Caching

Runnable checks that prove the feature end to end. Automated checks are offline; the manual check uses the
owner's own accounts and is never automated or committed. Related: [data-model.md](data-model.md),
[contracts/python-api.md](contracts/python-api.md).

## Prerequisites

- Feature 001 merged (users, tokens, accounts); `uv sync` done.
- For the manual check only: two Advent of Code accounts registered with `add_user` and verified at least
  once, and a network connection.

## 1. Automated checks (offline)

1. Whole suite: `uv run pytest` (unit, integration, bdd; coverage gate 90%, project target 100%).
2. Per mark: `uv run pytest -m unit`, `-m integration`, `-m bdd` (`--gherkin-terminal-reporter` for readable
   BDD output).
3. Static checks: `ruff check .`, `ruff format --check .`, `pyrefly check`.
4. Isolation proof only: `uv run pytest tests/framework/cache/puzzle -k isolation`.

Expected: everything passes; no test uses the network; the version-pin test reports the verified aocd
version.

## 2. Layout check on a real data folder (names only)

After fetching one input for a few days of two years with one account:

1. `find aoc-data -maxdepth 3 -type d | sort` shows `aoc-data/<account id>/<year>/` folders and, once an
   initial page was fetched, `aoc-data/prose/<year>/`.
2. `ls aoc-data/<account id>/` shows only year folders (and no puzzle files).
3. `stat -c '%a %n' aoc-data aoc-data/<account id> aoc-data/<account id>/<year>` shows `700` for each; files
   inside show `600`.
Do not paste file contents anywhere.

## 3. Manual check with two accounts

1. With account A: `uv run python -c "from framework.users import get_user; p = get_user(name='a').puzzle(year=2024, day=1); print(len(p.input_data))"` (use your own year and day). Repeat for account B.
2. Confirm each account's input is under its own `<account id>/<year>/` and that the initial page exists once
   under `aoc-data/prose/<year>/` (check with `ls`; the file holds the puzzle text without your name: open
   it yourself and look at the first lines, do not paste it).
3. Ask both accounts for `puzzle.examples`; the second call must not contact the site (watch the log or
   `ls -l --time-style=full-iso aoc-data/examples/<year>/` to see the file was written once).
4. Solve part one on the site with account A, then call `puzzle.refresh_examples()` for A (or read
   `puzzle.answer_a`) so the solved page is saved: part-two examples appear in the shared file and part one
   is unchanged.
5. Confirm account B's folders contain nothing derived from A (no A answer, no A page).
6. Replace B's token with a token of a different account only if you want to test the account change: the old
   folder stays as it was and a new `<account id>` folder is used.

Never paste a token or a puzzle input into a shared place.
