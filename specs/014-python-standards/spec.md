# Feature Specification: Python Standards, Skills and Cleanup

**Feature Branch**: `014-000-python-standards`

**Created**: 2026-12-13

**Status**: Implemented (closed out 2026-12-16: release 0.6.0, audited HEAD 611ea9323592, mirrored to GitHub the same day)

**Input**: User description: "Feature 014: Python standards, skills and cleanup. The framework runs on Python 3.13, 3.14 and 3.15; the project gets its own root `PYTHON.md` and `LOGGING.md`, enforced by guards; two project-agnostic skills (`python` and `pytest`) replace the old behavior skill and unneeded plugins are disabled; `src/aoc` and `src/utils` are removed; existing code and tests are audited against the new standards and remediated; one MINOR release 0.6.0."

## Terms

- **Supported versions**: Python 3.13, 3.14 and 3.15. The floor is 3.13; the default development version stays 3.15.
- **Newer-syntax forms**: the two forms that 3.15 accepts and 3.13 rejects and that the code uses today: a `lazy` import statement, and an `except A, B:` clause without parentheses; a third rule requires `from __future__ import annotations` in every module with a `TYPE_CHECKING` block or an annotation that names a class defined in the same module at or after that annotation (a self-reference or forward reference).
- **Import sections**: the three commented blocks at the top of a module, after its docstring: standard libraries, third-party packages, local application (an empty block is written `# None`).
- **Class layout**: the order of the members of a production class, each group opened by a section comment and sorted alphabetically: initialization, public methods, properties, private methods, dunder methods.
- **Library logging**: the rules for code that other programs import: one module logger named `logger`, a no-op handler on the package logger, and no configuration of handlers, levels or the root logger.
- **Guard**: an automated test that fails when the tree breaks a rule (the project's existing term).
- **Skill**: a folder under `.claude/skills/` that tells the assistant how to do a kind of task. The two skills of this feature are **project-agnostic**: they contain no name, path or rule of this project, so a copy works in any project.
- **Audit**: a read-only count and review of the code against the standards, recorded in a findings table. **A0** is the baseline measured in branch 014-000 and recorded in `audit-baseline.md` of this feature's folder (pending until task T009; the figures in the plan's Scale/Scope are a pre-baseline estimate), **A1** the re-audit after the mechanical branches, **A2** the final audit.
- **Remediation**: fixing the accepted findings of A1 without changing what the framework does.
- **Guard identifiers**: G-0 newer syntax, G-1 import sections, G-2 class layout, L-1 to L-3 library logging (full definitions in `contracts/guards.md`).
- **Mutation proof**: a deliberate violation planted in a temporary copy of the tree that the guard must reject, while the real tree passes.
- **Spike**: a throw-away trial on a scratch copy outside the tree; it changes no tracked file except the record of its findings in `research.md`.
- **Behavior files**: the reviewable tables under `behavior/`, one per source file, that record what each module is meant to do.
- **Close-out**: the release branch (014-017) and its record branch (014-018).
- **History audit**: `tools/history_audit.py`, the read-only audit of the whole git history that the owner runs before publication.
- **Amendment**: a change of the constitution, made in its own approved commit with the Sync Impact Report in the commit text.
- **Thresholds used in this feature**: coverage at least 90% and never below the figure before the branch; the suite time is reported per branch and a note is made if it more than doubles (no failing threshold); the portability check of a skill searches for the project's own names (the project name, `aoc`, `aoc_framework`, host and folder names); a WARNING level changes only when the call reports an expected situation, decided with the owner call by call.

## Clarifications

### Session 2026-12-13 (owner decisions while planning this feature)

