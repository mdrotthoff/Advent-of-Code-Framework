# Implementation Plan: The Testing Standard

**Branch**: `013-000-testing-standard` | **Date**: 2026-12-12 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/013-testing-standard/spec.md`

**Note**: Produced by `/speckit-plan`; design only, no code. Tasks come from `/speckit-tasks`. This plan covers the whole feature, from the standard to the close-out, as 24 branches (013-000 to 013-023).

## Summary

The repository gets one testing standard, the root `PYTEST.md`, referenced by `CLAUDE.md` and by constitution 4.0.0, and its whole test tree is brought into line with it. The work is done in six phases (A to F) that follow the six user stories: adopt the standard, build the guards (marks, style, coverage scope, removal of the four `aoc` and `utils` tests), restructure (one flat `tests/infrastructure/`, shared fixtures in `tests/support/`, the 35 BDD files in `tests/bdd/<NNN-slug>/`), retrofit every package (docstrings, labelled Arrange/Act/Assert comments, annotations) one merge request per package, write the behavior files with a guard, and close out. No package code changes and there is no release.

Technical approach (details in [research.md](research.md)): everything is a ratchet. A guard plus a legacy list (per file, only shrinking) enforces the docstring and label rules; Ruff's own per-package ignores enforce annotations and docstrings, and each retrofit merge request deletes one line of them; the root marker rule is extended first, with a transitional allowance that the BDD move removes; the behavior-file guard reads the module list from the file system and has its own shrinking legacy list. Every moved guard is proved by a mutation (a deliberate violation must fail), because a guard that moves can silently scan less.

## Technical Context

**Language/Version**: Python 3.15 (uv-managed; Ruff target `py315`)

**Primary Dependencies**: none new; the guards use the standard library (`ast`, `tokenize`, `tomllib`, `pathlib`) and the existing pytest plugins; the behavior files are written by the tracked skill `extract-python-behavior`

**Storage**: tracked text files: `PYTEST.md`, `behavior/**/*.md`, two legacy lists (TOML) under `tests/infrastructure/`, the specification documents; no runtime data

**Testing**: pytest with the project marks (extended by this feature); guards in `tests/infra` until the folder merge, then in `tests/infrastructure`; coverage gate 90% over `src/aoc_framework` and `tools` (after the scope change)

**Target Platform**: Linux (owner's machine and the GitLab runner image)

**Project Type**: library (`aoc_framework`) inside a repository that also holds solutions, helpers and repository tools

**Performance Goals**: the full suite stays about 25 seconds; each AST guard reads about 250 files in under 2 seconds

**Constraints**: no change under `src/aoc_framework`; no version bump; the suite, Ruff, Pyrefly, the coverage gate and the staged history audit pass at every commit; tests first; branches only through `/gl-branch`, never deleted; one merge request per branch, approved separately; owner-only steps (merge, audit, mirror push) recorded only from the owner's report; no assertion weakened by the retrofit

**Scale/Scope**: 1,528 in-scope test functions plus 8 to remove (about 560 not fully annotated, none with a docstring or labels), 35 feature files, 22 guard files (181 test functions, 279 collected items today, growing by the guards this feature adds), 41 in-scope modules, 4 test files removed, 24 branches

## Constitution Check

*GATE: passed before Phase 0 and re-checked after Phase 1 design. Checked against constitution v3.3.0; the amendment to 4.0.0 is a planned slice (branch `013-001`), not a violation.*

| Principle | Result | Note |
|-----------|--------|------|
| I. Installable Framework, Workspace Solutions | Pass, with a wording amendment | No source or package change; `src/aoc` and `src/utils` stay (their tests are removed). Principle I says the framework's tests under `tests/aoc_framework` follow the boundary; 4.0.0 names every tree that does (`tests/aoc_framework`, `tests/bdd`, `tests/support`), because the BDD files and shared fixtures move out of `tests/aoc_framework`. |
| II. Pinned Toolchain | Pass | No new dependency, no new tool; Ruff keeps `select = ["ALL"]` and loses test-only ignores. |
| III. Typed, Tested Code | Pass | Strengthened: annotations become mandatory on tests as well. |
| IV. Secrets and Puzzle Content Stay Out of Git | Pass | No token or puzzle text; the staged audit runs on every commit and the full audit before the mirror push. |
| V. Extend aocd, Don't Fork It | Pass | No change. |
| VI. Code Standards | Pass, with an exception to record | The labelled Arrange/Act/Assert comments are structural labels, not explanatory comments; the exception is written into Principle VIII and `CLAUDE.md` (spec FR-006). Keyword calls, docstrings and DRY apply to the new guards. |
| VII. Protected Main, Branch-and-MR Workflow, Branches Retained | Pass | 24 branches `013-000-…` to `013-023-…`, each with its own approved commits and merge request; nothing is deleted. |
| VIII. Testing Standards | **Amended in this feature** | 3.3.0 fixes the three kind marks, the `tests/infra` and `tests/repository` exemptions, `bdd/features/` folders inside the module trees, and "shared fixtures live in `conftest.py`". 4.0.0 replaces these with a pointer to `PYTEST.md`, keeps the no-network, test-first, parallel and 90% rules and the naming convention, and states the exemption of `src/aoc` and `src/utils`. The naming convention changes (`test_<unit>_<behavior>` becomes `test_<callable>_<condition>_<expected>`) and the coverage wording changes to `src/aoc_framework` and `tools/`. A **transitional clause** exempts every row still open in the Transition status table (legacy lists, per-package Ruff lines, the old folders and coverage option, the new trees until they exist) until the close-out branch deletes it (version 4.0.1), so reviewers can check every merge request against the constitution while the transition lasts. The version is MAJOR because Principle VIII is redefined; the Sync Impact Report goes into the commit text, not the file; the label exception sits beside Principle VI. |
| IX. Plan First, Approve Separately | Pass | This feature's plan was approved before any file was written; each later branch is planned and approved first. |
| Additional Constraints | Pass | Publishing and the mirror are unchanged; the mirror push happens once, at close-out. |

## Project Structure

### Documentation (this feature)

```text
specs/013-testing-standard/
├── spec.md
├── plan.md              # this file
├── research.md          # decisions R-01 to R-16
├── data-model.md        # test file, marks, legacy lists, spec folder, behavior file, branch
├── quickstart.md        # how to check each rule, per phase
├── contracts/
│   ├── test-layout.md        # the target tree and the 35-file BDD mapping
│   ├── marker-rules.md       # the marks, where each is allowed, the options
│   ├── test-style-rules.md   # docstring, labels, annotations, the guard and the Ruff ratchet
│   └── behavior-files.md     # scope, format, the guard, the rule of work
├── checklists/
│   └── requirements.md
└── tasks.md             # created by /speckit-tasks
```

### Source Code (repository root)

```text
PYTEST.md                                        # new: the standard (branch 013-001)
CLAUDE.md                                        # reference to PYTEST.md; Layout and Testing shrink
.specify/memory/constitution.md                  # 4.0.0 (Principle VIII)
pyproject.toml                                   # marks, options, coverage scope, per-package Ruff ignores
tests/conftest.py                                # kind marks, stacking marks, --run-debug / --run-all
tests/aoc_framework/ ...                         # stays; the bdd/ folders leave; retrofit in place
tests/tools/ ...                                 # stays; retrofit in place
tests/bdd/<NNN-slug>/                            # new: 6 spec folders, 35 feature files and their tests
tests/support/                                   # new: fixtures shared by more than one tree
tests/infrastructure/                            # new: tests/repository + tests/infra, flat; the two legacy lists
behavior/src/aoc_framework/**, behavior/tools/** # new: 41 behavior files
tools/history_audit.toml                         # path entries added (old entry kept)
tests/aoc/, tests/utils/                         # removed (four files)
```

**Structure Decision**: no new tool script and no new dependency; the guards are test files in the infrastructure tree, using the existing `repository_root` and `tracked_text_files` fixtures. The legacy lists are TOML files read with `tomllib`. The one-off move script lives in the git-ignored `local/` and is never committed.

## Branches (all of feature 013)

Numbers are the intended order; `/gl-branch` assigns the real ones when each branch is created. Each branch is planned (plan, approval) when it starts; the detail of every one is in [tasks.md](tasks.md).

| Phase | Branch | Content | Depends on |
|-------|--------|---------|------------|
| A | `013-000-testing-standard` | This specification, design and tasks (docs only) | none |
| A | `013-001-adopt-standard` | `PYTEST.md`, constitution 4.0.0, `CLAUDE.md`, guards on the documents | 000 |
| B | `013-002-remove-example-tests` | Remove the four `aoc` and `utils` tests; coverage scope narrowed; guard | 001 |
| B | `013-003-markers` | Marks, `--run-debug` / `--run-all`, extended root rule | 001 |
| B | `013-004-test-style-guard` | The style guard, its legacy list (with a recorded maximum), per-package Ruff lines (`D101` included, residual rule) | 002, 003 |
| C | `013-005-infrastructure-tree` | `tests/repository` + `tests/infra` into `tests/infrastructure/` | 003, 004 |
| C | `013-006-shared-support` | `tests/support/` (fixtures with `__all__`, steps without, `isolation.py` for the autouse fixtures); the moved fixtures are documented and annotated | 005 |
| C | `013-007-bdd-move` | The 35 BDD files to `tests/bdd/`; per-spec conftests; transitional ignore; boundary guard scans `tests/bdd` and `tests/support` with keys relative to `tests/`; audit entries added; **owner checkpoint audit after the merge** | 006 |
| D | `013-008-retrofit-small-packages` | `_about`, `private_files`, `package` (58 tests) | 004, 007 |
| D | `013-009-retrofit-cache` | `cache` (215 tests) | 008 |
| D | `013-010-retrofit-site` | `site` (217 tests) | 008 |
| D | `013-011-retrofit-users-a` | `store`, `registry`, `store_core`, `legacy`, `book`, `_aocd` (184) | 008 |
| D | `013-012-retrofit-users-b` | `paths`, `plain_browser`, `acquire`, `browser` (179) | 008 |
| D | `013-013-retrofit-users-c` | `accounts`, `errors`, `models`, `registration`, `manual`, `redaction`, `public_api`, `naming` (191) | 008 |
| D | `013-014-retrofit-tools` | `tests/tools` (303 tests) | 008 |
| D | `013-015-retrofit-infrastructure` | the non-compliant guard test files (181 test functions at the start; guards added by 001 to 007 are written compliant) | 007 |
| D | `013-016-retrofit-bdd` | the BDD step functions (docstrings and annotations only) | 007 |
| E | `013-017-behavior-guard` | The behavior-file guard and its legacy list | 015 |
| E | `013-018-behavior-users` | Behavior files for `users` modules | 017, 011, 012, 013 |
| E | `013-019-behavior-users-stores` | Behavior files for the `users` modules accounts, book, store_core, store, registry, acquire, plain_browser | 018 |
| E | `013-020-behavior-cache-site-core` | `cache`, `site`, `private_files`, `_about`, the `__init__` files | 017, 008, 009, 010 |
| E | `013-021-behavior-tools` | Behavior files for the 5 `tools/` modules | 017, 014 |
| F | `013-022-close-out` | Strict guards, no transition notes, transitional clause deleted (4.0.1), status Implemented | all |
| F | `013-023-record-close-out` | After the owner's final audit and the mirror push: ticks and the record of the owner-only steps | 022 |

Retrofit branches 009 to 014 are independent of each other and can be taken in any order after 008; the order shown is by size. No branch changes a file under `src/aoc_framework`.

## Risks

| Risk | Handling |
|------|----------|
| A moved guard reads files at a fixed depth and silently scans less | Fix every `parents[N]`; prove each moved guard by a mutation (a deliberate violation must fail) before merging |
| The framework-boundary scanner (rules T1, T2) misses the new `tests/bdd` | Extend it in the BDD-move branch, tests first, with a mutation check |
| Fixtures moved from a parent conftest change scope or visibility | Move the behavior unchanged (only documented and annotated), register by import, full suite; BDD move only after the fixtures are in `tests/support/`; autouse isolation fixtures are inventoried and a guard fails if one is not registered for `tests/bdd` |
| A shared BDD step exported by name or `__all__` is not found by pytest-bdd | Step modules have no `__all__` and are registered by a star import; a mutation proof shows a moved step is still found; step texts registered together are unique |
| The history audit does not follow renames | Reviewed path entries are added for the moved BDD files with private terms and, if found, for `behavior/`; the old `test_project_file.py` entry stays |
| The Ruff ratchet is red at a merge (moved files, uncovered conftests) | The per-package lines are complete only when `ruff check .` gives today's result; a transitional `tests/bdd/**` ignore until the BDD retrofit |
| The boundary scanner raises or scans less after the move | Keys relative to `tests/`, roots `tests/aoc_framework`, `tests/bdd`, `tests/support`; mutation proofs in a BDD file and in `tests/support` |
| A retrofit changes an assertion unseen | The no-weakening proof (spec FR-032) in every retrofit merge request |
| The history audit flags a moved path | A new entry is added (the old stays) in the same branch; the staged audit runs before every commit |
| The retrofit weakens an assertion | Collected count and coverage unchanged; review the diff of each package; no expected value is edited |
| Coverage falls when `src/aoc` and `src/utils` lose their tests | The scope change and the removal land in one branch |
| Pyrefly checks `tests`; typed parameters surface new type errors | A reasoned `# pyrefly: ignore[...]` comment (comments are not in the AST proof); a needed body change is listed in the merge request |
| The gate uses the global Ruff and Pyrefly while CI pins other versions | The gate also runs the pinned `ruff@0.17.6` and `pyrefly@1.5.2` of `.gitlab-ci.yml` |
| Moved fixtures clash: two `fake_clock`, duplicate `people`, `users`, `results`; a plain re-export is deleted by `ruff --fix` | The shared-support branch renames one `fake_clock`, merges the copies once (the one recorded body change) and re-exports by star import with `noqa: F403`; the moved steps get a `tests/support/steps/**` Ruff line |
| A behavior test cannot be shown red, or exposes a defect | Red by a local mutation; a defect row is a strict `xfail` with its issue |
| A legacy list grows | The guards fail for an entry that is not shrinking and for an unlisted failure |
| 24 merge requests are slow to review | Mechanical, package-sized, one rule each; a failing guard says what to fix |

## Complexity Tracking

| Item | Why needed | Simpler alternative rejected because |
|------|------------|--------------------------------------|
| Two legacy lists (style, behavior) | The rules cannot be true on day one without a 1,528-test rewrite in one merge request | A single large merge request is unreviewable |
| `tests/support/` besides conftests | Conftest scope stops at its folder; 29 of the 35 BDD files need fixtures defined under `tests/aoc_framework/` | Copying fixtures breaks DRY; a root conftest of 1,600 lines is unreadable |
| Per-package Ruff ignores during the transition | Ruff cannot ratchet per file otherwise | A custom annotation scanner duplicates Ruff |
