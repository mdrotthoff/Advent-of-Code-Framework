# Implementation Plan: Self-Contained and Installable Framework

**Branch**: `005-000-installable-framework` | **Date**: 2026-11-26 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/005-installable-framework/spec.md`

**Note**: Produced by `/speckit-plan`; design only, no code. Tasks come from `/speckit-tasks`.

## Summary

The framework becomes a self-contained, installable package that also works from a plain copy of its source. Its import name changes from `framework` to `aoc_framework`; the repository's single project file becomes the framework's (`advent-of-code-framework`, built with `uv_build`, only `aoc_framework` inside, MIT licence, declared dependencies `advent-of-code-data`, `aocd-example-parser`, `urllib3`). The package carries its own name and version, so the request identification (`advent-of-code-framework/<version>`) is the same in a checkout, a source copy and an installed package, and a guard keeps the project file and `uv.lock` equal to it. The data folder is chosen by argument, then the variable `AOC_FRAMEWORK_DATA_DIR`, then the checkout's `aoc-data/`, else a clear error. Guard tests (an AST scanner with one typed allow-list file) keep the boundary: no `aoc` or `utils`, no undeclared library, no new read outside the tree. The constitution was already amended to 2.0.0.

Technical approach (details in [research.md](research.md)): rename first (mechanical, full suite as the safety net), then the guards, the identity and version with the project file's name, version and dependencies (guards V1 and B6), the data folder, packaging, the three-situation scenario tests, documents and acceptance Run 6, in four merge requests (the documents first).

## Technical Context

**Language/Version**: Python 3.15 (uv-managed; Ruff target `py315`)

**Primary Dependencies**: runtime `advent-of-code-data` (imported as `aocd`), `aocd-example-parser` (plugin loaded by aocd), `urllib3`; build backend `uv_build` (bundled with uv 0.13.7; the dev-group dependency `uv-build` is the fallback for a newer global uv, so the build runs offline in tests); no other new dependency

**Storage**: none new; runtime data keeps the formats of features 001 to 004; the package itself is a wheel and an sdist under `dist/` (gitignored)

**Testing**: pytest with the project marks (`unit`, `integration`, `bdd`), pytest-bdd for framework modules, hypothesis where it fits, `ast`-based scanner tests on temporary trees, fresh-process integration tests (source copy, unpacked wheel), loopback only, no network; a scratch mutation driver for the guards (not committed)

**Target Platform**: Linux (owner's machine); Bash for the owner's acceptance commands (Run 6)

**Project Type**: library (an installable package, `aoc_framework`) inside a repository that also holds solutions and helpers; no CLI

**Performance Goals**: not applicable

**Constraints**: owner-only modes (0700/0600), atomic writes, keyword-only parameters, no network or real browser in automated verification, coverage at least 90% (branch), Ruff `ALL`, Pyrefly clean, the cache layout, site rules and account rules of features 002 to 004 unchanged for callers in a checkout (except the name part of the identification text)

**Scale/Scope**: 34 source files and 161 test files under the renamed trees (29 and 144 of them with import lines: 122 and 365 import lines) renamed mechanically; about 8 new or rewritten modules and tests; one project-file rewrite; three new documents sections

## Constitution Check

*GATE: passed before Phase 0; re-checked after Phase 1 design (no change). Checked against constitution v2.0.0.*

| Principle | Result | Note |
|-----------|--------|------|
| I. Installable Framework, Workspace Solutions | Pass (the browser probe is named by the 2.1.0 follow-up, T031a, the first commit of merge request B; 2.0.0 merges with merge request A0 before the package exists, an accepted ordering) | One project file describing `advent-of-code-framework`; only `aoc_framework` is built; `aoc` and `utils` stay in the repository; no CLI; the framework imports nothing from `aoc` or `utils` (enforced by the guards). |
| II. Pinned Toolchain | Pass | uv 0.13.7 and Ruff 0.17.4 unchanged; `uv-build` (the backend `uv_build`) is a dev-group dependency pinned by range (`>=0.13.7,<0.14`) and is not one of the forbidden global tools. |
| III. Typed, Tested Code | Pass | Full annotations; a `py.typed` marker is added; testing per VIII. |
| IV. Secrets and Puzzle Content Stay Out of Git | Pass (wording follow-up: constitution 2.1.0, T031a) | Nothing from `aoc-data/`, tokens or puzzle text enters the package or the repository; the sdist excludes them (checked); tests use made-up data. |
| V. Extend aocd, Don't Fork It | Pass | aocd is still reached only through the gateway and unmodified; the identification and throttling rules are unchanged. |
| VI. Code Standards | Pass | Keyword-only parameters, Google docstrings, DRY (the allow-lists live in one file; helpers stay in `aoc_framework`). |
| VII. Protected Main, Branch-and-MR Workflow, Branches Retained | Pass | Branch `005-000-installable-framework` (renamed locally from an unpushed name with the owner's approval; the later merge requests use the branches `005-001` to `005-004`); each commit and the merge request are approved separately. |
| VIII. Testing Standards | Pass | New tests in `tests/aoc_framework/package/{unit,integration}`, `tests/aoc_framework/_about/{unit,integration,bdd}` and the repository-level `tests/repository/{unit,integration}` (documented next to `tests/infra`); marks per folder; BDD scenarios for the identity and data-folder behaviour; no network (the wheel is built offline with `--no-build-isolation`); coverage stays at or above 90%. |

## Project Structure

### Documentation (this feature)

```text
specs/005-installable-framework/
├── spec.md
├── plan.md              # this file
├── research.md          # decisions R-01 to R-14
├── data-model.md        # boundary rule, allow-lists, distribution, identity, data folder
├── quickstart.md        # developer commands and the owner's Run 6 sketch
├── contracts/
│   ├── python-api.md        # renames, additions, changes, removals
│   ├── package-contents.md  # project file keys, wheel and sdist contents
│   ├── boundary-rules.md    # guard rules B1-B6, T1-T2, messages, mutation set
│   └── errors.md            # DataFolderNotFoundError, DataFolderRejectedError, ProjectIdentityError change
├── checklists/requirements.md
└── tasks.md             # from /speckit-tasks (not created here)
```

### Source Code (repository root)

```text
pyproject.toml                  # CHANGED: project name/version/dependencies/licence, [build-system], uv_build settings, dev group
uv.lock                         # CHANGED: regenerated
LICENSE                         # NEW: MIT, "Copyright (c) 2026 David Rotthoff"
README.md                       # CHANGED: build/install/source-copy/data-folder/licence, "Framework boundary"
CLAUDE.md                       # CHANGED: layout, tooling, multi-user lines
docs/working-agreements.md      # CHANGED: version and bump rule
docs/user-acceptance-testing.md # CHANGED: history note, Run 6 cases (UAT-59 to UAT-65)