- Q: Which Python versions? -> A: 3.13, 3.14 and 3.15; the package, `tools/` and `tests/` all run on all three. Lint, type check and tests run on each version; coverage reports go to `coverage/py313`, `coverage/py314`, `coverage/py315`.
- Q: Where do the extra interpreters live? -> A: in a git-ignored folder `python/` at the project root, installed with `uv python install ... --install-dir python`.
- Q: Import sections and class layout? -> A: keep the three commented import sections in all code, guard and one-off insert script; class member order with section comments for production code only (test classes exempt); `@property` pairs are their own section between public and private methods; dataclasses and exception classes are included when they define any custom method.
- Q: Documents? -> A: root `PYTHON.md` and `LOGGING.md`, beside `PYTEST.md`, linked from `CLAUDE.md`. Google docstrings and 88 columns stay. `LOGGING.md` is written for a library, tests may override logging, and it holds a how-to for applications and scripts that use the library.
- Q: Skills? -> A: a project-agnostic `python` skill and an enhanced, project-agnostic `pytest` skill (behavior extraction as `/pytest extract-behavior <path>`, test practices, BDD). The old `extract-python-behavior` skill is removed. Both skills are used automatically by the assistant when relevant. They are first written in `local/python-skill/` and `local/pytest-skill/` and promoted into `.claude/skills/` by this feature.
- Q: Plugins? -> A: set to `false` in the tracked `.claude/settings.json` (not deleted): `ecc@ecc`, `gitlab@anthropic-plugin-directory`, `git-pr-workflows`, `feature-dev`, `unit-testing`, `developer-essentials`, `comprehensive-review`, the user-level `tui-master`, and `python-development` (in the same change that provides the new skill). Kept: `modern-python`, `pr-review-toolkit`, `skill-creator`. The settings change and the skills are delivered together so VS Code needs one restart.
- Q: `src/aoc` and `src/utils`? -> A: removed; the owner's solutions live in their own repository and use the published package. The import-boundary guards that forbid `aoc`, `utils` and `tools` stay.
- Q: Existing code? -> A: audited against `PYTHON.md`, `LOGGING.md`, `PYTEST.md` and the checklists of the two skills, then remediated by tree (production code before tests).
- Q: Release? -> A: one MINOR release, 0.6.0 (`requires-python`, the package logger and its rename are package changes).
- Q: Where is the work recorded? -> A: this specification, plus the local drafts it restates (`local/PYTHON-implement.md`, `local/PYTHON-local.md`, `local/LOGGING-local.md`), which are not committed.
- Q: Should constitution Principle VI gain a sentence that code MUST follow `PYTHON.md` and `LOGGING.md`? → A: Yes, one pointer sentence (as Principle VIII does for `PYTEST.md`), restating no rules; it is the fourth amendment, in the documents branch (014-016).
- Q: Is running the checks on all three versions locally a repository script or a documented command? → A: A documented command (a short loop in `PYTHON.md`); the CI matrix is the gate; no new tool code.
- Q: Is there a guard test for skill portability? → A: No guard; portability (no project term, resolvable links) is checked by hand and by the audit at each skill change.
- Q: What is the remediation threshold? → A: Every audit finding is fixed unless the owner accepts it with a reason recorded in the audit files; no severity cut-off.
- Q: Are the tree-wide rewrites split by tree? → A: Yes: package and tools first, tests second, each part its own branch and merge request, with its own gate.

### Deferred (decided at the branch concerned, not now)

- The level of each of the 11 WARNING log calls.
- Whether `.claude/skills/pytest` stays in the Ruff exclusion list (decided with the skills branch 014-001).

## User Scenarios & Testing *(mandatory)*

### User Story 1 - The framework runs on three Python versions (Priority: P1)

A user or maintainer with Python 3.13, 3.14 or 3.15 installs the framework, runs its checks and its tests, and gets the same green result on each.

**Why this priority**: the version floor changes what every later rewrite touches, and it widens who can use the published package.

**Independent Test**: on each of the three versions, in an environment under `python/`, run the lint, the type check and the full test suite; all pass with coverage at least 90%.

**Acceptance Scenarios**:

