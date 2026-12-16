---

description: "Task list for feature 014 - Python standards, skills and cleanup"
---

# Tasks: Python Standards, Skills and Cleanup

**Input**: Design documents from `/specs/014-python-standards/`

**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/ (guards.md, version-check.md, skill-invocation.md, plugin-settings.md), quickstart.md, checklists/standards.md (owner review before `/speckit-implement`)

**Tests**: REQUIRED. Constitution Principle VIII overrides the template's "tests optional" default: every change to a file that a test can read is preceded by its test task, and the test is run and seen to fail (red) before the file changes (green). The mechanical rewrites are "red" through the guard that the branch adds; remediation fixes are red through a new test.

**Organization**: one phase per user story or concern, ordered by execution (the plan's branch table), because the owner decided the order: skills first, the removal of `src/aoc` and `src/utils` second, then the versions, the mechanical standards, the audit and remediation, the documents, and the release. A phase has one or more branches, each ending with a commit slice and a merge-request checkpoint. The tasks of later branches are written in full now and refined when each branch is planned.

## Format: `[ID] [P?] [Story] Description {NNN}`

- **[P]**: can run in parallel (different files, no dependency on an incomplete task)
- **[Story]**: US1 to US6 (the user stories of the spec); Setup, Foundational and Polish tasks have none
- **{NNN}**: the branch `014-NNN-…` whose commit contains the task; a task without a tag changes no tracked file (an owner step or a check)
- **(owner)**: only the owner can do it; the assistant records its result only from the owner's report

## Working rules (apply to every task)

- **Plan first**: each branch is planned (plan mode, approval) before any file is edited; each commit message and each merge request is approved separately (Principle IX). Branches only through `/gl-branch --feature 14`; none is deleted; `main` is never committed to; every merge request carries the label Feature-014.
- **Spec Kit commands**: constitution amendments use `/speckit-constitution` (its scope guard limits it to the constitution); the tasks of one branch (tasks of branch 014-NNN, tagged `{NNN}`) run with `/speckit-implement`; `/speckit-converge` runs at close-out.
- **Plan and approve (FR-021)**: every branch-creation task is also the plan-and-approve step of that branch; the task text is the outline, not the approval.
- **Amendment order**: when a test pins amended constitution wording, the order inside the branch is: the red test, then the amendment commit made with `/speckit-constitution` (the constitution text and its pinned test change together), then the commit of the files that the amended wording describes. The amendments are 4.1.0 (014-002), 4.2.0 (014-004, with the Ruff target `py313`, because `ruff format` at target `py314` or `py315` rewrites `except (A, B):` back to the unparenthesized form), the structural-comment exception (014-008) and the Principle VI pointer (014-016); a merge request that holds one is merged without squash (the owner confirms before merging that squash is off), and no other merge request touches the constitution in between. Exceptions: in branch 004 the red guard cannot be committed alone (the pre-commit `pytest` hook has `always_run: true`), so the target change, the guard and the rewrite go in one commit after the amendment commit and the red run is recorded in the merge request text (never `--no-verify`); in branch 016 the documents come first and the pointer amendment last, because the pointer names them. A settings or skills change with no amendment (branch 001) stays in one commit.
- **Tests first**: write the test task(s), run them, see them fail, then change the files. A commit holds a slice's tests and files together, because pre-commit runs pytest. Ticks in this file ride in the next commit.
- **Guard-only runs**: the coverage gate fails any partial run on its own, so a run of only some tests passes `--no-cov` (for example `uv run pytest --no-cov -n 0 -p no:randomly tests/infrastructure/test_syntax_guard.py`).
- **The gate**: before every commit, `ruff format --check .` on the whole tree, `ruff check .`, `pyrefly check` (and the pinned `uvx ruff@0.17.6` and `uvx pyrefly@1.5.2` exactly as in `.gitlab-ci.yml`), `uv run pytest` with coverage at least 90%, and `uv run python -m tools.history_audit --staged --message FILE` (status 0; FILE holds the proposed commit message, written to `local/`), and a search of every added file for tokens, e-mail addresses and host names. From branch 004 on, the rewritten trees also run on 3.13 and 3.14 by the subset method recorded in T038 (compile check, an import smoke test of `aoc_framework`, pytest on the files that parse); the full suite, Ruff and Pyrefly per version run from branch 006 (the whole tree is clean) and the settings of branch 007 (the documented command of `contracts/version-check.md`).
- **Mutation proof**: every new guard is proved once by a deliberate violation planted in a temporary copy that must fail it (not committed); the commit message records the result.
- **Counts**: every count names its unit. Before and after each branch record the collected items (`uv run pytest --collect-only -q | tail -1`; 2,915 tests at the start of the feature) and reconcile them: before plus added minus removed, each term listed in the merge request (SC-007).
- **No behavior change** (FR-019): a rewrite branch compares, for every changed function, `ast.dump` with docstring, comments and the rewritten construct normalized, before and after (a script kept in git-ignored `local/`); the identical result and the number of functions compared are quoted in the merge request.
- **One-off scripts**: the scripts kept in git-ignored `local/` (the insert, reorder and `ast.dump` comparison scripts) are identified by their sha256 in the merge request of the branch that uses them, and the owner keeps a copy outside the working tree.
- **Owner-run skills**: `/gl-branch`, `/gl-mr` and `/gl-sync` are user-invoked only; at each such step the assistant asks the owner to run the skill (with the text prepared and approved) and continues from the owner's report.
- **Behavior files**: after the code of a module is complete, run `/pytest extract-behavior <path>` (before branch 001 lands, the `extract-python-behavior` skill) and review the diff of its behavior file.
- **Single authority**: names, rules and fields are defined in `data-model.md` and the four contracts; this file points at them.
- **Mirror and release**: only at close-out, after the owner's full-history audit exits 0.

## Branches and merge requests

| MR | Branch | Tag | Contents |
|----|--------|-----|----------|
| M0 | `014-000-python-standards` | 000 | Specification, clarification, plan, checklist, tasks, analysis, baseline audit A0 (documents only) |
| M1 | `014-001-skills-and-plugins` | 001 | The two skills in force, the old skill removed, plugin switches, one restart |
| M2 | `014-002-remove-solutions` | 002 | `src/aoc` and `src/utils` removed, constitution 4.1.0 |
| M3 | `014-003-interpreters-spike` | 003 | `python/`, three interpreters, the spike |
| M4 | `014-004-syntax-package` | 004 | Constitution 4.2.0 and Ruff target `py313`; guard G-0; package and tools run on 3.13 |
| M5 | `014-005-syntax-tests-a` | 005 | `tests/aoc_framework`, `tests/tools` on 3.13 |
| M6 | `014-006-syntax-tests-b` | 006 | `tests/bdd`, `tests/support`, `tests/infrastructure`; G-0 green for the tree |
| M7 | `014-007-version-settings` | 007 | `requires-python`, classifiers, Pyrefly version, CI matrix, coverage folders |
| M8 | `014-008-import-sections-package` | 008 | Constitution amendment (structural comments); guard G-1; insert script on the package and tools |
| M9 | `014-009-import-sections-tests` | 009 | Insert script on the tests; G-1 green for the tree |
| M10 | `014-010-class-layout` | 010 | Guard G-2; reorder script for production classes |
| M11 | `014-011-logging` | 011 | Guards L-1 to L-3; `logger`; `NullHandler`; the 11 WARNING calls |
| M12 | `014-012-reaudit-a1` | 012 | Audit A1 and the owner's triage (documents only) |
| M13 | `014-013-remediate-package` | 013 | Remediation of `src/aoc_framework` |
| M14 | `014-014-remediate-tools` | 014 | Remediation of `tools/` |
| M15 | `014-015-remediate-tests` | 015 | Remediation of the tests (may be two merge requests by tree) |
| M16 | `014-016-documents` | 016 | `PYTHON.md`, `LOGGING.md`, links, the Principle VI pointer, audit A2 |
| M17 | `014-017-close-out` | 017 | Release 0.6.0: version, change log |
| M18 | `014-018-record-close-out` | 018 | After the owner's audit, mirror push, tag, publish and release files: the record |

Branch numbers are the intended order; `/gl-branch` assigns the real ones.

## Phase 1: Setup, this branch (014-000)

- [x] T001 (owner runs `/gl-branch`) Create the branch `014-000-python-standards` from up-to-date `main` with `/gl-branch --develop --feature 14 python-standards` (local only). {000}
- [x] T002 `/speckit-specify`: `specs/014-python-standards/spec.md`, `checklists/requirements.md`. {000}
- [x] T003 `/speckit-clarify`: five answers recorded in `spec.md` (Principle VI pointer, documented per-version command, no portability guard, fix-all-unless-accepted, split by tree). {000}
- [x] T004 `/speckit-plan`: `plan.md`, `research.md`, `data-model.md`, `contracts/`, `quickstart.md`. {000}
- [x] T005 `/speckit-checklist`: `checklists/standards.md` (40 items, unchecked, owner-reviewed). {000}
- [x] T006 `/speckit-tasks`: this file. {000}
- [x] T007 (owner) Work through `checklists/standards.md` (CHK001 to CHK040); every gap becomes an approved edit of `spec.md` or `plan.md`; tick the items you accept.
- [x] T008 `/speckit-analyze` (read-only): check that every FR-001 to FR-021 and SC-001 to SC-009 has a task, that names and branch numbers agree across the documents, and that no constitution MUST is violated; fix the findings in the documents after approval. {000}
- [x] T009 Baseline audit A0 (read-only): measure the counts of plan section "Scale/Scope" per tree and the mechanical counts of research R-15 (`type: ignore`, `Any`, broad `except`, `raise` in `except` without `from`, f-strings in log calls, `assert` in `src`, missing `Raises:`, mutable defaults, module-level side effects, `print` in library code, positional calls of `aoc_framework`; the modules with a `TYPE_CHECKING` block; the classes selected by the G-2 definition of a custom method); write `specs/014-python-standards/audit-baseline.md` with a table (tree, rule, count) and the judgment-check method; record for each count the exact command that produced it (the unparenthesized `except` lines are counted with `ast`: a regex finds 12 single-line hits and one clause spans lines), so that A1 and A2 repeat the same commands; no code is changed. (FR-018) {000}
- [x] T010 Update `local/PYTHON-implement.md` (git-ignored) to the numbering of `plan.md` so the local draft and the committed plan agree. (CHK017)
- [x] T011 Run the gate (`ruff format --check .` on the whole tree; no code changed), then the staged history audit on the new files; search the new files for tokens, e-mail addresses and host names; (owner) confirm, and record the confirmation in the outcome, that a copy of the git-ignored source material (`local/PYTHON-*`, `local/LOGGING-local.md`, `local/python-skill/`, `local/pytest-skill/`) exists outside the working tree (later one-off scripts follow the rule "One-off scripts" above); present the commit `docs: specify, plan and task feature 014 (python standards)` for approval; commit. {000}
- [x] T012 (owner) Run `/gl-mr` for merge request M0 (approved text, label Feature-014, which the owner creates in the GitLab UI first); merge; run `/gl-sync`. No mirror push happens before T101 (the exception sentence of `docs/working-agreements.md` is added by T019 in branch 001).

## Phase 2: Foundational

No blocking prerequisite: every story starts from the tree and the documents of branch 000.

## Phase 3: User Story 3, portable skills replace the old one and unneeded plugins are off (P1)

**Goal**: the assistant uses `python` and the enhanced `pytest`; the old skill is gone; plugins the project does not need no longer load; one VS Code restart.

**Independent test**: after one restart the skill list shows `python` and `pytest`, not `extract-python-behavior`; no component of a disabled plugin is listed; `/pytest extract-behavior <path>` writes behavior files under `behavior/`.

### Branch 014-001-skills-and-plugins (tests first)

- [x] T013 [US3] (owner runs `/gl-branch`) Create the branch with `/gl-branch --feature 14 skills-and-plugins` after the owner approves the name; plan the branch (plan mode, approval). {001}
- [x] T014 [P] [US3] Change `tests/infrastructure/test_behavior_files.py` (the lines that read the skill path and its text) to read `.claude/skills/pytest/references/behavior-extraction.md`; first check that the three phrases the guard requires (`tests`, "Carry over", "never delete a test name") exist in `local/pytest-skill/references/behavior-extraction.md`; run it and see it fail. (FR-014) {001}
- [x] T015 [P] [US3] Change `tests/infrastructure/test_testing_standard.py` (the name required in `PYTEST.md`) to the command `/pytest extract-behavior`; run it and see it fail. (FR-014) {001}
- [x] T016 [US3] Add a text check beside them that no tracked file outside `specs/` history names `extract-python-behavior` and that `.claude/settings.json` holds the plugin switches of `contracts/plugin-settings.md` (the nine exact keys `false`, the three `true`); the guard builds the old skill name from pieces so its own source does not name it; see it fail. The check extends `tests/infrastructure/test_testing_standard.py` (its `SKILL` constant and the PYTEST.md phrase checks must keep "after the code is complete" and "diff" working), and the minimum-file floors of the tracked-text guards (`test_old_name_gone.py` `MINIMUM_SCANNED` and the like) are recomputed from the new tracked-file count and set to about 90% of it. (FR-014, FR-015) {001}

### Branch 014-001 implementation

- [x] T017 [US3] Copy `local/python-skill/` to `.claude/skills/python/` (`git add -f` if ignored) and replace `.claude/skills/pytest/` by `local/pytest-skill/` including `references/behavior-extraction.md`, `testing-practices.md`, `bdd.md` and `CHANGES.md`; the 11 existing reference files of `.claude/skills/pytest/references` are identical to those of `local/pytest-skill/references`, so the replacement adds `CHANGES.md`, `bdd.md`, `behavior-extraction.md` and `testing-practices.md`, replaces `SKILL.md` and removes nothing; check by hand that no project-specific term is inside and that every `references/…` link resolves; run the tracked-text guards (`test_documents`, `test_project_addresses`, `test_no_token_like_text`, `test_old_name_gone`) and recheck their minimum-file floors. (FR-013) {001}
- [x] T018 [US3] `git rm -r .claude/skills/extract-python-behavior/`. (FR-014) {001}
- [x] T019 [US3] Edit `PYTEST.md` (section 8 "Who writes it": the command `/pytest extract-behavior`; section 7: pointer to the skill's `bdd.md`) and `CLAUDE.md` (the skills, `/pytest extract-behavior`, one line asking that the `python` and `pytest` skills be used, the enabled plugins and why); and, as its own approved docs commit (the wording shown to the owner), `docs/working-agreements.md` section 7: a feature-014 exception sentence (`main` is mirrored once at close-out, T101, after the full audit; a fix or release outside the feature is branched from the last release tag, mirrored by its own approved push, and merged back). (FR-012, FR-014) {001}
- [x] T020 [US3] Decide with the owner whether `.claude/skills/pytest` and `.claude/skills/python` stay in the Ruff `extend-exclude` of `pyproject.toml` (neither holds a `.py` file, but Ruff formats the Python code blocks of Markdown, so 20 skill files would be reformatted; the owner decided to keep `.claude/skills/pytest` excluded and add `.claude/skills/python`, so the skills stay identical to the local drafts); edit the entry and its comment accordingly. {001}
- [x] T021 [US3] Before the change list, for each plugin to be disabled, the hooks and MCP servers it supplies (T024 verifies afterwards); after every file above is on disk, set the nine plugin keys of `contracts/plugin-settings.md` to `false` (including the new `tui-master@claude-plugin-marketplace`; the suffix spelling is unverified until the file is edited, so compare it with the installed plugin list) and keep `modern-python@trailofbits`, `pr-review-toolkit@anthropic-plugin-directory`, `skill-creator@anthropic-plugin-directory` `true` in `.claude/settings.json` (not `settings.local.json`); only the `enabledPlugins` keys change, and the diff is shown. (FR-015) {001}
- [x] T022 [US3] Run the gate (Markdown, guards and settings only; `uv run pytest -m infrastructure` first). {001}
- [x] T023 [US3] (owner) Restart VS Code once (or start a new Claude Code session); before the restart write a notes file (`## decisions`, `## todo`, `## gitlab`, `## plans`; no secrets) and run `uv run python tools/session_snapshot.py --notes <file>` as `docs/session-handoff.md` says, and note the task id; resume in the new session from `tasks.md` and the snapshot, and continue at T024; the commit message is shown again for approval after the restart.
- [x] T024 [US3] After the restart verify, with the checks of `contracts/plugin-settings.md` step 6: the skill list shows `python` and `pytest` and not `extract-python-behavior`; no agent, skill or command of a disabled plugin is listed; the MCP failure notices of `ecc` and `gitlab` are gone; the `modern-python` shim answers a bare `python` call with the `uv` suggestion; run `/pytest extract-behavior` on one small module and review the diff; `uv run pytest -m infrastructure` is green (the infrastructure run and the search for the old skill name are mechanical; the skill, agent and command lists are compared by eye with the lists written down before the restart). Record which behavior the disabled plugins supplied (hooks, MCP servers) and confirm that the `gl-*` skills use only `glab`; run the smoke check of `contracts/plugin-settings.md` (Recovery). If a check fails, or a hook the owner relies on has disappeared, record it, restore `.claude/settings.json` and do not commit. (SC-003) {001}
- [x] T025 [US3] Present the commit `feat(skills): add the python and pytest skills, remove the old behavior skill, disable unused plugins` for approval; commit. {001}
- [x] T026 [US3] (owner) Run `/gl-mr` for M1; merge; `/gl-sync`.

## Phase 4: User Story 4, the repository is the framework only (P2)

**Goal**: `src/aoc` and `src/utils` are gone; the boundary guards stay; constitution 4.1.0.

**Independent test**: `src/aoc` and `src/utils` do not exist; the wheel contents are unchanged; the boundary guard still rejects `aoc`, `utils`, `tools` imports; a search finds the names only in the kept places.

### Branch 014-002-remove-solutions (tests first)

- [x] T027 [US4] Create the branch with `/gl-branch --feature 14 remove-solutions`; plan the branch. Record the collected-item count. {002}
- [x] T028 [US4] Change the tests that pin the old layout, red first: `tests/infrastructure/test_constitution.py` (the layout wording of Principle I), `test_coverage_scope.py` (it pins its folders through `REMOVED_FOLDERS` and `KEPT_FOLDERS`: check what really changes and drop it from this list if nothing does) and the sample paths of `test_behavior_files.py`; first search the tracked text for `src/aoc` and `src/utils` and compare the hits with the "Removed-folder allow-list" of `data-model.md`, correct that list if the search differs, and quote it in the merge request (`docs/user-acceptance-testing.md` is edited only by the owner and never marked Pass by the assistant); add a check that `src/aoc` and `src/utils` do not exist and that `src` holds `aoc_framework` only; see them fail (the red runs are recorded in the merge request text: a red test cannot be committed alone, because the pre-commit `pytest` hook has `always_run: true`). The tests that pin the constitution's layout wording go in the amendment commit of T030 (they pass only once the amended text is in); the other tests go in the removal commit. (FR-016) {002}
- [x] T029 [US4] Keep and re-read the guards that stay (`test_three_situations.py` probes only the bare names `aoc` and `utils`): `FORBIDDEN_TOP_LEVEL` in `tests/aoc_framework/package/scanning.py`, the wheel-content check, the UAT recipes that plant `import utils`; confirm they pass unchanged. (FR-016, SC-004) {002}

### Branch 014-002 implementation

- [x] T030 [US4] Amend the constitution to 4.1.0 with `/speckit-constitution` in its own approved commit, made first (before T031 and T032, with its pinned test change): Principle I names one package `aoc_framework` plus `tools/`; the DRY bullet of Principle VI says shared logic goes in `src/aoc_framework`; Principle VIII loses the sentence that exempts `src/aoc` and `src/utils` and the phrase that `aoc` and `utils` do not use BDD (`REQUIRED_PHRASES` of `test_constitution.py` change accordingly); Sync Impact Report in the commit text, not the file; set Last Amended. (FR-017) {002}
- [x] T031 [US4] `git rm -r src/aoc src/utils` (five tracked files) and remove their local `__pycache__` folders. (FR-016) {002}
- [x] T032 [US4] Edit the tracked text that describes them: remove the `src/aoc` lines of `.gitignore`; `CLAUDE.md` (intro, Layout, Tooling example, DRY); `README.md` (layout, boundary line); `PYTEST.md` (lines naming the two folders); list the lines found by the search of T028 for each of these files before editing, and show them in the merge request. The kept items are not edited: `tools/history_audit.py` and `tools/history_audit.toml`, the earlier specifications. (FR-016) {002}
- [x] T033 [US4] Gate: full suite, coverage unchanged; `uv build` and compare the wheel file list with the one before the branch; history audit exit 0; search the tracked text for `src/aoc` and `src/utils`: only the "Removed-folder allow-list" of `data-model.md` matches. (SC-004, SC-006) {002}
- [x] T034 [US4] Present the commits for approval one at a time, in this order: the amendment (T030), then the removal and text edits (T031, T032); commit each; (owner) at the merge confirm squash is off for M2 (the GitLab project setting does not force squash), and after `/gl-sync` check that `git log main` shows the amendment commit. {002}
- [x] T035 [US4] (owner) Run `/gl-mr` for M2; merge; `/gl-sync`.

## Phase 5: User Story 1, the framework runs on three Python versions (P1)

**Goal**: 3.13, 3.14 and 3.15 each pass lint, type check and tests with coverage at least 90%, with separate reports.

**Independent test**: on each version, in an environment under `python/`, run the commands of `contracts/version-check.md`; all pass.

### Branch 014-003-interpreters-spike

- [x] T036 [US1] Create the branch with `/gl-branch --feature 14 interpreters-spike`; plan the branch. {003}
- [x] T037 [US1] Add `/python/` to `.gitignore`; add a check (beside the guard that reads `.gitignore`) that it is listed; see it fail first. (FR-003) {003}
- [x] T038 [US1] Run `uv python install 3.13 3.14 3.15 --install-dir python`; create one environment per version under `python/`; confirm `UV_PYTHON_INSTALL_DIR` and `--install-dir` behave as research R-02 assumes; record how to run the suite on 3.13 and 3.14 while `requires-python` is still 3.15 (a method that needs no committed change); confirm that a repeated `--cov-report` and `COVERAGE_FILE` override the `addopts` of `pyproject.toml`; record the exact working commands in `research.md` section R-02 (3.13 is not installed, so this needs network access; the local uv is 0.13.15 against the CI pin 0.13.13); the method for 3.13 and 3.14 while `requires-python` is 3.15 is the subset: a compile check of each rewritten tree, an import smoke test of `aoc_framework` and pytest on the files that parse (the full suite cannot run before branch 006); also record the form that selects the interpreter explicitly (`UV_PYTHON=<V>` or `--python <V>`, because the tracked `.python-version` is 3.15) with the `sys.version_info` assertion. {003}
- [x] T039 [US1] Spike (the scratch copy changes no tracked file; only `research.md` is edited, and T040 commits that edit): on a scratch copy outside the tree apply the mechanical rewrite of research R-05, then run Pyrefly and the full suite on 3.13 and 3.14; record every real failure (forward references, pytest-bdd annotations, a 3.14 API, a missing dependency) in `research.md` section R-05 and in the merge request; also confirm which constructs `ast.parse(feature_version=(3, 13))` really rejects on 3.15 and correct R-06 if the token scan must be the primary check; confirm whether 3.14 already parses `except A, B:` (PEP 758); record the counts of modules with a `TYPE_CHECKING` block (package, tools, tests) and of modules whose annotations name something defined later (18 + 1 in the package, `site/submission.py:88`; the list), the Ruff `py313` rule changes the future import causes, and any import cycle from the 8 internal `lazy from aoc_framework…` imports; run `ruff format --check` on the rewritten copy at `--target-version py313`, `py314` and `py315` and record that only `py313` keeps `except (A, B):` (confirmed once by hand: py314 and py315 strip the parentheses), that `ast.parse(feature_version=(3, 13))` accepts `lazy` and rejects `except A, B:`, and the TC001 to TC003 effect of the future import in the 132 test modules and the eleven `tests/support` modules not on the ignore list, and decide whether the future import is one commit or per tree; spike `I001` and `ruff format` on commented sections, `# None`, `from __future__`, `TYPE_CHECKING` blocks, function-level imports and modules with no imports; review the `uv lock` re-resolution on three versions. spike the exact line shape of the empty-group marker `# None` (Ruff `ERA001` rejects `# (None)`) with `ruff check --select ERA,I` and `ruff format` on a scratch copy for each case (the marker, an empty section followed by the next section, `from __future__`), record the shape the insert script must write, and stop and ask the owner if `# None` fails; if a dependency is missing or the list is large (the owner decides), stop and add or split a branch before 004; also record that `ruff check --target-version py313 .` reports 610 errors on the unrewritten tree (6 F821, 205 invalid syntax, 306 TC004, 78 RUF100), almost all in `tests/`. (FR-002) {003}
- [x] T040 [US1] (owner) confirm that the runner can pull `python:3.13-bookworm`, `python:3.14-bookworm` and `python:3.15-bookworm`, by the method the owner chooses, and report it (if an image cannot be pulled the owner decides the fallback, for example skipping 3.15 in the matrix and testing it locally); run the gate; present the commit `chore: ignore the interpreter folder and record the 3.13 spike`; commit. {003} Result (owner, 2026-12-13): the two `image_pull_check` jobs pulled `python:3.13-bookworm` and `python:3.14-bookworm` and printed the right versions; no fallback needed.
- [x] T041 [US1] (owner) Run `/gl-mr` for M3; merge; `/gl-sync`.

### Branch 014-004-syntax-package

- [x] T042 [US1] Create the branch (`syntax-package`; prerequisite: M3 is merged, because T038 installs 3.13); plan the branch; record the collected-item count. {004}
- [x] T043 [US1] Amend the constitution to 4.2.0 with `/speckit-constitution` in its own approved commit, made first in this branch (before T044, with its pinned test change: the test of the supported-version wording, which does not exist today although the wording does, `constitution.md` lines 32 and 142 to 144; `test_constitution.py` forbids the phrase "Sync Impact Report" in the file and requires exactly five Additional Constraints bullets, so edit the two bullets in place): Principle II and the Additional Constraints name the three supported versions with 3.15 as the development default and Ruff target `py313`; the settings that follow (`requires-python`, classifiers, Pyrefly, CI) come in 007 (a window accepted in the M4 text: the amended text states the target at once, `requires-python` follows in 007; no mirror push happens inside it; the amendment commit precedes the pin of T044 by one commit by design). Sync Impact Report in the commit text. (FR-002, FR-017) {004}
- [x] T044 [US1] First change the Ruff `target-version` in `pyproject.toml` to `py313` with a new red test that pins it (nothing pins it today), so that `ruff format` keeps `except (A, B):`, and add the interim `extend-exclude` of the whole `tests/` tree plus `force-exclude = true` (the unrewritten tests give 610 errors at `py313`; syntax errors cannot be ignored per file; the pre-commit hook passes file names), with a test that reads the exclusion list; review the existing scanners (`tests/aoc_framework/package/scanning.py`, `callsites.py`, `style_scanner.py`, `support_scanner.py`, `behavior_scanner.py`) for reuse; then add the shared helper `tests/infrastructure/source_scanner.py`, loaded by a session fixture in `tests/infrastructure/conftest.py` as the other helpers are (tree reading; import-section and class-member helpers come with G-1 and G-2) with its own `tests/infrastructure/test_source_scanner.py`, then guard G-0 as `tests/infrastructure/test_newer_syntax.py` per `contracts/guards.md`, scoped per tree: in this branch it scans `src/aoc_framework` and `tools` (a token scan for the `lazy` keyword, a parse-tree check of `except` clauses, and the third rule: a module with a `TYPE_CHECKING` block, or an annotation that names a name defined later in the module (such as `site/submission.py:88`), starts with `from __future__ import annotations`; the `except` check reads the source character at the tuple's `col_offset` (a parenthesized tuple starts with `(`) or uses `feature_version`; the new test files themselves contain no banned form); assert it finds files; run it and see it fail on the current trees (22 + 5 `lazy` lines, the `except` forms); prove it by planting a `lazy import` in a temporary copy of each scanned tree; the new guard files (`source_scanner.py`, `test_source_scanner.py`, `test_newer_syntax.py`) are linted during the interim by an explicit Ruff run on them in the gate, with a test that none of them is in the exclusion; the guard, the target change and the rewrite of T045 and T046 are committed together after the amendment commit, with the red run recorded in the merge request text. (FR-001, FR-002, SC-002) {004}
- [x] T045 [US1] Rewrite `src/aoc_framework` (22 `lazy` lines, the unparenthesized `except` forms): `lazy import x` becomes `import x` at the top; `except A, B:` becomes `except (A, B):`; add `from __future__ import annotations` to the 19 modules (the 18 with a `TYPE_CHECKING` block and `site/submission.py`); a name that a public annotation needs stays a real import with `# noqa: TC00x  # reason` (`tests/infrastructure/test_run_time_imports.py`), so do not apply Ruff's unsafe TC fixes blindly and run the annotation-resolution tests before the commit; the 13 unparenthesized `except` lines (11 in `src`, 2 in `tools`) are found with `ast`, not a regex (`except OSError, sqlite3.Error:` escapes one); apply the spike's list; then `ruff check --fix --select I001` and `ruff format` (the target is `py313` by T044). (FR-001) {004}
- [x] T046 [US1] Rewrite `tools/` the same way (5 `lazy` lines, 2 unparenthesized `except` lines, `I001` fixed). (FR-001) {004}
- [x] T047 [US1] Re-run behavior extraction for each changed module and review the diffs; compare `ast.dump` before and after for the changed functions. (FR-019) Done: the ast comparison shows no body difference in 32 modules; the owner chose to remap the `file:line` references only (full re-extraction not run; 12 references that were already stale are left). {004}
- [x] T048 [US1] Run the gate (G-0 is green for `src/aoc_framework` and `tools`; the tests trees join the guard in 005 and 006); (this branch starts after M3 is merged, because T038 installs 3.13) run the subset method of T038 on 3.13 and 3.14 locally (a compile check and an import smoke test; no pytest before 006, because the shared `conftest` files still use `lazy`), confirm the Ruff results with `uvx ruff@0.17.6` (the CI pin), and quote the output in the merge request; present the commits in order (the amendment T043, then T044 to T047); commit each. {004}
- [x] T049 [US1] (owner) Run `/gl-mr` for M4; confirm squash is off (it holds the amendment); merge; `/gl-sync`; check that `git log main` shows the amendment commit.

### Branches 014-005 and 014-006

- [x] T050 [US1] Create the branch (`syntax-tests-a`); plan; extend G-0 to `tests/aoc_framework` and `tests/tools` and see it fail on them; narrow the interim Ruff exclusion to `tests/bdd`, `tests/support` and `tests/infrastructure` (its test first); rewrite `tests/aoc_framework` and `tests/tools` (the `lazy` imports, the unparenthesized `except` lines that T009 counts in `tests/`, and the future import per the third rule of G-0); pytest-bdd annotations keep real imports; compare `ast.dump` for the changed tests; run the gate on 3.15 and the subset method of T038 on 3.13 and 3.14, quoting the output in the merge request; present and commit `refactor(tests): run the package tests on Python 3.13 syntax`. (FR-001, FR-019) {005}
- [x] T051 [US1] (owner) Run `/gl-mr` for M5; merge; `/gl-sync`.
- [x] T052 [US1] Create the branch (`syntax-tests-b`); plan; extend G-0 to the whole of `tests/` and see it fail on `tests/bdd`, `tests/support`, `tests/infrastructure`; rewrite them (including the future import); G-0 is green for the whole tree; remove the interim Ruff exclusion and `force-exclude` (its test first; the excluded trees were linted at `py315` until 004 and are linted again from here); compare `ast.dump`; the whole tree now parses on 3.13, so run the full suite, Ruff and Pyrefly on 3.13 and 3.14 locally (with `requires-python` still `>=3.15` until 007, use the 3.13 and 3.14 environments under `python/` with `uv run --no-project`; the spike (T038) must show that this form works and record it in R-02), quoting the output; present and commit `refactor(tests): run the remaining tests on Python 3.13`. (FR-001, FR-019) {006}
- [x] T053 [US1] (owner) Run `/gl-mr` for M6; merge; `/gl-sync`.

### Branch 014-007-version-settings

- [x] T054 [US1] Create the branch (`version-settings`); plan, using the runner and image result recorded by T040. (Assumption in the spec) {007}
- [x] T055 [US1] Change the tests that pin the settings, red first: the existing pins (`test_build_contents.py:113` `">=3.15"`, `test_package_metadata.py:20` classifier) and new tests for what nothing pins today (the Pyrefly `python-version`, the CI image; the Ruff target is pinned since 004); the matrix must keep the top-level `image` (`test_ci_publish_job.py` `EXPECTED_KEYS`), keep `rules`, `only`, `except` and `when` out of `lint` and `test` at two-space indent, and extend `ci_reader.py` and its tests for `parallel: matrix`; add checks for the classifiers 3.13 to 3.15, the coverage folders `coverage/py313`, `coverage/py314`, `coverage/py315` (per-version `COVERAGE_FILE` and report overrides), the `lint` and `test` matrix, see them fail; the settings tests go with the settings commit (the supported-version wording test went with the amendment of T043). (FR-002, FR-004) {007}
- [x] T056 [US1] In two commits, each with the tests of T055 that pin its files, edit `pyproject.toml` (`requires-python >=3.13`, classifiers, Pyrefly settings (the Ruff target is already `py313`), per-version coverage paths), `uv lock` (re-resolve on three versions; reviewed, as the spike reviewed it), in the first commit, and in a second commit `.gitlab-ci.yml` (matrix of three for `lint` and `test`, coverage to `coverage/py<V>` with artifact paths per version, Pyrefly `python-version` overridden per job, every job selecting its interpreter with `UV_PYTHON` and asserting `sys.version_info[:2]`, Ruff run once at `py313`, `publish` once on 3.15); the `.pre-commit-config.yaml` hooks stay on the development version (3.15) and are reviewed; the Ruff pin (0.17.6 in CI, 0.17.7 local) stays as existing practice. (FR-002, FR-004) {007}
- [x] T057 [US1] Edit the documents that state the version: `README.md`, `docs/working-agreements.md`, `docs/user-acceptance-testing.md` (the owner approves the text, the assistant edits it, never a Pass outcome), `CLAUDE.md` (Tooling, `python/` folder). (CHK003, CHK005) {007}
- [x] T058 [US1] Run the gate on each version with the documented command (Ruff once at `py313`; per version the `sys.version_info` assertion, Pyrefly `--python-version` and pytest with the version's coverage overrides `COVERAGE_FILE`, `--cov-report=html:` and `xml:`; record the coverage figure of each version); build the wheel and install and import it in a fresh environment per version. (SC-001, SC-004) {007}
- [x] T059 [US1] Present the commits for approval one at a time, in this order: `pyproject.toml` with `uv.lock`, then `.gitlab-ci.yml` (both T056), then the document edits (T057); commit each. {007}
- [x] T060 [US1] (owner) Run `/gl-mr` for M7; merge only when its pipeline is green on every matrix job (if the matrix cannot pull an image, M7 stays unmerged); a revert merge request is prepared; `/gl-sync`.

## Phase 6: User Story 2, the standards are enforced by guards (P1), mechanical branches

**Goal**: import sections, class layout and library logging are rules the suite enforces.

**Independent test**: planting a violation of each rule in a copy fails the matching guard with file and rule; the real tree passes.

### Branches 014-008 and 014-009, import sections

- [x] T061 [US2] Create the branch (`import-sections-package`); plan; record the collected count. {008}
- [x] T062 [US2] Add guard G-1 as `tests/infrastructure/test_import_sections.py` with the import-section helper added to `tests/infrastructure/source_scanner.py` (tests in `test_source_scanner.py`) and shared with the insert script (`contracts/guards.md`), scoped to `src/aoc_framework` and `tools` for this branch; first (amendment first) amend the constitution with `/speckit-constitution` in its own approved commit: the required section comments of G-1 and G-2 are structural labels, an exception to the "why, not what" comment rule beside the Arrange/Act/Assert one (PATCH by the constitution's rule for a clarification; the next free version, decided with the owner); then see the guard fail; mutation proof. (FR-005, FR-017, SC-002) {008}
- [x] T063 [US2] Confirm Ruff `I001` and `ruff format` leave the three comments in place for each case spiked in T039 (research R-07); record any documented exception. {008}
- [x] T064 [US2] Write the one-off insert script in git-ignored `local/` (uses the shared helper), run it over `src/aoc_framework` (36 files) and `tools` (5 files), 41 files in all, review the diff, and run `ruff format` and `ruff check`; empty groups are written `# None`. (FR-005) {008}
- [x] T065 [US2] Re-run behavior extraction for changed modules (the behavior files must not change); `ast.dump` comparison; gate on all versions; present the commits one at a time (the amendment of T062, then `refactor: add the three import sections to the package and tools`); commit each; (owner) at the merge confirm squash is off, and after `/gl-sync` check that `git log main` shows the amendment commit. {008}
- [x] T066 [US2] (owner) Run `/gl-mr` for M8; merge; `/gl-sync`.
- [x] T067 [US2] Create the branch (`import-sections-tests`); plan; extend G-1 to `tests/` (see it fail); run the insert script over `tests/` (293 files, split into two commits by tree unless the owner decides one commit: `tests/aoc_framework` and `tests/tools`, then the rest); gate on all versions; `ast.dump` comparison; record the red step of G-1 for `tests/` before the insert; commit `refactor(tests): add the three import sections to the tests`. (FR-005, FR-019) {009}
- [x] T068 [US2] (owner) Run `/gl-mr` for M9; merge; `/gl-sync`.

### Branch 014-010-class-layout

- [x] T069 [US2] Create the branch (`class-layout`); plan; record the collected count. {010}
- [x] T070 [US2] Add guard G-2 as `tests/infrastructure/test_class_layout.py` with the member classifier added to `tests/infrastructure/source_scanner.py` (tests in `test_source_scanner.py`) and shared with the reorder script (`contracts/guards.md`): production code only; a class with only fields or a docstring is not flagged; a test class is not scanned; confirm with the owner first the single definition of "custom method" in `contracts/guards.md` G-2 (CHK008); see it fail; mutation proof. (FR-006, SC-002) {010}
- [x] T071 [US2] Write the one-off reorder script in git-ignored `local/` using the same classifier; run it over the classes the guard selects (the count recorded by T009); review the diff. (FR-006) {010}
- [x] T072 [US2] Re-run behavior extraction for the changed modules and review any change of a documented table; `ast.dump` comparison (order-insensitive for class members); gate on all versions; present and commit `refactor: order the members of production classes under section comments`. (FR-006, FR-019) {010}
- [x] T073 [US2] (owner) Run `/gl-mr` for M10; merge; `/gl-sync`.

### Branch 014-011-logging

- [x] T074 [US2] Create the branch (`logging`); plan; record the collected count. {011}
- [x] T075 [US2] Add guards L-1, L-2 and L-3 in `tests/infrastructure/test_library_logging.py` per `contracts/guards.md` (reusing `source_scanner.py` for tree reading; a log-call scanner goes there only if a script shares it, otherwise in the guard module), settling the definition of "formats a token" (CHK009) and the treatment of `redaction.py` in L-1 and L-2 (exempt by a short allow-list in the guard, or restructure; covered in `LOGGING.md`, T091) with the owner first; L-3 also scans `tools`; add a test that importing `aoc_framework` with nothing configured emits no output and no "no handlers" warning; see them fail; mutation proofs. (FR-009, FR-010, SC-002) {011}
- [x] T076 [US2] Rename `log` to `logger` in the 7 `log = logging.getLogger(__name__)` lines of `src/aoc_framework` (`redaction.py:127` is handled as decided in T075); add the `NullHandler` to the `aoc_framework` logger in `src/aoc_framework/__init__.py`. (FR-009) {011}
- [x] T077 [US2] Review the 11 WARNING calls with the owner, one question per call whose level might change; record each level and reason in the section "WARNING levels" of `audit-baseline.md` (the one home of the record); a changed level gets a test first. (FR-011) {011}
- [x] T078 [US2] Re-run behavior extraction for the changed modules and `__init__`; gate on all versions; present and commit `feat: library logging etiquette (logger names, NullHandler) and its guards`. (FR-009, FR-010, FR-011) {011}
- [x] T079 [US2] (owner) Run `/gl-mr` for M11; merge; `/gl-sync`.

## Phase 7: User Story 5, existing code meets the standards (P2)

**Goal**: the existing code is audited again on its final shape and every finding is fixed or accepted with a reason.

**Independent test**: the A1 counts repeat the A0 counts on the final shape and every finding is fixed, accepted with a reason or deferred to an issue.

- [x] T080 [US5] Create the branch (`reaudit-a1`); plan. Re-run the A0 counts per tree and the judgment checks of the skills' checklists (`anti-patterns.md`, `testing-practices.md`, `bdd.md`); audit against the local drafts `local/PYTHON-local.md` and `local/LOGGING-local.md` plus the skill checklists (the documents do not exist yet); check by hand that the skills are portable (FR-013: no project term, resolvable links); write the findings table (file, rule, severity, proposed action) into `specs/014-python-standards/audit-a1.md`; no code changes. (FR-018) {012}
- [x] T081 [US5] (owner) Decide each finding: fix, accept (reason recorded in the file) or defer (an issue through `/gl-issue`); the assistant records only the owner's decisions; present and commit `docs: audit A1 and the owner's triage`. (FR-018) {012}
- [x] T082 [US5] (owner) Run `/gl-mr` for M12; merge; `/gl-sync`.
- [x] T083 [US5] Create the branch (`remediate-package`); plan; for every behavior-affecting finding write the test first and record the red step; a defect found gets a strict failing test first (red recorded), then the fix as its own commit in the branch; a defect the owner defers becomes an issue and a strict `xfail` test; fix the accepted findings in `src/aoc_framework`; re-run behavior extraction for each changed module; gate on all versions; commit `refactor: remediate the package findings of audit A1`. (FR-018, FR-019) {013}
- [x] T084 [US5] (owner) Run `/gl-mr` for M13; merge; `/gl-sync`.
- [x] T085 [US5] Create the branch (`remediate-tools`); plan; same method for `tools/` (strict failing test first, the fix as its own commit, deferred defects as an issue and a strict `xfail`); commit `refactor(tools): remediate the findings of audit A1`. (FR-018, FR-019) {014}
- [x] T086 [US5] (owner) Run `/gl-mr` for M14; merge; `/gl-sync`.
- [x] T087 [US5] Create the branch (`remediate-tests`); plan; fix the test-practice findings (same defect path as T083; empty `tests` cells of behavior rows, over-mocking, order dependence, weak or missing asserts, naming; scenario wording and steps; guard quality with the mutation proofs still holding; support typing and docstrings) first for `tests/aoc_framework` and `tests/tools`, then for `tests/bdd`, `tests/support`, `tests/infrastructure` (two merge requests when the owner decides the review is too large); no production change; `ast.dump` or equivalent proof that no assertion was weakened; commit `test: remediate the findings of audit A1`. (FR-018, FR-019) {015}
- [x] T088 [US5] (owner) Run `/gl-mr` for M15 (and the second request if split); merge; `/gl-sync`.

## Phase 8: User Story 2 continued, the documents are in force (P1)

- [x] T089 [US2] Create the branch (`documents`); plan. Change the guards that list the root documents to learn `PYTHON.md` and `LOGGING.md` and add text checks (each rule has its enforcement named; `CLAUDE.md` links both); see them fail; if a test pins the Principle VI pointer sentence, its commit follows the documents and precedes nothing else (documents first, pointer last, the one exception to the amendment-order rule); if the owner decides the A2 fixes of T094 are too large for this branch, the owner may add a branch. (FR-007, FR-008, FR-012) {016}
- [x] T090 [US2] Write `PYTHON.md` from `local/PYTHON-local.md` (draft status box and appendices removed): versions, the documented per-version command (Ruff once, the rest per version; exact lines from tasks T038 and T058; the pre-commit hooks run on the development version only), keyword calls, types, Google docstrings, import sections, class layout, errors, 88 columns, tests are code; each rule with its enforcement. (FR-007, FR-003) {016}
- [x] T091 [US2] Write `LOGGING.md` from `local/LOGGING-local.md`: library rules, levels (with the reviewed WARNING levels, referring to the record in `audit-baseline.md`), the treatment of `redaction.py`, secret handling, `warnings` versus logging, how to turn logs on, the how-to for applications and scripts that use the library; tests exempt. (FR-008) {016}
- [x] T092 [US2] Edit `CLAUDE.md` (the links to `PYTHON.md` and `LOGGING.md`; the Tooling and Layout sentences that T057 and T019 did not touch, including the `coverage/` bullet), `PYTEST.md` section 9 (pointer), `docs/README.md` and `README.md` document lists; and check that the exception sentence of `docs/working-agreements.md` section 7 (added by T019) still reads correctly. (FR-012) {016}
- [x] T093 [US2] Add the Principle VI pointer sentence with `/speckit-constitution` in its own approved commit; decide the version (the next free one after the earlier amendments, MINOR or PATCH reasoned in the commit text) with the owner; Sync Impact Report in the commit text, committed after the documents (the pointer names them); (owner) at the merge confirm squash is off for M16. (FR-017) {016}
- [x] T094 [US5] (owner decision 2026-12-15: its own branch `audit-a2`, created after M16 merges, so that A2 measures against the merged documents; the fixes are in that branch's merge request) Audit A2 against `PYTHON.md` and `LOGGING.md` and the skill checklists: repeat the A0 counts and judgment checks, fix the remaining findings in this branch before its merge request, repeat the by-hand portability check of FR-013, start the per-branch count table that T103 completes; write `specs/014-python-standards/audit-a2.md`; no open finding remains (every finding fixed, or accepted with a recorded reason); record this branch's collected-test count. (SC-005, SC-007) {016}
- [x] T095 [US2] Run the gate on all versions; present the commits one at a time (the documents first, then the amendment of T093); commit each. {016}
- [x] T096 [US2] (owner) Run `/gl-mr` for M16; confirm squash is off; merge; `/gl-sync`; check that `git log main` shows the pointer amendment commit.

## Phase 9: User Story 6, version 0.6.0 is released (P3)

- [x] T097 [US6] Create the branch (`close-out`); plan. Run `/speckit-converge` to confirm nothing in the spec, plan or tasks is left unbuilt; the spec status stays as it is until T102. (FR-021) {017}
- [x] T098 [US6] Run `uv run python -m tools.release --summary FILE` as a dry run and show the change-log entry (package changes: version floor, package logger, logger rename; repository-only changes: skills, plugins, removed folders, guards, documents); after approval run it with `--apply` (version in `_about.py` and `pyproject.toml`, `uv.lock`, `CHANGELOG.md`). (FR-020) {017}
- [x] T099 [US6] Run the gate on all versions (the version guard passes); present the commit; commit. {017}
- [x] T100 [US6] (owner) Run `/gl-mr` for M17; merge; `/gl-sync`.
- [x] T101 [US6] (owner) Run the history audit on the final commit (`uv run python -m tools.history_audit`, status 0); create the lightweight tag `v0.6.0` on the audited HEAD on `main` and push it to `origin` (working agreements section 7, step 3); run the audit again (status 0); push `main` and the tag to the `github` mirror by an approved, hand-run, never forced push; run the `publish` job; check the install and import on 3.13, 3.14 and 3.15 in fresh environments; attach the registry files to the GitHub Release (`uv run python -m tools.release_files`, an approved `gh release create … --verify-tag`); name the install-check command from the README "Installing" section and assert a green matrix on the final `main` commit; merge M18 only after this step, then run a final audit and an approved mirror push of that last commit, or state that M18 rides with the next release (the owner decides); if the full-history audit fails on an old commit, findings go to `tools/history_audit.toml` as accepted entries or the owner decides. (SC-008, SC-009) Recorded 2026-12-16 from the observed steps (details in `audit-a2.md` section 7): audit status 0 on `611ea9323592` before and after the tag; tag `v0.6.0` pushed to `origin`; `main` and the tag pushed to `github` (never forced); `publish` job succeeded and the registry lists 0.6.0; install and import of 0.6.0 from the registry on 3.13, 3.14 and 3.15 (the README "Installing" command, run in fresh environments); GitHub Release `v0.6.0` created with `--verify-tag` and `tools.release_files verify` reported the two registry files; matrix green on the final `main` commit (pipelines #269 and #270). Not done (owner decision): the second start of `publish` to see it fail at the registry check. M18: the owner chose a final audit and an approved mirror push of the last `main` commit after its merge.
- [ ] T102 [US6] Create the branch (`record-close-out`); record only the outcomes the owner reports for T101 (no outcome is invented); update `docs/user-acceptance-testing.md` only from the owner's reported cases; mark the spec status Implemented from the owner's report; tick this file; after T103 adds the count table, commit and merge request M18. {018}
- [ ] T103 [US6] Complete the per-branch count table (before plus added minus removed, one row per branch) in the audit A2 file, which T094 started (a section "Collected tests per branch"), in the branch created by T102, and quote it in the merge request M18. (SC-007) {018}
- [ ] T104 [US6] (owner) Run `/gl-mr` for M18; merge; `/gl-sync`.
- [x] T107 [US6] Fix `tools/release.py`: the release `--apply` failed on `uv lock --offline` (the lock covers wheels that are not in the uv cache); the tool now edits only the `version` line of the project's own entry in `uv.lock` and confirms with `uv lock --check --offline`; tests first, behavior file re-run, README and working agreements updated; branch `release-lock` (014-019), stacked on `close-out`, merged before T098. (FR-020, FR-019) {019}

## Phase 10: Polish and cross-cutting

- [ ] T105 Final search: the removed folder names appear only in the "Removed-folder allow-list" of `data-model.md`; no tracked file names `extract-python-behavior` outside history; also remove the finished scratch files of feature 014 from the git-ignored `local/` (the kept scan scripts and the drafts, and `red-014-015.txt`; the other red-run records, of branches 002 to 014, were removed with the owner's approval on 2026-12-14), listing them for the owner's approval first. (SC-006)
- [ ] T106 Update the memory note `project-python-logging-standards-plan` with the state of the feature; on "shut down" write the snapshot as the working agreements say.

## Dependencies and Execution Order

- Phase 1 (branch 000) first; its merge precedes everything. T007 (checklist review) must be done before any `/speckit-implement` run.
- Phase 3 (US3, 001) before everything else after 000, so later branches use the improved skills and one batch of file changes needs one restart.
- Phase 4 (US4, 002) next: every later count and rewrite works on the smaller tree.
- Phase 5 (US1) in order 003, 004, 005, 006, 007; G-0 is introduced in 004 and green for the whole tree after 006; the matrix is introduced in 007 only when the runner is confirmed.
- Phase 6 (US2 mechanical): G-1 (008, 009) before G-2 (010) before logging (011); the guards are introduced with the rewrite that satisfies them.
- Phase 7 (US5): A1 (012) after all mechanical branches; remediation production before tests (013, 014, 015).
- Phase 8 (US2 documents, 016) after remediation, so the documents describe a tree that complies.
- Phase 9 (US6, 017, 018) last; owner-only steps are recorded only from the owner's report.
- Story priority note: the owner moved US4 (P2) before US1 (P1) on purpose, to shrink every later count.

## Parallel Opportunities

- Within a branch: tasks marked [P] touch different files (for example T014 and T015).
- Nothing runs in parallel across branches; each merge precedes the next branch.

## Implementation Strategy

- MVP: Phase 3 (US3, skills and plugins) is independently valuable and low risk; the next increment is US1 (the versions).
- Incremental delivery: one merge request per branch, each green on its own; `main` is always releasable.
- Every branch is planned before it is started; this file's tasks are the outline, refined at that plan.

## Notes

- Tasks tagged with a branch are ticked in the next commit of that branch or a later one.
- `[x]` in `checklists/standards.md` is the owner's, never the assistant's.
