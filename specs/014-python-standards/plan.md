# Implementation Plan: Python Standards, Skills and Cleanup

**Branch**: `014-000-python-standards` | **Date**: 2026-12-13 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/014-python-standards/spec.md`

**Note**: Produced by `/speckit-plan`; design only, no code. Tasks come from `/speckit-tasks`. This plan covers the whole feature, from the specification to the close-out, as 19 branches (014-000 to 014-018). The local drafts (`local/PYTHON-implement.md`, `local/PYTHON-local.md`, `local/LOGGING-local.md`, `local/python-skill/`, `local/pytest-skill/`) are the source material and are not committed.

## Summary

The framework moves from "Python 3.15 only" to Python 3.13, 3.14 and 3.15 (floor 3.13). The repository gets two new root standards, `PYTHON.md` and `LOGGING.md`, enforced by guards; two project-agnostic skills (`python`, and an enhanced `pytest` that absorbs behavior extraction as `/pytest extract-behavior`) replace the old `extract-python-behavior` skill; plugins the project does not need are switched off in the tracked `.claude/settings.json` in the same change, so VS Code restarts once; `src/aoc` and `src/utils` are removed while the import-boundary guards stay; existing production code and tests are audited three times (A0, A1, A2) and remediated by tree; one MINOR release, 0.6.0, closes the feature.

Technical approach (details in [research.md](research.md)): every rule is introduced red first. A guard is written, shown failing on the current tree (or by a local mutation), and only then does the rewrite that satisfies it land, in the same branch. Mechanical rewrites (newer syntax, import sections, class layout) are scripted, applied per tree (package and tools, then tests) and proved by the full suite on all three versions and by an AST comparison that shows no assertion or behavior changed. Judgment findings are never fixed during an audit; the owner decides each one (fix, accept with a recorded reason, defer).

## Technical Context

**Language/Version**: Python 3.13, 3.14, 3.15 (uv-managed; development default stays 3.15). Ruff `target-version` becomes `py313` (the floor) in branch 014-004, because `ruff format` at `py314` or `py315` rewrites `except (A, B):` to the unparenthesized form; Pyrefly `python-version` is passed per version.

**Primary Dependencies**: none new. The guards use the standard library (`ast`, `tokenize`, `tomllib`, `pathlib`, `re`) and the existing pytest plugins. The skills are Markdown only.

**Storage**: tracked text files only: `PYTHON.md`, `LOGGING.md`, the skills, `.claude/settings.json`, `behavior/**/*.md`, the audit tables of this feature. Git-ignored: `python/` (interpreters), `coverage/py313`, `coverage/py314`, `coverage/py315`.

**Testing**: pytest with the project marks; the new guards are `infrastructure` tests in `tests/infrastructure/`; coverage gate 90% over `src/aoc_framework` and `tools/` on each version; tests first with a recorded red step.

**Target Platform**: Linux (the owner's machine and the GitLab runner images `python:3.13-bookworm`, `python:3.14-bookworm`, `python:3.15-bookworm`).

**Project Type**: library (`aoc_framework`) plus repository tools, tests and documents; after branch 002 no solutions or helper modules.

**Performance Goals**: the full suite stays near its current time per version (about 25 seconds, `-n auto`); each AST guard reads about 330 files in under 2 seconds.

**Constraints**: no behavior change in any rewrite; the suite, Ruff, Pyrefly, the coverage gate and the staged history audit pass at every commit; 88 columns, Google docstrings, keyword calls of `aoc_framework` stay; no token, e-mail or host name in any commit or command; branches only through `/gl-branch`, never deleted; one merge request per branch, approved separately; owner-only steps (merge, history audit, mirror push, tag, publish, release files) recorded only from the owner's report.

**Scale/Scope** (measured by audit A0, task T009, `audit-baseline.md`; AST-based counts, so text inside strings is not counted): `src/aoc_framework` 36 files, 22 `lazy` import lines, 19 modules needing `from __future__ import annotations` (18 with a `TYPE_CHECKING` block, plus `site/submission.py`, whose dataclass annotates itself), 3 broad `except`, 2 `type: ignore`, 2 `Any`; `tools/` 5 files, 5 `lazy` lines, 0 `TYPE_CHECKING` modules, 2 broad `except`; `tests/` 293 files, 178 `lazy` lines, 132 `TYPE_CHECKING` modules, 14 broad `except`, 26 `type: ignore`, 164 `Any` references plus 31 `Any` imports, 0 `print` calls; 7 `log = logging.getLogger(__name__)` lines plus `redaction.py:127` (a `getLogger` of another name); 11 WARNING calls; 2,915 tests at 100% coverage. 19 branches.

## Constitution Check

*GATE: passed before Phase 0 and re-checked after Phase 1 design. Checked against constitution 4.0.1; the amendments are planned slices, not violations.*

| Principle | Result | Note |
|-----------|--------|------|
| I. Installable Framework, Workspace Solutions | Pass, with an amendment (4.1.0, branch 014-002) | Today Principle I says source lives in exactly three packages (`aoc`, `aoc_framework`, `utils`). Removing `src/aoc` and `src/utils` makes that wording false, so the same branch amends it to one package plus `tools/` (4.1.0, MINOR: guidance materially changes). The self-containment and boundary rules stay; the boundary guards keep forbidding `aoc`, `utils` and `tools` imports. |
| II. Pinned Toolchain | Pass, with an amendment (4.2.0, branch 014-004) | "Python 3.15 is managed with uv" becomes the three supported versions with 3.15 as the development default. Ruff and Pyrefly stay global installs; nothing is added to the dependencies. |
| III. Typed, Tested Code | Pass | Unchanged; the audits check annotations against the skills' checklists. |
| IV. Secrets and Puzzle Content Stay Out of Git | Pass | The new logging guard (L-3) forbids a token in a log call; the staged history audit runs on every commit and the full audit before the mirror push. |
| V. Extend aocd, Don't Fork It | Pass | No change; the logger rename and the package logger concern `aoc_framework` only. |
| VI. Code Standards | Pass, with three amendments of the four of this feature (4.1.0 DRY bullet in 014-002, the structural-comment exception in 014-008, the pointer in 014-016) | In 014-008 a small amendment states that the section comments of guards G-1 and G-2 are structural labels, an exception to the "why, not what" comment rule beside Arrange/Act/Assert. In 014-016 one pointer sentence is added: code MUST follow `PYTHON.md` and `LOGGING.md`, restating no rule (clarify answer). The DRY bullet that names `src/utils` is reworded in 4.1.0. Keyword calls, docstrings and DRY apply to the new guards. The version number of the pointer amendment is the next free version after the earlier amendments, decided with the owner in that branch. |
| VII. Protected Main, Branch-and-MR Workflow, Branches Retained | Pass | 19 branches `014-000-…` to `014-018-…`, each with its own approved commits and merge request, label Feature-014; nothing is deleted. |
| VIII. Testing Standards | Pass, with wording amended in 4.1.0 (branch 014-002) | The sentence that exempts `src/aoc` and `src/utils`, and the phrase that `aoc` and `utils` do not use BDD, go with the folders. Guards are infrastructure tests; tests first; the old skill named by two guards is changed tests first (branch 001). Coverage wording is unchanged by this feature except that the gate runs on each version. |
| IX. Plan First, Approve Separately | Pass | The whole Spec Kit sequence of branch 000 (specify, clarify, plan, checklist, tasks, analyze) is planned and approved step by step; every later branch is planned and approved on its own. |
| Additional Constraints | Pass, with the 4.2.0 wording (branch 014-004) | "MUST support Python 3.15" and "Ruff target py315" become "3.13 to 3.15" and `py313`. The approved dependency list, publishing and mirror rules are unchanged; the publish job runs once, not per version. |
| Development Workflow | Pass | The Spec Kit sequence lists specify, plan, tasks, implement; this feature also runs clarify, checklist, analyze, constitution and converge, which the sequence does not forbid. |

Post-design re-check (after Phase 1): no new violation. Complexity Tracking below lists the two items worth a justification.

## Project Structure

### Documentation (this feature)

```text
specs/014-python-standards/
├── spec.md
├── plan.md                    # this file
├── research.md                # decisions R-01 to R-16
├── data-model.md              # entities and rules
├── quickstart.md              # runnable validation, branch by branch
├── contracts/
│   ├── guards.md              # G-0, G-1, G-2, L-1 to L-3: input, pass condition, message
│   ├── version-check.md       # the documented per-version command and the CI matrix
│   ├── skill-invocation.md    # /pytest extract-behavior and automatic skill use
│   └── plugin-settings.md     # the settings file and the one restart
├── checklists/
│   ├── requirements.md        # from /speckit-specify and /speckit-clarify
│   └── standards.md           # from /speckit-checklist (next step)
├── tasks.md                   # from /speckit-tasks
├── audit-baseline.md          # A0, from branch 000; holds the section "WARNING levels"
├── audit-a1.md                # A1 (014-012)
└── audit-a2.md                # A2 (014-016); holds the section "Collected tests per branch"
```

### Source Code (repository root)

```text
PYTHON.md                      # new (branch 016)
LOGGING.md                     # new (branch 016)
PYTEST.md                      # updated: skill name, pointer to the skill's bdd reference
CLAUDE.md                      # links, skills, enabled plugins, layout, python/ folder
README.md, docs/               # layout and version wording
CHANGELOG.md                   # 0.6.0 entry (branch 017, by tools/release.py)
pyproject.toml, uv.lock        # requires-python, classifiers, Ruff and Pyrefly targets, coverage paths
.gitlab-ci.yml                 # three-version matrix for lint and test; publish once
.gitignore                     # /python/, coverage/ already ignored
.claude/
├── settings.json              # plugin switches (branch 001)
└── skills/
    ├── python/                # new, project-agnostic (branch 001)
    ├── pytest/                # replaced by the enhanced skill (branch 001)
    └── extract-python-behavior/   # removed (branch 001)
