# Implementation Plan: Site Interaction

**Branch**: `003-000-site-interaction` | **Date**: 2026-11-15 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/003-site-interaction/spec.md`

## Summary

Every request the workspace makes to adventofcode.com carries one identification (`<project name>/<version>
(<contact email>)` and nothing else) and is spaced by a program-wide minimum gap that holds across users and threads; a puzzle
that has not opened is never requested; and answers are submitted through `CachedPuzzle.submit_answer`, which
returns a typed result instead of printing, never opens a browser, waits out "too soon" replies up to a limit,
and never logs the answer. The approach (see [research.md](research.md)) is a new `framework.site` package
with a pure, aocd-free **policy** module that the aocd gateway installs on aocd's process-wide HTTP client
(User-Agent header and a replacement for its `_limiter`), a **settings** module (`config.json` for program-level
values, an optional `wait_limit` in each account record of `users.json`, three-layer resolution, explicit reload,
validated setters), an **unlock** guard, and our **own submission flow** built on a few of aocd's helpers rather
than on its `_submit` (which prints, sleeps for real, opens a browser, and logs the posted value).
`AocUser.puzzle(year=, day=)` keeps its signature. No dependency is added.

## Technical Context

**Language/Version**: Python 3.15, managed by uv (non-installable workspace)

**Primary Dependencies**: `advent-of-code-data` 2.2.0 (extended, not modified; its `HttpClient` instance is configured, its `Puzzle` helpers reused) and `aocd-example-parser`. No new dependency (`tomllib`, `threading`, `enum`, `zoneinfo` are standard library).

**Storage**: Two small JSON files in the private `aoc-data/` folder: the new `config.json` (program-level settings) and the existing `users.json` (one optional field per account record). The submission memory stays aocd's `<year>_<DD>_post.json` in the account's year folder (feature 002). No database.

**Testing**: pytest with marks `unit`, `integration`, `bdd` under `tests/framework/site/<module>/{unit,integration,bdd}`; pytest-bdd (framework module), hypothesis (setting validation, reply parsing), pytest-mock, time-machine (unlock, answer timestamps), pytest-httpserver via the existing `FakeAdvent` (extended with scripted submission replies). Gate, sleeper and clock are injected, so nothing really sleeps; no network.

**Target Platform**: Linux workstation; portable POSIX file handling.

**Project Type**: Library code in the `framework` package (no CLI, constitution I).

**Performance Goals**: The gate adds no delay to a first request or to a request that is already at least the gap after the previous one; nothing else in this feature is performance-sensitive. SC-008: the feature's tests add under 5 seconds of wall-clock time.

**Constraints**: Identification is `<name>/<version> (<contact email>)` and nothing else (the address is a `config.json` setting, default the owner's public address); one gap for the whole program across users and threads; owner-only modes and all-at-once writes for `config.json` and the `users.json` field; no token or submitted answer in any log, message, or error; aocd reached only through the single gateway and guarded by version-pin tests; `AocUser.puzzle` signature and the feature-002 layout unchanged; keyword-only parameters; Ruff `ALL`, Pyrefly, 100% coverage target (gate 90%).

**Scale/Scope**: A handful of accounts; one process at a time makes tens to a few hundred requests per session; one small settings file.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

| Principle | Assessment | Result |
|-----------|------------|--------|
| I. Workspace, not a package | New code under `src/framework/site/` (the package named in Principle V); no CLI; tests mirror `src/` | Pass |
| II. Pinned toolchain | No tool or dependency added; `uv.lock` unchanged | Pass |
| III. Typed, tested code | Fully annotated; 100% coverage target; test-first slices | Pass |
| IV. Secrets and puzzle content out of git | Only `aoc-data/` (gitignored) is written; tests use made-up pages and answers; no token or answer in logs (tested) | Pass |
| V. Extend aocd, don't fork it | A pure policy module configures aocd's client from the gateway; `CachedPuzzle` gains `submit_answer` without modifying aocd; version pin and name guards extended. This feature delivers the throttle and User-Agent that Principle V requires | Pass |
| VI. Code standards | Ruff `ALL`, Google docstrings, keyword-only parameters, DRY (reuses `exclusive_lock`, `write_private_atomic`, `JsonStore` rules, the redaction module) | Pass |
| VII. Protected main, branch-and-MR | Branch `003-000-site-interaction`, small approved commits, MR | Pass |
| VIII. Testing standards | unit/integration/bdd, no network, injected clock and sleeper, time-machine for unlock, coverage >= 90%, tests first, random-order safe | Pass |

**Post-design re-check (after Phase 1)**: unchanged. One structural point is recorded under Complexity
Tracking: the gateway imports `framework.site.policy`, a module that itself imports nothing from aocd.

## Project Structure

### Documentation (this feature)

```text
specs/003-site-interaction/
├── plan.md              # This file
├── research.md          # Phase 0 output
├── data-model.md        # Phase 1 output
├── quickstart.md        # Phase 1 output
├── contracts/
│   ├── python-api.md    # public functions, classes, errors, result types
│   └── config-format.md # config.json and the users.json field
├── checklists/requirements.md
└── tasks.md             # /speckit-tasks output (not created here)
```

### Source Code (repository root)

```text
src/framework/
├── users/
│   ├── _aocd.py        # gateway: also exports http, AOC_TZ, NON_ANSWER, get_soup; installs the site policy
│   ├── store.py        # AccountRecord gains optional wait_limit; AccountStore.set_wait_limit; record_verified keeps it
│   └── models.py       # AocUser.puzzle passes the user's name to CachedPuzzle (signature unchanged)
├── site/
│   ├── __init__.py     # public exports, lazy (PEP 562) so the gateway can import site.policy without a cycle
│   ├── errors.py       # SiteError, InvalidSettingError, SettingsFileDamagedError, SubmissionTooSoonError, PuzzleNotUnlockedError, SubmissionRejectedError
│   ├── identity.py     # user_agent(contact_email=...): "<project name>/<version> (<email>)" from pyproject.toml and settings
│   ├── gate.py         # RequestGate: thread-safe minimum gap, injectable clock and sleeper
│   ├── policy.py       # install(client=...): sets the User-Agent, replaces the limiter; pure, no aocd import
│   ├── settings.py     # SiteSettings, config.json read/create/validate, layers, reload, set_* operations
│   ├── unlock.py       # opening moment, time_until_unlock, is_unlocked, require_unlocked
│   └── submission.py   # SubmitKind, SubmitResult, reply classification, memory rules, the submit flow
└── cache/
    └── puzzle.py       # CachedPuzzle: guard in input/page requests, submit_answer, time_until_unlock

