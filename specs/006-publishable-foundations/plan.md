# Implementation Plan: Foundations for a Publishable Framework

**Branch**: `006-000-publishable-foundations` | **Date**: 2026-11-27 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/006-publishable-foundations/spec.md`

**Note**: Produced by `/speckit-plan`; design only, no code. Tasks come from `/speckit-tasks`.

## Summary

Seven changes make the framework fit to publish. Every function, method, error class and data class of `aoc_framework` accepts positional arguments (the bare `*` and `kw_only=True` go), while the project's own code and tests keep calling by keyword, enforced by a call-site guard that parses calls. Annotations of the public API resolve at run time. An explicit `repair_settings(dry_run=False)` repairs `config.json` (missing, incomplete, unusable, damaged) under the shared lock, keeping every backup and never reporting a value. The terminal and display errors name the operation. The flaky property test is reproduced and made deterministic. The constitution (already 3.0.0) holds the keyword rule, the `tools/` rule and Principle IX. The shutdown snapshot is written by a tested standard-library script in `tools/`.

Technical approach (details in [research.md](research.md)): a scripted, behaviour-neutral signature sweep first, protected by a pin test and the call-site guard, so that every later slice is written against the final rule; then the error wording, the annotations, the repair, and the `tools/` script; the version bump (0.3.0) and the documents close the feature.

## Technical Context

**Language/Version**: Python 3.15 (uv-managed; Ruff target `py315`)

**Primary Dependencies**: none new; runtime `advent-of-code-data`, `aocd-example-parser`, `urllib3` unchanged; the snapshot script uses the standard library only

**Storage**: `config.json` (format unchanged: `contact_email`, `default_wait_limit`, `request_gap`); damaged-file backups `config.json.damaged-<UTC timestamp>[-n]` next to it (new, owner-only); snapshots under the git-ignored `local/session-state/`

**Testing**: pytest with the project marks; pytest-bdd for the repair and error-wording behaviour; hypothesis where it fits; AST-scanner tests on temporary trees plus a scratch mutation driver (not committed) for the call-site guard; temporary git repositories for the snapshot script; loopback only, no network, no real browser

**Target Platform**: Linux (owner's machine)

**Project Type**: library (`aoc_framework`) inside a repository that also holds solutions, helpers and, new, repository tools (`tools/`)

**Performance Goals**: not applicable

**Constraints**: owner-only modes (0700/0600), atomic writes, exclusive lock, no network and no real browser in automated verification, coverage at least 90% (branch) now over `src` and `tools`, Ruff `ALL` with one stated per-folder relaxation, Pyrefly clean, boundary guards of feature 005 green, cache layout, site rules and account rules unchanged for keyword callers

**Scale/Scope**: 201 definitions with keyword-only parameters (error classes included) and 2 keyword-only data classes swept mechanically, and about 60 positional calls to framework names renamed to keywords; 24 modules with `TYPE_CHECKING` imports reviewed; 1 new framework module (`site/repair.py`), 1 new tool (`tools/session_snapshot.py`), 3 new test areas (the public-interface tests in the three package `__init__` folders, the call-site and keyword-only guards in `tests/repository`, `tests/tools`)

## Constitution Check

*GATE: passed before Phase 0; re-checked after Phase 1 design (no change). Checked against constitution v3.0.0.*

| Principle | Result | Note |
|-----------|--------|------|
| I. Installable Framework, Workspace Solutions | Pass | `tools/` is not a package, not built into the distribution and never imported by the framework (guard B1 gains `tools`); the framework still imports only the standard library, itself and its declared dependencies; no new reference outside the tree (the repair works in the data folder only). |
| II. Pinned Toolchain | Pass | No new dependency; Ruff keeps `select = ["ALL"]`; the only relaxation is `PLR0917`, `FBT001`, `FBT002` for `src/aoc_framework/**` with one stated reason (research R-04). |
| III. Typed, Tested Code | Pass | Full annotations; annotations resolve at run time (guard). |
| IV. Secrets and Puzzle Content Stay Out of Git | Pass | The repair reports keys, never values; the snapshot script never reads `aoc-data/` or the glab configuration and scans for token-like text; backups stay in the git-ignored data folder; tests use made-up data. |
| V. Extend aocd, Don't Fork It | Pass | No change to the gateway or to aocd; `CachedPuzzle` keeps aocd's own signatures where it overrides aocd methods. |
| VI. Code Standards | Pass | New rule: keyword calls inside the project (guard C1 to C3), positional-or-keyword parameters in the framework; docstrings state the parameter order; `tools/` held to the same standards. |
| VII. Protected Main, Branch-and-MR Workflow, Branches Retained | Pass | Branch `006-000-publishable-foundations`; each commit and merge request approved separately; nothing deleted. |
| VIII. Testing Standards | Pass | New tests mirror `src` and `tools` (`tests/tools/{unit,integration}`); the guards sit in `tests/repository` (an exempt tree) and the signature pin and annotation tests in the folders that mirror the package `__init__` files (`users/public_api`, `site/package`, `cache/public_api`), so no tree outside the mirror rule is added; BDD for the repair and the error wording; coverage over `src` and `tools` at least 90%. |
| IX. Plan First, Approve Separately | Pass | This plan was approved before any file was written. |

## Project Structure

### Documentation (this feature)

```text
specs/006-publishable-foundations/
├── spec.md
├── plan.md              # this file
├── research.md          # decisions R-01 to R-12
├── data-model.md        # repair report, signature table, guard rules, snapshot layout
├── quickstart.md        # developer commands, flaky-test reproduction, repair and snapshot tries
├── contracts/
│   ├── python-api.md        # changed and new signatures, parameter-order rule
│   ├── repair-settings.md   # repair_settings behaviour, report, backups
│   ├── call-site-guard.md   # rules C1-C3, excluded names, messages, mutation set
│   ├── snapshot-script.md   # tools/session_snapshot.py behaviour and layout
│   └── errors.md            # NotInteractiveError / NoDisplayError / SettingsFileDamagedError wording
├── checklists/requirements.md
└── tasks.md             # from /speckit-tasks (not created here)
```

### Source Code (repository root)

```text
pyproject.toml                  # CHANGED: tools in ruff/pytest/coverage/pyrefly/build-exclude; per-file ignores; version 0.3.0
uv.lock                         # CHANGED: version
CLAUDE.md, README.md            # CHANGED: keyword rule, tools/, repair, Principle IX
docs/working-agreements.md      # CHANGED: Principle IX named
docs/session-handoff.md         # CHANGED: names the script, its place, how to run it

src/aoc_framework/              # CHANGED everywhere by the sweep (no bare *, no kw_only)
├── _about.py                   # CHANGED: VERSION 0.3.0
├── site/repair.py              # NEW: repair_settings, RepairReport, RepairAction
├── site/__init__.py            # CHANGED: lazy exports of the three new names
├── site/errors.py              # CHANGED: SettingsFileDamagedError message points to the repair
├── users/errors.py             # CHANGED: NotInteractiveError(operation), NoDisplayError(operation)
├── users/acquire.py, manual.py # CHANGED: pass the operation name
└── (24 modules)                # CHANGED: run-time imports with justified noqa for annotations

tools/                          # a plain folder of scripts, no __init__.py; Ruff namespace-packages = ["tools"]
└── session_snapshot.py         # NEW: shutdown snapshot (standard library only)

tests/
├── aoc_framework/users/public_api/, aoc_framework/site/package/, aoc_framework/cache/public_api/ (new)   # {unit,integration}: per-package signature table (a constant in the pin test; `users` generalises `test_public_api.py`) and pin, positional-equals-keyword, annotation resolution (shared helpers in aoc_framework/conftest.py)
├── repository/unit/test_no_keyword_only.py        # NEW: no bare * and no kw_only in src/aoc_framework
├── aoc_framework/site/repair/{unit,integration,bdd}/   # NEW
├── repository/unit/test_call_sites.py + callsites.py + excluded_names.py   # NEW: the call-site guard
├── repository/unit/test_tooling_settings.py       # NEW: tools in the settings; framework never imports tools
└── tools/session_snapshot/{unit,integration}/     # NEW
```

**Structure Decision**: no new package; the repair is a new module next to the settings it repairs; repository tooling gets its own root folder `tools/` (constitution 3.0.0) mirrored by `tests/tools`; the guard lives in `tests/repository` because it scans the whole repository.

## Order of the implementation slices (grouped into merge requests by `/speckit-tasks`)

A. Documents (CLAUDE.md, working agreements, README, superseded notes). B. Flaky test (TODO-032) and error wording. C. Call-site guard with the fixes of the positional calls (C3), then the signature sweep with the Ruff settings and the version bump to 0.3.0 (C4a), then the pin tables and recipes (C4b). D. Annotations and the run-time guard. E. `repair_settings`. F. `tools/` script with its settings and tests, then the `session-handoff.md` text. G. Close-out. Each slice is red-green, runs the whole suite, and is committed after approval; `tasks.md` has the commit tags C0 to C9 (C4 split into C4a and C4b) and the merge requests A0 and B to G.

## Complexity Tracking

| Departure | Why Needed | Simpler Alternative Rejected Because |
|-----------|------------|-------------------------------------|
| A per-file Ruff relaxation (`PLR0917`, `FBT001`, `FBT002`) for `src/aoc_framework/**` | Positional-or-keyword parameters everywhere would otherwise trip those rules on about 150 signatures | Per-line `# noqa` is noise; rewriting signatures changes the interface for nothing (clarification Q2) |
| A new root folder `tools/` with its own test tree and settings entries | The snapshot script is repository tooling, not framework and not a solution (owner decision 2026-11-27) | `local/` is git-ignored, so the script would be untracked and untested |
| A scratch (uncommitted) codemod for the sweep | 201 definitions plus classes, no Ruff rule can do it, by hand is error-prone | Hand edits; a committed codemod nobody needs again |
| The call-site guard recognises calls by name | A code scan cannot know an object's type (clarification Q6) | A type-aware checker is a new tool; Pyrefly has no such rule |
