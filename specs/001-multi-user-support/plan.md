# Implementation Plan: Multi-User Support

**Branch**: `001-000-multi-user-support` | **Date**: 2026-11-07 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/001-multi-user-support/spec.md`

## Summary

Add named Advent of Code users to the aocd extension layer (`src/framework/users/`). Each user has a
private token, a recorded account identity (sign-in provider, account name, account id), and a data
area that aocd already keys by account id. Every call names the user explicitly; there is no default
user and no use of `AOC_SESSION` or aocd's token file. Tokens live in an owner-only
`aoc-data/tokens.json` guarded by an exclusive lock and atomic replacement. A missing or expired
token raises an error naming `refresh_token(name=...)`, an explicit, interactive-only assisted login
that opens an ordinary Firefox window (originally driven by Selenium, see the note below) while
the owner signs in, reading only the `session` cookie. Upstream `advent-of-code-data` stays unmodified: we configure it (data directory, memo
priming, log redaction) and wrap its `Puzzle` and `User` classes. See [research.md](research.md) for
the verified library facts and decisions.

## Technical Context

**Language/Version**: Python 3.15 (uv-managed, non-installable workspace)

**Primary Dependencies**: `advent-of-code-data` 2.2.0 (aocd, extended not modified); `selenium` 4.52.x (originally added for the assisted login; removed in 001-007, see the note at the end of this plan)

**Storage**: Local files under the gitignored `aoc-data/`: `tokens.json` (name to token), `users.json` (name to recorded account details), `.tokens.lock`; aocd's per-account data folders (`<account id>/`)

**Testing**: pytest with unit, integration and bdd (pytest-bdd) per module under `tests/framework/users/<module>/`; pytest-socket (loopback only), pytest-httpserver, hypothesis, time-machine, pytest-mock; coverage >= 90% (branch)

**Target Platform**: Linux/macOS (POSIX `fcntl` locking and file modes); Windows is out of scope

**Project Type**: Library code inside a workspace (`src/framework/users`), no CLI

**Performance Goals**: Not performance sensitive; user operations are local file reads and writes, completing well under a second

**Constraints**: No network in automated tests; tokens never in logs, errors, `repr`, output, or git; add and replace never contact Advent of Code (FR-008); refresh only in an interactive terminal with a display; lock timeout 5 s; sign-in wait 300 s by default

**Scale/Scope**: A handful of users per workspace (tens at most), one token file, one process at a time in practice

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.* Checked against constitution v1.2.0.

| Principle | Assessment | Status |
|-----------|------------|--------|
| I. Workspace, not a package | Code goes in `src/framework/users/`; tests mirror it under `tests/framework/users/` | Pass |
| II. Pinned toolchain | Python 3.15, uv, global Ruff `ALL`, Pyrefly, pytest; no tool added as a dependency. `selenium` is a runtime dependency: it needs justification (assisted login, in research.md) and listing in the constitution's constraints (task T-CONST below) | Pass, with task |
| III. Typed code | Full annotations; Pyrefly clean | Pass |
| IV. Secrets stay out of git | All runtime data in `aoc-data/` (gitignored); tokens masked everywhere; `aoc-data/` forced to mode 0700 | Pass |
| V. Extend aocd, do not fork it | Upstream unmodified; configuration (env vars, module-constant patching, memo priming) and wrapping only (see Complexity Tracking) | Pass, justified |
| VI. Code standards | PEP 8, docstrings, keyword-only parameters, DRY (one aocd gateway module, one redaction helper, one error base) | Pass |
| VII. Protected main, branches retained | Feature branch `001-000-multi-user-support`; MR into `main`; every commit and the MR presented for approval; no branch deleted | Pass |
| VIII. Testing standards | Unit, integration and bdd tests per module, marks match folders, no network, coverage >= 90%, tests first, xdist/random safe | Pass |

**Post-design re-check (after Phase 1)**: unchanged. The design adds no package, no CLI, and no
tool dependency. The one new runtime dependency (`selenium`) is isolated to `acquire.py`'s default
driver factory.

## Project Structure

### Documentation (this feature)

```text
specs/001-multi-user-support/
├── plan.md              # This file (/speckit-plan command output)
├── research.md          # Phase 0 output
├── data-model.md        # Phase 1 output
├── quickstart.md        # Phase 1 output
├── contracts/           # Phase 1 output (python-api.md, storage-format.md, errors.md)
├── checklists/
│   └── requirements.md  # Spec quality checklist (/speckit-specify)
└── tasks.md             # Phase 2 output (/speckit-tasks command - NOT created by /speckit-plan)
```

### Source Code (repository root)

```text
src/framework/
├── __init__.py                 # existing
└── users/
    ├── __init__.py             # public API re-exports (registry functions, errors, AocUser)
    ├── _aocd.py                # the only module that imports aocd (configures it first)
    ├── errors.py               # error taxonomy, token masking in messages
    ├── redaction.py            # logging.Filter masking registered tokens; mask_token()
    ├── paths.py                # aoc-data location, configure_aocd(), 0700 enforcement
    ├── store.py                # TokenStore (tokens.json) and AccountStore (users.json): lock, atomic write
    ├── models.py               # AccountDetails, AocUser (puzzle(), data_dir)
    ├── registry.py             # add/replace/remove/list/get/check, guard_dead_token
    └── acquire.py              # refresh_token (assisted login), default Firefox driver factory

