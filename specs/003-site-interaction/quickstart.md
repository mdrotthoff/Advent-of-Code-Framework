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

Commands are for PowerShell 7 (`pwsh`) on Linux, run from the project root. The same checks, with the exact commands, are
the Run 4 cases in `docs/user-acceptance-testing.md`: UAT-44 (the file is created, mode 600, three defaults) and UAT-45
(a damaged file is left alone with a warning).

1. Start from a data folder with no `config.json`; read the settings once (this creates the file):

```powershell
$env:PYTHONPATH = "src"
@'
from framework.site import current_settings

print(current_settings())
'@ | uv run python -
```

2. `[Convert]::ToString([int](Get-Item aoc-data/config.json).UnixFileMode, 8)` shows `600`.
3. `Get-Content aoc-data/config.json | ConvertFrom-Json | Format-List` shows `contact_email : drotthoff@gmail.com`,
   `default_wait_limit : 120` and `request_gap : 2`, and nothing else.
4. Change a value with the operation (not by hand) and repeat step 3 (the gap is now `3`, nothing else changed):

```powershell
$env:PYTHONPATH = "src"
@'
from framework.site import set_request_gap

set_request_gap(seconds=3)
'@ | uv run python -
```

5. Identification: with the logging of the HTTP client at DEBUG, or the fake site's record, the `User-Agent` of a request is
   `advent-of-code/0.1.0 (drotthoff@gmail.com)` (UAT-38 shows it from a real request); after `set_contact_email(address="")`
   the next request carries `advent-of-code/0.1.0` only (restore the address afterwards).
6. Set a bad value by hand (for example `"request_gap": "fast"`), run a command from section 3: it still works, with a warning
   that names the file and the key; the file is not rewritten (compare size and `LastWriteTimeUtc`, as UAT-45 does).

## 3. Manual checks with a real account (optional; the owner decides)

These are the Run 4 cases UAT-38 to UAT-47 of `docs/user-acceptance-testing.md`, with PowerShell commands:

1. **Spacing** (UAT-39): fetch three inputs for each of two accounts in one program; consecutive requests are at least the
   gap apart.
2. **Locked puzzle** (UAT-40): a year 2099 puzzle never opens: an error that names the puzzle and the remaining time, and
   no request.
3. **Known answer** (UAT-41): submit the already known correct answer of a solved part (read from its file inside the
   script, never typed): the kind is `KNOWN_RIGHT`, no request is made, no browser opens.
4. **Too soon** (UAT-42 and UAT-43, optional, costs a wait): submit two deliberately wrong marker values within a minute:
   the second call logs that it is waiting, waits the site's time (within the limit, 120 s by default), and returns its
   judged result. Lower the limit with `set_wait_limit(name="uat-a", seconds=5)` to see `SubmissionTooSoonError` instead.
5. **Logs** (UAT-46): with the DEBUG log of the above, count (never print) the token and the marker values in it: both 0.

Do not paste output that contains an answer or a token. Acceptance cases for this feature are added to
`docs/user-acceptance-testing.md` as **Not run** and recorded only from the owner's reports.