1. **Given** the tree after this story, **When** a guard scans `src`, `tools` and `tests`, **Then** no `lazy` import and no unparenthesized `except A, B:` is found, and every module with a `TYPE_CHECKING` block starts with the future import.
2. **Given** a fresh environment on 3.13, **When** the wheel is installed and the package imported, **Then** it imports and its public functions run.
3. **Given** the pipeline, **When** it runs, **Then** lint and test jobs run once per supported version and each writes its coverage report to its own folder.
4. **Given** a deliberate `lazy import` added to a module, **When** the guard runs, **Then** it fails and names the file and line.

---

### User Story 2 - The project has its own Python and logging standards, enforced (Priority: P1)

A contributor reads `PYTHON.md` and `LOGGING.md`, writes code that follows them, and the suite refuses code that does not.

**Why this priority**: the standards are the lasting result of the feature; without enforcement they decay.

**Independent Test**: add a violation of each rule to a copy of the tree; the matching guard fails with a message that names the file and the rule; the real tree passes every guard.

**Acceptance Scenarios**:

1. **Given** a module without the three commented import sections, **When** the import guard runs, **Then** it fails; **Given** the one-off script ran over the tree, **Then** every module passes.
2. **Given** a production class whose members are out of order or lack the section comments, **When** the layout guard runs, **Then** it fails; a test class, or a class with only fields, is not flagged.
3. **Given** a library module that logs through a variable not named `logger`, adds a handler, sets a level or calls `basicConfig`, **When** the logging guards run, **Then** they fail.
4. **Given** a log call that formats a token, **When** the guard runs, **Then** it fails.
5. **Given** the package imported by a program, **When** the program configures nothing, **Then** the library emits no output and no "no handlers" warning.
6. **Given** the root documents `PYTHON.md` and `LOGGING.md`, **When** a reader opens `CLAUDE.md`, **Then** both are linked, and each rule in them names how it is enforced (FR-007, FR-008, FR-012).

---

### User Story 3 - Portable skills replace the old one and unneeded plugins are off (Priority: P1)

The assistant uses a `python` skill when Python code is written or reviewed, and the `pytest` skill (including behavior extraction and BDD) when tests are written. The old `extract-python-behavior` skill is gone, and plugins the project does not need no longer load.

**Why this priority**: every later branch uses these skills, and the plugin noise (hundreds of unused skills and agents, connections that cannot authenticate) wastes the assistant's context.

**Independent Test**: after one VS Code restart the skill list shows `python` and `pytest`, not `extract-python-behavior`; no agent, skill or command of a disabled plugin is listed; `/pytest extract-behavior <path>` writes behavior files under `behavior/`.

**Acceptance Scenarios**:

1. **Given** the two skill folders, **When** they are reviewed by hand, **Then** no project-specific term is found and every referenced file exists.
2. **Given** the project guards that read the old skill, **When** they run, **Then** they read the new location and name and pass.
3. **Given** `.claude/settings.json`, **When** read, **Then** the listed plugins are `false` and the kept ones `true`.
4. **Given** a module without a behavior file, **When** tests for it are requested, **Then** the assistant first runs the extraction and shows the result for review.

---

### User Story 4 - The repository is the framework only (Priority: P2)

A reader of the repository finds the framework, its tools, tests and documents, and no placeholder solutions or helper modules. A solutions repository can still use the framework.

**Why this priority**: the two folders were examples "to be removed"; removing them early shrinks every later count.

**Independent Test**: `src/aoc` and `src/utils` do not exist; the wheel contents are unchanged; the boundary guards still reject an import of `aoc`, `utils` or `tools` by the package.

**Acceptance Scenarios**:

1. **Given** the tree after removal, **When** the suite runs, **Then** it passes with coverage unchanged.
2. **Given** a planted `import utils` in the package, **When** the boundary guard runs, **Then** it fails as before.
3. **Given** the documents and the constitution, **When** searched, **Then** only the "Removed-folder allow-list" of `data-model.md` still names the removed folders.