src/aoc_framework/             # syntax, import sections, class layout, logger, NullHandler, remediation
src/aoc/, src/utils/           # removed (branch 002)
tools/                         # syntax, import sections, class layout, remediation
tests/
├── infrastructure/            # new guards and their shared helper source_scanner.py (with test_source_scanner.py); guards that named the old skill or folders change first
├── aoc_framework/, tools/     # syntax, import sections, remediation
└── bdd/, support/             # syntax, import sections, remediation
behavior/                      # re-run for each module a branch changes
python/                        # git-ignored interpreters 3.13, 3.14, 3.15
coverage/py313, py314, py315   # git-ignored reports
```

**Structure Decision**: no new package and no new tool. The guards live in `tests/infrastructure/` next to the existing repository-level checks; the per-version check is a documented command (clarify answer), so `tools/` gains no file. After branch 002 `src/` holds `aoc_framework` only.

## Branch plan

One merge request per branch, label Feature-014. "Command" is the Spec Kit or project command that does the work of that branch. Every branch follows the routine of `local/PYTHON-implement.md` section 4: plan first and approve, `/gl-branch`, tests first with a recorded red step, the gate, an approved commit message, `/gl-mr`, the owner merges, `/gl-sync`.

| Branch | Goal | Command | Notes |
|---|---|---|---|
| 014-000 `python-standards` | Specify, clarify, plan, checklist, tasks, analyze, baseline audit A0 | `/speckit-specify`, `-clarify`, `-plan`, `-checklist`, `-tasks`, `-analyze` | documents only; the audit file `audit-baseline.md` |
| 014-001 skills and plugins | The two skills are in force, the old skill is gone, plugins off, one restart | `/speckit-implement` (tasks of branch 014-001) | guards that named the old skill or name changed red first; copy `local/python-skill/` and `local/pytest-skill/`; `git rm` the old skill; settings; restart; verify the lists |
| 014-002 remove solutions and helpers | The repository is the framework, tools, tests and documents | `/speckit-implement` (tasks of branch 014-002), `/speckit-constitution` for 4.1.0 | guards and sample paths red first; `git rm -r src/aoc src/utils`; boundary guards, history-audit rule and wheel contents kept |
| 014-003 interpreters and spike | Know what fails on 3.13 and 3.14 | `/speckit-implement` (tasks of branch 014-003) | `/python/` ignored; three interpreters; a spike on a scratch copy (it also reviews the `uv lock` re-resolution); the failure list recorded in `research.md`; the owner confirms the runner pulls the three images |
| 014-004 syntax, package and tools | Package and tools run on 3.13 | `/speckit-implement` (tasks of branch 014-004), `/speckit-constitution` for 4.2.0 | the amendment and the Ruff target `py313` first (a red test pins the target); guard G-0 red first (three rules: `lazy`, `except`, the future import); rewrite 22 + 5 `lazy` lines, the `except` forms, and add the future import to 19 modules; the unrewritten test trees sit in an interim Ruff exclusion until 014-006 |
| 014-005 syntax, tests part 1 | `tests/aoc_framework`, `tests/tools` on 3.13 | `/speckit-implement` (tasks of branch 014-005) | split by tree (clarify answer); includes the future import |
| 014-006 syntax, tests part 2 | `tests/bdd`, `tests/support`, `tests/infrastructure` on 3.13; G-0 green for the tree | `/speckit-implement` (tasks of branch 014-006) | |
| 014-007 version settings | The matrix is in force | `/speckit-implement` (tasks of branch 014-007) | `requires-python`, classifiers, Pyrefly version, `.gitlab-ci.yml` matrix, coverage folders, documents; two commits (the lock with `requires-python`, then the matrix); the runner and image check was made in 014-003 |
| 014-008 import sections, package and tools | Guard G-1; insert script on the package and tools | `/speckit-implement` (tasks of branch 014-008), `/speckit-constitution` for the structural-comment exception | the amendment first, then G-1 red first, scoped by tree |
| 014-009 import sections, tests | Insert script on the tests; G-1 green for the tree | `/speckit-implement` (tasks of branch 014-009) | split by tree |
| 014-010 class layout, package and tools | Guard G-2; reorder script on the package and tools | `/speckit-implement` (tasks of branch 014-010) | production classes only |
| 014-011 logging code | Library etiquette | `/speckit-implement` (tasks of branch 014-011) | guards L-1 to L-3 red first; `log` to `logger` in 7 lines (`redaction.py` handled as the owner decides); `NullHandler` in `aoc_framework/__init__.py`; the 11 WARNING calls reviewed with the owner |
| 014-012 re-audit A1 | Findings on the final shape | `/speckit-implement` (tasks of branch 014-012) | read-only; findings table; the owner triages each finding |
| 014-013 remediate `src/aoc_framework` | The package meets the standards | `/speckit-implement` (tasks of branch 014-013) | tests first for every behavior-affecting fix |
| 014-014 remediate `tools/` | Repository scripts meet the standards | `/speckit-implement` (tasks of branch 014-014) | |
| 014-015 remediate tests | `tests/aoc_framework`, `tests/tools`, then `tests/bdd`, `tests/support`, `tests/infrastructure` | `/speckit-implement` (tasks of branch 014-015) | may be split in two merge requests by tree; no production change |
| 014-016 documents | `PYTHON.md`, `LOGGING.md`, links, the Principle VI pointer, audit A2 | `/speckit-implement` (tasks of branch 014-016), `/speckit-constitution` for the pointer | the documents describe a tree that already complies; the A2 findings still open are fixed here |
| 014-017 close-out | Release 0.6.0 | `/speckit-converge`, `tools/release.py` | dry run, then `--apply`; then, in the order of the working agreements section 7: owner audit, tag `v0.6.0` on the audited HEAD, audit again, mirror push, publish, install check on three versions, release files |
| 014-018 record | Owner-only steps recorded | | only from the owner's report |

Note on numbering: up to 014-007 the numbers equal the draft's identifiers B000 to B007. Because the clarify answer splits the import-section rewrite by tree, the draft's B008 becomes 014-008 and 014-009, the class layout (draft B009) becomes 014-010, logging (B010) 014-011, the re-audit (B011) 014-012, remediation of the package (B012) 014-013, of `tools/` (B013) 014-014 and of all tests (draft B014 and B015) 014-015, which may be two merge requests; documents, close-out and record keep 016, 017 and 018. Test classes are exempt from the class layout, so 014-010 has no tests part. `local/PYTHON-implement.md` is updated to these numbers when branch 000 is committed.

## Guards

| Guard | Rule | Introduced in | Scope |
|---|---|---|---|
| G-0 | no `lazy` import, no unparenthesized `except A, B:`, the future import in a module with a `TYPE_CHECKING` block | 014-004 | `src/aoc_framework` and `tools` in 014-004; `tests/aoc_framework` and `tests/tools` join in 014-005; the rest of `tests/` in 014-006 |
| G-1 | three commented import sections after the module docstring | 014-008 | `src/aoc_framework` and `tools` in 014-008; all of `tests/` in 014-009 |
| G-2 | class member order with five section comments, alphabetical | 014-010 | production code only |
| L-1 | no handler, level, `basicConfig` or `logging.disable` in library code, except the one `NullHandler` (the full rule is `contracts/guards.md`) | 014-011 | `src/aoc_framework` |
| L-2 | module logger named `logger` from `logging.getLogger(__name__)` | 014-011 | `src/aoc_framework` |
| L-3 | no token formatted in a log call | 014-011 | `src/aoc_framework`, `tools` |

There is no skill-portability guard (clarify answer); portability is checked by hand and in the audits. Each guard has a mutation proof: a deliberate violation planted in a copy of the tree must fail with a message that names file and rule.

## Complexity Tracking

| Item | Why needed | Simpler alternative rejected because |
|---|---|---|
| Three-version CI matrix for lint and test | the floor is 3.13 and every version must stay green | a single 3.13 job would miss 3.14 and 3.15 regressions; the publish job still runs once |
| Guards that parse source with `ast` and `tokenize` (G-0, G-1, G-2, L-1 to L-3) | the rules are structural (order, sections, forms); Ruff has no rule for the section comments or the class order | a grep would flag strings and comments; whether Ruff's `I001` and `ruff format` keep the commented sections is an assumption confirmed red first in branch 008 (research R-07) |