src/aoc_framework/              # RENAMED from src/framework (git mv)
├── __init__.py                 # CHANGED: __version__
├── _about.py                   # NEW: NAME, VERSION
├── py.typed                    # NEW: typed marker
├── private_files.py
├── cache/  site/  users/       # renamed; changed: site/identity.py, site/errors.py, site/__init__.py (table), users/paths.py, users/errors.py
tests/aoc_framework/            # RENAMED from tests/framework (git mv)
├── _about/{unit,integration,bdd}/    # NEW: tests of the identity constants (Principle VIII: all three kinds)
└── package/
    ├── allowlists.py           # NEW: the one typed allow-list file
    ├── scanning.py             # NEW: the scanning functions shared with tests/repository (loaded by path)
    ├── conftest.py             # NEW: the boundary scanner and the allow-list loader
    ├── unit/                   # NEW: scanner rules on temporary trees and the real source and test trees
    └── integration/            # NEW: source-copy import in a fresh process (-S, explicit PYTHONPATH)
tests/repository/               # NEW: repository-level checks (documented in CLAUDE.md next to tests/infra)
├── conftest.py                 # NEW: loads allowlists.py by path
├── unit/                       # NEW: project file, versions V1, rule B6, old-name and old-text scan
└── integration/                # NEW: build contents and wheel metadata, the shared scenario in three situations
tests/conftest.py               # CHANGED: BDD_ROOT = "aoc_framework"
```

**Structure Decision**: rename the existing package and its mirrored test tree in place; add one small private module for identity; add one new test folder for the boundary and the three situations; no new top-level package.

## Complexity Tracking

| Departure | Why Needed | Simpler Alternative Rejected Because |
|-----------|------------|-------------------------------------|
| The project file carries distribution metadata and a build backend (the repository stops being `package = false`) | The owner asked for an installable package from the one project file (clarification Q5; constitution 2.0.0) | A second project file (workspace member) was rejected by the owner; keeping `package = false` cannot build a wheel |
| `uv-build` (backend `uv_build`) as a dev-group dependency | The wheel must be built offline in tests (no network, Principle VIII); uv 0.13.7 bundles the backend, so the dependency is the fallback for a newer global uv | Building with an isolated build environment fetches the backend over the network |
| Checkout detection narrower than "a project file above the source" | An installed copy inside another project's virtual environment would otherwise pick that project's `aoc-data/` silently | The nearest-ancestor search is simpler but unsafe for the installed case |
| A new test tree `tests/repository` for repository-level checks | The project file, versions, build contents and the three-situation scenario test the repository, not a source module, and must not sit under `tests/aoc_framework` (whose boundary forbids touching the rest of the repository) | Putting them under `tests/aoc_framework/package` contradicts the self-contained rule for those tests; `tests/infra` is for the test tooling itself |
| The identification text changes once in its name part (`advent-of-code` to `advent-of-code-framework`) | Clarification Q1: one rule in all three situations | Keeping the old name needs a second, hard-coded name in the package |