---

### User Story 5 - Existing code meets the new standards (Priority: P2)

The existing production code and tests are audited against the standards and skill checklists, the owner decides each finding, and the accepted findings are fixed with no change in behavior.

**Why this priority**: standards that only apply to new code leave the old code as the example people copy.

**Independent Test**: the final audit A2 repeats the baseline counts and judgment checks and shows no open finding; the collected-test count is reconciled.

**Acceptance Scenarios**:

1. **Given** the baseline A0, **When** the re-audit A1 is run after the mechanical branches, **Then** a findings table lists file, rule, severity and proposed action, and the owner marks each fix, accept (with reason) or defer.
2. **Given** a fix that changes behavior, **When** it is made, **Then** a strict failing test comes first and the change is its own commit.
3. **Given** a changed module, **When** its branch ends, **Then** its behavior file is re-run and reviewed.

---

### User Story 6 - Version 0.6.0 is released (Priority: P3)

The maintainer releases 0.6.0 through the existing flow and the install works on all three versions.

**Why this priority**: the package changes (version floor, package logger, logger rename) must reach users with a change-log entry.

**Independent Test**: the registry holds 0.6.0, installs and imports on 3.13, 3.14 and 3.15, and its GitHub Release has the same files.

**Acceptance Scenarios**:

1. **Given** the close-out, **When** the version bump runs, **Then** the change log gains a 0.6.0 entry and the version guard passes.
2. **Given** the owner-run history audit, **When** it runs on the final commit, **Then** it exits 0.

---

### Edge Cases

