# Quickstart: Site Interaction

Run from the project root (`PYTHONPATH=src` is needed because this workspace is not an installable package).
Contracts: [contracts/python-api.md](contracts/python-api.md), [contracts/config-format.md](contracts/config-format.md).

## Prerequisites

- `uv sync` done; branch with the feature merged; for section 3, users `uat-a` (and optionally `uat-b`)
  registered and signed in (feature 001) and puzzles you have already solved.
- Never paste a token, an answer, or a puzzle input anywhere.

## 1. Automated checks (offline, no network, no real waiting)

1. Whole suite: `uv run pytest` (unit, integration, bdd; coverage gate 90%, project target 100%).
2. Per mark: `uv run pytest -m unit`, `-m integration`, `-m bdd` (`--gherkin-terminal-reporter` for readable
   BDD output).
3. Static checks: `ruff check .`, `ruff format --check .`, `pyrefly check`.
4. Feature only: `uv run pytest tests/framework/site -q`; the guard tests: `uv run pytest tests/framework/site -k guard`.

Expected: everything passes; the guard test reports the verified aocd version (2.2.0); the feature's tests add
under 5 seconds of wall-clock time (SC-008).

## 2. Settings file check (names and numbers only)

1. Start from a data folder with no `config.json`; run any request-making command from section 3 once.
2. `stat -c '%a %n' aoc-data/config.json` shows `600`.
3. `python3 -c "import json; print(json.load(open('aoc-data/config.json')))"` shows
   `{'contact_email': 'drotthoff@gmail.com', 'default_wait_limit': 120.0, 'request_gap': 2.0}` and nothing else.
4. Change a value with the operation (not by hand):
   `PYTHONPATH=src uv run python -c "from framework.site import set_request_gap; set_request_gap(seconds=3)"`
   and repeat step 3 (the gap is now `3.0`, nothing else changed).
5. Identification: with the logging of the HTTP client at DEBUG, or the fake site's record, the `User-Agent` of a request is `advent-of-code/0.1.0 (drotthoff@gmail.com)`; after
   `set_contact_email(address="")` the next request carries `advent-of-code/0.1.0` only (restore the address afterwards).
6. Set a bad value by hand (for example `"request_gap": "fast"`), run a command from section 3: it still works,
   with a warning that names the file and the key; the file is not rewritten (compare `stat` times).

## 3. Manual checks with a real account (optional; the owner decides)

1. **Spacing**: fetch three inputs in one program for two accounts and note the times (for example
   `date +%s.%N` before and after, or the DEBUG log): consecutive requests are at least the gap apart.
2. **Locked puzzle**: `PYTHONPATH=src uv run python -c "from framework.users import get_user; get_user(name='uat-a').puzzle(year=2099, day=1).input_data"`
   (a year 2099 puzzle never opens): an error that names the puzzle and the remaining time, and no request
   (check the log or the fake count; the site is not contacted).
3. **Known answer**: submit the already known correct answer of a solved part with
   `puzzle.submit_answer(part="a", value=...)` from a short script (never type the answer in a shell
   history; read it from a file): the result kind is `KNOWN_RIGHT`, no request is made, no browser opens.
4. **Too soon** (optional, costs a wait): submit one deliberately wrong value for an unsolved part, then
   another within a minute: the second call logs that it is waiting, waits the site's time (within the
   limit, 120 s by default), and returns its judged result. Lower the limit with
   `set_wait_limit(name='uat-a', seconds=5)` to see `SubmissionTooSoonError` instead.
5. **Logs**: run the above with `logging.basicConfig(level=logging.DEBUG)` and confirm by searching the output
   (counts only, for example `grep -c`) that neither the token nor the submitted value appears.

Do not paste output that contains an answer or a token. Acceptance cases for this feature are added to
`docs/user-acceptance-testing.md` as **Not run** and recorded only from the owner's reports.
