# Implementation Plan: Account Identity and Sign-In

**Branch**: `004-000-account-identity` | **Date**: 2026-11-23 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/004-account-identity/spec.md`

**Note**: Produced by `/speckit-plan`; design only, no code. Tasks come from `/speckit-tasks`.

## Summary

Local names become handles that match their accounts: an account is created only after its
session has been verified, under a name derived as `<provider>-<account name>`. Two entry
points create or update accounts (`sign_in`, `enter_token`); an explicit `align_user_name`
renames existing entries (the owner's `uat-a` and `uat-b`); listing marks entries that need
sign-in or whose name no longer matches. To remove the half-done window between two files,
tokens, account details and wait limits move into one combined private file
(`accounts.json`) that is changed by one atomic write; the old `tokens.json` and
`users.json` are migrated automatically at the first read and kept untouched as a backup.

Technical approach (details in [research.md](research.md)): a pure naming function and a pure
registration decision function (table-tested), one combined-file class with the migration, the
existing two store classes kept as views over it (so existing callers and about 35 test files
stay valid), shared browser-wait code between `sign_in` and `refresh_token`, a hidden-prompt
`enter_token`, and the removal of `add_user` and `replace_token` from the public interface.

## Technical Context

**Language/Version**: Python 3.15 (uv-managed; Ruff target `py315`)

**Primary Dependencies**: standard library only for the new code (`unicodedata`, `getpass`, `json`, `fcntl`, `re`); existing `advent-of-code-data` through the gateway `framework.users._aocd`; no new dependency

**Storage**: one private JSON file `aoc-data/accounts.json` (mode 0600, replaced atomically under the existing lock file `.tokens.lock`); the legacy `tokens.json` and `users.json` are read once for the migration and then left untouched

**Testing**: pytest with the project's marks (`unit`, `integration`, `bdd`), pytest-bdd scenarios from the spec, hypothesis for the naming rules, time-machine and injected sleepers, loopback only (no network, no real browser, no real terminal prompt)

**Target Platform**: Linux (owner's machine), PowerShell 7 for owner-run acceptance commands

**Project Type**: library (the `framework.users` package inside the uv workspace; not a CLI, not installable: constitution Principle I unchanged)

**Performance Goals**: not applicable (a handful of entries; one file read and at most one atomic write per operation)

**Constraints**: owner-only modes (0700 folder, 0600 files), atomic writes, exclusive lock with a five-second wait, tokens only masked, keyword-only parameters, no network or browser in automated verification, coverage at least 90% (branch)

**Scale/Scope**: a few accounts per owner; about 10 new or changed modules and about 40 test files touched (mostly through unchanged store views)

## Constitution Check

*GATE: passed before Phase 0; re-checked after Phase 1 design (no change).*

| Principle | Result | Note |
|-----------|--------|------|
| I. Workspace, not a package | Pass | No packaging, no CLI; the new code is inside `src/framework/users`. |
| II. Pinned toolchain | Pass | No new dependency; Ruff `ALL` and Pyrefly stay clean (design keeps full annotations). |
| III. Typed, tested code | Pass | Full annotations; testing per VIII. |
| IV. Secrets and puzzle content out of git | Pass | The combined file lives in the gitignored `aoc-data/`; tests use made-up tokens and accounts only. |
| V. Extend aocd, don't fork it | Pass | aocd reached only through the gateway; the one aocd reader of `tokens.json` is its own scraper command, which this project never uses (research R-10). |
| VI. Code standards | Pass | Keyword-only parameters, Google docstrings, DRY (shared wait code, one registration decision function). |
| VII. Protected main, branches retained | Pass | Branch `004-000-account-identity`; each commit and the merge request are approved separately. |
| VIII. Testing standards | Pass | One `unit/` and `integration/` folder per new module, `bdd/` for the framework scenarios, marks per folder, hypothesis for names, no network. |

## Project Structure

### Documentation (this feature)

```text
specs/004-account-identity/
├── spec.md
├── plan.md              # this file
├── research.md          # decisions R-01 to R-11
├── data-model.md        # entities, states, transitions
├── quickstart.md        # developer and owner validation
├── contracts/
│   ├── python-api.md    # public functions, results, removals
│   ├── storage-format.md# accounts.json, migration, modes
│   └── errors.md        # new and reused errors
├── checklists/requirements.md
└── tasks.md             # from /speckit-tasks (not created here)
```

### Source Code (repository root)

```text
src/framework/users/
├── naming.py        # NEW: derive_name (pure)
├── store_core.py    # NEW (moved from store.py): name rules, lock, JsonStore, account record checks; store.py re-exports them
├── legacy.py        # NEW: readers of the two old files (tokens.json, users.json), used by the migration and the old stores
├── registration.py  # NEW: plan_registration (pure decision), result types (Create, ReplaceToken, Adopt, RecordAccount, Refuse, Outcome, Registration, AlignResult)
├── book.py          # NEW: AccountBook (register, rename, remove_entry: each one atomic write)
├── accounts.py      # NEW: Entry, AccountsFile (read, atomic write, migration)
├── manual.py        # NEW: enter_token (hidden prompt)
├── acquire.py       # CHANGED: sign_in; shared browser-wait helper; refresh_token uses one write
├── registry.py      # CHANGED: align_user_name, list_users (new fields), removals of add_user and replace_token
├── store.py         # CHANGED: TokenStore and AccountStore become views over AccountsFile
├── models.py        # CHANGED: none expected beyond the store type
├── errors.py        # CHANGED: four new errors
└── __init__.py      # CHANGED: exports
src/framework/site/settings.py   # CHANGED: reads wait limits through the combined view

tests/framework/users/
├── naming/{unit,integration}/             # NEW
├── registration/{unit,integration}/       # NEW
├── accounts/{unit,integration,bdd}/       # NEW (migration, atomic write, rename, crash cases)
├── manual/{unit,integration,bdd}/         # NEW (enter_token)
├── acquire/ registry/ store/ models/ ...  # CHANGED: adapted; make_user in tests/framework/conftest.py rewritten
tests/framework/site/settings/...          # CHANGED: reads through the combined file
```

**Structure Decision**: extend the existing `framework.users` package and its mirrored test tree; no new package. Pure decision logic (`naming.py`, `registration.py`) is separate from file I/O (`accounts.py`) so the rules in the spec are table-tested without files.

## Complexity Tracking

| Departure | Why Needed | Simpler Alternative Rejected Because |
|-----------|------------|-------------------------------------|
| A read can create `accounts.json` (migration at the first read; feature 001 said reads never change files) | Owner decision in the clarifications: the existing entries must become the combined file without a separate step | An explicit migration command was rejected by the owner; the old files are kept untouched, nothing is deleted, and a lock timeout falls back to reading the old files (research R-03) |
| Two store classes kept as views over one file | Keeps every caller and about 35 test files valid; the cross-field operations get one class (`AccountBook`) | Replacing both classes with one would rewrite most of the user and site tests for no behavioural gain |