- A module whose imports are all in the local group: the two empty groups are written `# None`. A module with no imports at all has no sections; a module with only function-level imports has three sections, each `# None`.
- A class with only fields, or only a docstring: nothing to order, not flagged. A dataclass with one custom method is ordered. A test class is never ordered.
- A name in an annotation that 3.13 evaluates at definition time: the module uses deferred annotations or a quoted name where the spike shows it is needed; pytest-bdd step annotations keep real imports.
- `ruff format` writes `except` differently per target version: the checked-in target is the floor, 3.13.
- The assistant's skill loading is the model's judgment, not a guarantee: the project's contributor guide asks that the skills be used.
- A disabled plugin that someone still needs: set its entry back to `true` (one restart).
- A later solutions folder inside a checkout: the boundary guards keep it out of the package and the history audit flags puzzle material.
- The history audit still scans old commits that contained `src/aoc`: its rules and accepted entry for that path stay.
- The three coverage runs write to separate folders so they do not overwrite each other.
- A third-party package unavailable on one version: found in the spike and recorded before any rewrite.
- A rewrite that breaks a test or a version: fixed forward in its branch; if it cannot be, the branch's merge request is not merged (branches are never deleted).
- A version that turns red after a merge: the prepared revert merge request restores `main`; the rule "Pipelines must succeed" makes this rare.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: The package, `tools/` and `tests/` MUST satisfy three rules, and a guard MUST fail when any is broken: (1) no `lazy` import; (2) no unparenthesized `except A, B:`; (3) every module that has a `TYPE_CHECKING` block, or in which an annotation names a class defined in the same module at or after that annotation (a self-reference or a forward reference), starts with `from __future__ import annotations`.
- **FR-002**: The project MUST support Python 3.13, 3.14 and 3.15: `requires-python` is `>=3.13`, the classifiers list the three versions, Ruff targets 3.13, and the type checker runs per version. FR-002 is met when branch 014-007 is merged; the interim exclusion of unrewritten test trees in 014-004 to 014-006 does not count.
- **FR-003**: Interpreters for the extra versions MUST live in the git-ignored folder `python/`, and a documented command MUST run the checks and tests on each version (the recorded command in `research.md` R-02 is used until `PYTHON.md` states it in 014-016).
- **FR-004**: The pipeline MUST run lint and test jobs for each supported version, publish once, and write coverage reports to `coverage/py313`, `coverage/py314` and `coverage/py315`.
- **FR-005**: Every module under `src/aoc_framework`, `tools/` and `tests/` MUST have the three commented import sections after its docstring (a `from __future__` line comes first, before the sections; a module with no imports at all, including an empty `__init__.py`, has no sections, and a module whose only imports are inside functions has the three sections, each `# None`), and a guard MUST enforce it; a one-off script MUST add them to existing files without changing behavior, applied per tree (package and tools, then tests).
- **FR-006**: Every production class with a custom method (including dataclasses and exception classes) MUST order its members under the section comments of its non-empty groups (of the five: initialization, public methods, properties, private methods, dunder methods), alphabetized within each, with fields, Enum members, `__slots__` and nested classes before the initialization section, and a guard MUST enforce it; test classes are exempt; the reorder is applied per tree (package and tools, then tests).
- **FR-007**: A root `PYTHON.md` MUST state the Python standard (versions, call convention, type hints, docstrings, import sections, class layout, errors, line length, tests are code), each rule with its enforcement.
- **FR-008**: A root `LOGGING.md` MUST state the logging standard for a library, including levels, secret handling, `warnings` versus logging, how to turn logs on, and a how-to for applications and scripts that use the library; tests are exempt.
- **FR-009**: Library modules of `src/aoc_framework` that log MUST use a module logger named `logger` created with `logging.getLogger(__name__)`; the `aoc_framework` logger MUST carry a `logging.NullHandler`; library code MUST NOT add other handlers, set levels, call `basicConfig` or disable logging; guards MUST enforce these.
- **FR-010**: No log call in `src/aoc_framework` or `tools` MUST format a token; a guard MUST fail when one does.
- **FR-011**: The level of each WARNING log call MUST be reviewed with the owner and recorded; changed levels MUST be tested.
- **FR-012**: `CLAUDE.md` MUST link `PYTHON.md` and `LOGGING.md` and describe the skills, the enabled plugins and why.
- **FR-013**: A project-agnostic `python` skill and an enhanced project-agnostic `pytest` skill MUST be in `.claude/skills/`, with no project-specific term, resolvable references, and an override rule that gives the project's documents precedence; this is checked by hand and in the audits, with no guard test.
- **FR-014**: Behavior extraction MUST be available as `/pytest extract-behavior <path>`; the old `extract-python-behavior` skill MUST be removed and every guard and document that named it MUST use the new location.
- **FR-015**: In `.claude/settings.json`, in the same change that provides the skills, these nine plugin keys MUST be `false`: `ecc@ecc`, `gitlab@anthropic-plugin-directory`, `git-pr-workflows@claude-code-workflows`, `feature-dev@anthropic-plugin-directory`, `unit-testing@claude-code-workflows`, `developer-essentials@claude-code-workflows`, `comprehensive-review@claude-code-workflows`, `tui-master@claude-plugin-marketplace` (a new project key that overrides the user scope) and `python-development@claude-code-workflows`; and these three MUST be `true`: `modern-python@trailofbits`, `pr-review-toolkit@anthropic-plugin-directory`, `skill-creator@anthropic-plugin-directory`. The suffixes are those of `contracts/plugin-settings.md`; they are confirmed against the installed plugin list when the file is edited (T021).
- **FR-016**: `src/aoc` and `src/utils` MUST be removed with every tracked text that describes them (documents, constitution, guards' sample text); the import-boundary guards MUST remain and still forbid `aoc`, `utils` and `tools`.
- **FR-017**: The constitution MUST be amended four times, each in its own approved commit with a Sync Impact Report: the layout change (4.1.0, branch 014-002); the supported versions and the Ruff target (4.2.0, 014-004); a small amendment that states that the section comments required by guards G-1 and G-2 are structural labels, an exception to the "why, not what" comment rule beside the Arrange/Act/Assert one (014-008); and one pointer sentence in Principle VI that code MUST follow `PYTHON.md` and `LOGGING.md`, restating no rules (014-016). The versions of the last two are decided at their tasks (a PATCH for the clarification, the pointer reasoned MINOR or PATCH); a merge request that holds an amendment is merged without squash.
- **FR-018**: The existing code MUST be audited three times (A0, A1, A2) against the standards and skill checklists (A1 against the local drafts of `PYTHON.md` and `LOGGING.md`, because the documents do not exist yet; the findings still open at A2 are fixed in 014-016 before its merge request); every finding MUST be fixed unless the owner accepts it with a reason; findings, owner decisions and accepted exceptions MUST be recorded in the audit file.
- **FR-019**: Remediation MUST NOT change behavior; a defect found MUST get a strict failing test and its own commit; changed modules MUST get their behavior files re-run.
- **FR-020**: The release MUST be 0.6.0, with a change-log entry that names the package changes (version floor, package logger, logger rename) and the repository-only changes.
- **FR-021**: Every branch MUST be planned and approved on its own, tests first with a recorded failing step, and every commit and merge request MUST be approved separately.

### Key Entities

- **Supported version**: one of 3.13, 3.14, 3.15; has an interpreter in `python/`, an environment, a pipeline job and a coverage folder.
- **Guard**: a rule check with an input (a tree), a pass condition, and a failure message that names file and rule; kinds: newer-syntax, import sections, class layout, logger, library logging, token in log call.
- **Standard document**: `PYTHON.md`, `LOGGING.md` (new), `PYTEST.md` (updated); rules, reasons, examples from this repository, enforcement.
- **Skill**: a folder with an entry file and references; `python` and `pytest`.
- **Plugin setting**: a plugin name and a boolean in the project settings.
- **Finding**: file, rule, severity, proposed action, owner decision (fix, accept with reason, defer).
- **Branch**: a unit of work with its own plan, tests, gate, commit and merge request; `014-000` to `014-018`.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: On each of Python 3.13, 3.14 and 3.15 the lint, the type check and the full test suite pass, with coverage at least 90%, and the three reports are in three separate folders. This holds from the end of branch 014-007; the interim Ruff exclusion of 014-004 to 014-006 does not count as done.
- **SC-002**: Each of the new guards fails on a deliberate violation (a mutation proof) and passes on the tree.
- **SC-003**: After one restart the assistant's skill list contains the two skills, lacks the removed skill, and lists no agent, skill or command of a disabled plugin.
- **SC-004**: The wheel built after the removal contains exactly the files it contained before (only generated metadata may differ: version, `Requires-Python`, classifiers), and installs and imports on all three versions.
- **SC-005**: The final audit A2 shows zero open findings; every finding is fixed or accepted with a recorded reason.
- **SC-006**: A search finds the removed folder names only in the "Removed-folder allow-list" of `data-model.md`.
- **SC-007**: The collected-test count is reconciled for each branch (new tests listed, none lost).
- **SC-008**: Release 0.6.0 is installed from the registry on all three versions and its GitHub Release has the same files.
- **SC-009**: The history audit exits 0 on the release commit tagged `v0.6.0` (the record branch M18 is audited by the final step of T101 or with the next release).

## Assumptions

- Python API differences between 3.13, 3.14 and 3.15 beyond the two syntax forms are found by the spike (T039) and the per-version full suite; there is no separate requirement for them.
- The CI runner can pull the three Python images; the owner checks this in branch 014-003, before the matrix is introduced.
- The 3.13 and 3.14 spike finds no dependency that is missing on those versions; if it does, a branch is added before the rewrites.
- The skills drafts in `local/` are the accepted content; promoting them is a copy plus project guard and document updates.
- The owner's solutions repository needs no change from this feature.
- Auto-use of skills is the assistant's judgment; the contributor-guide line is the project's only lever.
- `main` is protected: all changes arrive through merge requests; the mirror push and release steps stay owner actions.
- Earlier specifications keep their wording as history.
