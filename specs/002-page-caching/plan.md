# Implementation Plan: Page Caching

**Branch**: `002-000-page-caching` | **Date**: 2026-11-08 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/002-page-caching/spec.md`

## Summary

Each account's cached puzzle data moves from one flat folder to `aoc-data/<account id>/<year>/`, the
only data shared between accounts is the **puzzle text of the initial page** (`aoc-data/prose/<year>/`)
and the **extracted example data** (`aoc-data/examples/<year>/`), and nothing else is ever read across
accounts. The approach (see [research.md](research.md)) is to extend aocd by subclassing its `Puzzle`:
a `CachedPuzzle` reassigns aocd's per-puzzle path attributes to the new layout, replaces aocd's
`_get_prose` (whose cross-account lookup would otherwise either leak other accounts' solved pages or,
once the layout is split, silently trigger a network request on every call) and `_get_examples` (so that no
cross-account lookup of real inputs is reachable), publishes a cleaned copy of
the initial page, and adds a per-part shared example store. `AocUser.puzzle(year=, day=)` keeps its
signature and returns the cached puzzle. No dependency is added; throttling and submission stay in
feature 003.

## Technical Context

**Language/Version**: Python 3.15, managed by uv (project is a non-installable workspace)

**Primary Dependencies**: `advent-of-code-data` 2.2.0 (aocd, extended not modified: subclass of `Puzzle`) and its `aocd-example-parser` plugin. No new dependency; HTML is handled through aocd's own `aocd.examples.Page` (no direct `bs4` import).

**Storage**: Files in the gitignored `aoc-data/` folder: private per-account year folders, shared `prose/<year>/` and `examples/<year>/` folders, JSON for example data. No database.

**Testing**: pytest with the marks `unit`, `integration`, `bdd` per folder (`tests/framework/cache/<module>/{unit,integration,bdd}`), pytest-bdd for this framework module, hypothesis for layout properties, the loopback `pytest-httpserver` fixtures of feature 001 for the site, pytest-socket (no network), pytest-mock, and time-machine (clock control for the no-expiry test).

**Target Platform**: Linux workstation (the owner's machine); the code is portable POSIX file handling.

**Project Type**: Library code in the `framework` package (no CLI, constitution I).

**Performance Goals**: A cache hit makes zero network requests (SC-003) and reads only the requested file; the shared example store removes repeated page parsing. No other numeric target.

**Constraints**: No network in automated runs; owner-only modes (0700 folders, 0600 files); every write all-or-nothing, including the files aocd writes (through `PrivatePath`); every cached page remains valid HTML; no token anywhere in the cache; upstream aocd untouched; the aocd version is pinned and guarded by tests.

**Scale/Scope**: Up to about 150 files per account-year folder (6 per day x 25 days), about 12 year folders per account, a handful of accounts; shared folders hold about 25 pages and 25 example files per year.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

| Principle | Assessment | Result |
|-----------|------------|--------|
| I. Workspace, not a package | New code under `src/framework/cache/` (package already exists) plus one small shared module; no CLI; tests mirror `src/` | Pass |
| II. Pinned toolchain | No tool or dependency added; HTML via aocd's `Page`; `uv.lock` unchanged | Pass |
| III. Typed, tested code | Fully annotated; 100% coverage target (gate 90%); every task test-first | Pass |
| IV. Secrets and puzzle content out of git | All cache data lives in `aoc-data/` (gitignored); test pages and inputs are made up; no token ever written (FR-018, tested) | Pass |
| V. Extend aocd, don't fork it | A subclass of `Puzzle` in `src/framework/cache`; overrides of three private methods (two full replacements) are guarded by a version pin, an allow-list scan, and behaviour tests (research R-01, R-03) | Pass, with guard tests |
| VI. Code standards | Ruff `ALL`, Pyrefly, Google docstrings, keyword-only parameters, DRY (one shared private-file helper, R-06) | Pass |
| VII. Protected main, branch-and-MR | Branch `002-000-page-caching`, small approved commits, MR | Pass |
| VIII. Testing standards | unit/integration/bdd (framework module), no network, coverage >= 90%, tests first, random-order safe | Pass |

**Post-design re-check (after Phase 1)**: unchanged. The design adds no package, no CLI, and no
dependency. The one structural exception is the dependency direction (R-07): `framework.cache` imports
from `framework.users`, and `AocUser.puzzle()` imports `CachedPuzzle` lazily at call time; see
Complexity Tracking.

## Project Structure

### Documentation (this feature)

```text
specs/002-page-caching/
├── plan.md              # This file
├── research.md          # Phase 0: decisions R-01 to R-10
├── data-model.md        # Phase 1: layout, files, entities, validation
├── quickstart.md        # Phase 1: offline checks and the manual check
├── contracts/
│   ├── python-api.md    # CachedPuzzle, layout functions, errors
│   └── layout.md        # Folder and file layout, modes, example-data format
├── checklists/
│   └── requirements.md  # Spec quality checklist (16/16)
└── tasks.md             # Phase 2 output (/speckit-tasks, not created here)
```

### Source Code (repository root)

```text
src/
└── framework/
    ├── private_files.py        # NEW (moved): ensure_private_dir, write_private_atomic, PrivatePath, modes
    ├── cache/
    │   ├── __init__.py         # public names: CachedPuzzle, CacheLayout, errors
    │   ├── errors.py           # CacheError family (no tokens in messages)
    │   ├── layout.py           # pure path functions + year/day validation
    │   ├── pages.py            # cleaning of the initial page; removal of answer paragraphs
    │   ├── examples.py         # shared example store: read, per-part merge, write, rebuild
    │   └── puzzle.py           # CachedPuzzle (subclass of aocd Puzzle)
    └── users/
        ├── models.py           # AocUser.puzzle() returns CachedPuzzle (lazy import)
        ├── _aocd.py            # gateway also exports Page, Example, AocdError, ExampleParserError, load_example_parser
        ├── paths.py            # uses framework.private_files (re-exports kept)
        └── store.py            # JsonStore.write uses framework.private_files