tests/framework/site/{identity,gate,policy,settings,unlock,submission}/{unit,integration,bdd}/
tests/framework/cache/conftest.py   # FakeAdvent: scripted submission replies, request timestamps
tests/framework/conftest.py         # suite-wide autouse fixture: no real gap or config.json in existing tests
```

**Structure Decision**: One new package (`framework.site`, already named by the constitution) split by
responsibility so each module is small and independently testable; `policy.py` never imports aocd so the
gateway (the only aocd importer) can install it without an import cycle.

## Complexity Tracking

| Item | Why it is needed | Simpler alternative rejected because |
|------|------------------|--------------------------------------|
| Gateway imports `framework.site.policy` | The identification and gap must be in force before any request, whichever module is used first (FR-002); only the gateway sees aocd's client at import | Installing from `CachedPuzzle` or `AocUser` would leave the owner lookup and early requests unthrottled and unidentified |
| Own submission flow instead of calling `_submit` | `_submit` prints coloured text, sleeps for real, opens a browser, logs the posted value, and records "too soon" replies; FR-007, FR-010, FR-011, FR-013 forbid all four | Wrapping `_submit` cannot remove those side effects (R-05) |
| Optional field in `users.json` records | The wait limit is a per-account setting the owner chose | A separate per-account file would be one more file per account to protect and keep in step |