tests/framework/users/
├── errors/        {unit,integration,bdd}/
├── redaction/     {unit,integration,bdd}/
├── paths/         {unit,integration,bdd}/
├── store/         {unit,integration,bdd}/
├── models/        {unit,integration,bdd}/
├── registry/      {unit,integration,bdd}/
├── acquire/       {unit,integration,bdd}/
├── _aocd/         {unit,integration,bdd}/
├── public_api/    {unit,integration}/       # __init__.py re-exports; no behaviour, no BDD
└── (bdd/features/*.feature beside the step modules, one feature per module's spec scenarios)
```

**Structure Decision**: One package, `framework.users`, one concern per module, matching the layout
fixed by constitution Principle I. `_aocd.py` is a single gateway so that aocd is never imported
before it is configured (see research.md R-02). Test directories mirror modules; a module without
meaningful behaviour for a test type still gets that folder only when it has tests of that type,
except that every non-empty module has both unit and integration tests and `bdd` tests where it
implements a spec scenario (Principle VIII).

## Complexity Tracking

| Violation | Why Needed | Simpler Alternative Rejected Because |
|-----------|------------|-------------------------------------|
| Patching aocd module-level constants and the `User._token2id` class attribute at run time (Principle V "extend, do not fork") | aocd reads its data directory once at import, copies it by value into three modules, and keeps a class-level id memo; per-project `aoc-data/` and token-free caches require redirecting them | Setting only environment variables works only before the first aocd import, which tests and long sessions cannot guarantee; forking or editing aocd is forbidden |
| POSIX-only locking (`fcntl.flock`) | A correct exclusive lock with a timeout is required by FR-006 | A pure-Python lock file without OS locking can leave stale locks after a crash; a third-party lock package adds a dependency for one call |
| New runtime dependency `selenium` | Assisted login is the only supported way to obtain a token (spec Story 3) | Reading the browser cookie store or a paste flow were rejected by the owner; `playwright` downloads its own browsers and needs a C-extension dependency not yet built for Python 3.15 |

## Implementation Tasks Outside the Source Tree (for `/speckit-tasks`)

- **T-CONST**: constitution amendment to v1.3.0 via `/speckit-constitution`: add `selenium` to the approved dependencies in Additional Constraints with its justification. Separate commit, presented for approval first.
- **T-DEP**: `uv add selenium` (`pyproject.toml`, `uv.lock`); verify it resolves on Python 3.15 or stop and report. Separate commit.
- **T-DOC**: short usage note in `README.md` and `CLAUDE.md` (explicit user, refresh flow, no default user). Last commit.

## Update 2026-11-08 (branch 001-007-remove-selenium)

The Selenium automated login was removed: Google refuses automated browsers (issue #2), the plain Firefox window works with every provider, and the automated path needed a downloaded third-party driver and could not be tested automatically. The constitution was amended to v1.4.0 (no approved `selenium` dependency), the dependency left `pyproject.toml` and `uv.lock`, and `acquire.py` no longer has a default driver factory beyond `plain_firefox_factory`. The Technical Context, Constitution Check and Complexity Tracking lines above describe the original design and are kept as history; `tasks.md` is likewise the record of what was built at the time.