tests/
└── framework/
    ├── private_files/unit/ ...
    └── cache/
        ├── conftest.py         # fake pages, fake site on the loopback server, made-up accounts
        ├── errors/unit/
        ├── layout/{unit,integration,bdd}/
        ├── pages/{unit,integration,bdd}/
        ├── examples/{unit,integration,bdd}/
        └── puzzle/{unit,integration,bdd}/   # isolation, sharing, refresh, permissions
```

**Structure Decision**: One package, `framework.cache`, with four small modules (layout, pages,
examples, puzzle) and one new neutral helper module (`framework.private_files`) extracted from the
user-store code so both packages share atomic private writes without a circular import. Tests mirror the
source tree with `unit/`, `integration/`, and `bdd/` folders as the constitution requires.

## Complexity Tracking

| Violation | Why Needed | Simpler Alternative Rejected Because |
|-----------|------------|-------------------------------------|
| `framework.cache` depends on `framework.users` (aocd gateway, redaction filter, `configure_aocd`); `AocUser.puzzle()` lazily imports `CachedPuzzle` | The gateway `framework.users._aocd` must configure aocd before it is imported; `CachedPuzzle` needs `Puzzle` and `Page` from there | Moving the gateway, `paths.py`, and `redaction.py` to a neutral package is a large refactor of feature 001 for no behaviour gain; revisit when feature 003 (`site`) is planned |
| Overrides of three aocd private methods (`_get_prose` and `_get_examples` as full replacements, `_request_puzzle_page` for the publish step) | aocd offers no public seam for where it reads and writes pages, its own `_get_prose` reads other accounts' folders, and its `_get_examples` reaches the cross-account real-input lookup | Relying on the layout alone would leave aocd issuing a network request on every `examples` call (R-01) and leave the real-input lookup reachable only by accident of the folder depth; forking aocd is forbidden (principle V); guard tests and the version pin contain the risk |
