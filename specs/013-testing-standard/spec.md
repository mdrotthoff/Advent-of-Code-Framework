# Feature Specification: The Testing Standard

**Feature Branch**: `013-000-testing-standard`

**Created**: 2026-12-12

**Status**: Draft

**Input**: User description: "Feature 013: the testing standard. A root `PYTEST.md`, referenced by `CLAUDE.md`, becomes the one testing standard of the framework (constitution 3.4.0, Principle VIII amended), and the whole test tree is brought into line with it, delivered by ratchet, one merge request per package, with no package change and no release. The work runs from the standard itself to the close-out: marks and guards, the test layout, the retrofit of every package, behavior files, and the final strict guards."

## Terms

- **The standard**: the root document `PYTEST.md`. It says how a test is written, named, placed and marked, how BDD scenarios and behavior files are organised, and what the coverage gate counts. The constitution (Principle VIII) points to it and still governs; `CLAUDE.md` references it and keeps only what the standard does not say.
- **Kind mark**: exactly one of `unit`, `integration`, `bdd`, `infrastructure` on every test. **Stacking mark**: `slow`, `debug` or `flaky`, added beside the kind mark.
- **In-scope module**: a non-empty Python module under `src/aoc_framework` (32 today, not counting `__init__.py`) or `tools/` (5 today), plus the non-empty package `__init__.py` files of `src/aoc_framework` (4 today, which the behavior-file skill covers): 41 in all. `src/aoc` and `src/utils` are **out of scope**: they are examples, are not part of the framework, and stay in place until a separate piece of work removes them.
- **Infrastructure test**: a guard of the repository itself (project file, versions, lock file, build contents, documents, call sites, marker rules), not a test of one module. Today these live in `tests/repository` and `tests/infra` (22 test files, 181 tests).
- **Spec folder**: a folder `tests/bdd/<NNN-slug>/`, named like the folder `specs/<NNN-slug>/` whose scenarios it automates.
- **Test style**: a docstring on every test; the labels `# Arrange`, `# Act` (or `# Act / Assert` around an expected exception) and `# Assert` in the body; type annotations on every test, helper and fixture wherever a type can be named.
- **Behavior file**: one Markdown file per in-scope module under `behavior/`, mirroring the source path (`behavior/src/aoc_framework/users/naming.md`), with a table of cases per public callable. It is written by the tracked project skill `extract-python-behavior`.
- **Legacy list**: a reviewed file naming the tests or modules that do not yet meet a rule. It may only shrink: an entry can be removed, never added.
- **Ratchet**: delivering a rule in steps by a guard plus a legacy list (or per-package Ruff ignores) that shrink to nothing, so each merge request leaves the whole suite green.
- **Transition status**: a table in `PYTEST.md` that says which rule is enforced yet and by which merge request; it is deleted at close-out.
- **Owner-only step**: a step only the owner can do (merging in GitLab, the full-history audit, the mirror push). The assistant records its result only from the owner's report.

## Clarifications

### Session 2026-12-12 (owner decisions while planning this feature)

- Q: Do the tests of `src/aoc_framework` move under a `tests/src/` folder? → A: No. `tests/aoc_framework` and `tests/tools` stay where they are; only the BDD files move.
- Q: Where do the BDD files go? → A: To `tests/bdd/<NNN-slug>/`, one folder per spec, a feature file beside its test file.
- Q: What happens to `tests/repository` and `tests/infra`? → A: They merge into one flat `tests/infrastructure/` with the kind mark `infrastructure`.
- Q: What about `src/aoc` and `src/utils`? → A: They are excluded from the standard, from behavior files and from coverage, and their existing four test files (`tests/aoc`, `tests/utils`) are removed. The folders themselves stay.
- Q: Which marks are adopted? → A: `infrastructure`, `slow`, `debug` and `flaky` next to `unit`, `integration` and `bdd`.
- Q: How strict is the test style? → A: A docstring on every test, the labelled Arrange/Act/Assert comments, and mandatory annotations wherever a type can be named. The labels are a recorded exception to "comments explain why, not what".
- Q: Are behavior files optional? → A: No. They are mandatory for the in-scope modules, with a guard.
- Q: How is the existing suite brought into line? → A: By ratchet, one merge request per package, with a legacy list that only shrinks.
- Q: Is this feature a release? → A: No. It changes no package code (working agreements, section 7), so there is no version bump and no change-log entry.
- Q: Which numbering? → A: Feature 013 with Spec Kit; the branch that develops the feature is `013-000-testing-standard`, later branches are `013-001-…` onward.

### Session 2026-12-12 (clarify skill)

- Q: Do the BDD step functions need the labelled Arrange/Act/Assert comments? → A: No. A step carries a docstring and annotations only; the labels are required on test functions, and a scenario keeps its Gherkin form.
- Q: At what level does the legacy list of the style guard record what is not yet compliant? → A: Per test file: one entry per path, with a reason and the merge request that removes it.
- Q: Which specification folder takes `private_writes.feature`? → A: `002-page-caching`. Its Covers lines are `FR-015` (specification 002: cache files are owner-only) plus `feature 001 FR-006` (a cross-reference), and it was added by the page-caching feature; the cross-reference stays as written.
- Q: How is the `users` package (554 tests) split into three retrofit merge requests? → A: By sub-package, balanced by test count: users-a `store`, `registry`, `store_core`, `legacy`, `book`, `_aocd` (184); users-b `paths`, `plain_browser`, `acquire`, `browser` (179); users-c `accounts`, `errors`, `models`, `registration`, `manual`, `redaction`, `public_api`, `naming` (191). The counts are re-taken when each merge request is planned.
- Q: Which modules does the behavior-file guard cover? → A: The 32 modules of `src/aoc_framework`, the 5 of `tools/` and the 4 non-empty `__init__.py` files of `src/aoc_framework` (41), because the skill includes `__init__.py`; empty `__init__.py` files are not covered.
- Q: How often is `main` mirrored to the `github` remote during the feature? → A: Once, at close-out, after the owner's full-history audit exits 0 on the final commit; the intermediate merge requests are not mirrored.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - One document says how to test (Priority: P1)

A contributor (the owner or an assistant) who has to add or change a test opens `PYTEST.md` and finds how to write it, where to put it, which mark to give it, how to name it and what the style is. The constitution and `CLAUDE.md` point to the same document and do not contradict it.

**Why this priority**: Everything else (the guards, the moves, the retrofit) enforces what this document says. Without it nothing can be checked.

**Independent Test**: With only this story delivered, the root document exists and is complete, `CLAUDE.md` references it, the constitution is at 3.4.0 and points to it, and the document tests pass; the rest of the suite is unchanged.

**Acceptance Scenarios**:

1. **Given** the repository, **When** the root of the project is listed, **Then** `PYTEST.md` is there, tracked, and it contains the layout, marks, naming, style, BDD, behavior-file and coverage rules, with a Transition status table.
2. **Given** `CLAUDE.md`, **When** it is read, **Then** it names `PYTEST.md` as the testing standard, repeats none of its rules, and records the Arrange/Act/Assert labels as the exception to its comment rule.
3. **Given** the constitution, **When** it is read, **Then** it is at version 3.4.0 with the Last Amended date set, Principle VIII points to the standard and still states the no-network, test-first, parallel and 90% coverage rules, and a guard test fails if either document stops referencing the standard.
4. **Given** the standard and `CLAUDE.md`, **When** a rule is changed in one, **Then** the other does not need the same edit (DRY).

---

### User Story 2 - The suite refuses what the standard forbids (Priority: P2)

A reviewer does not have to remember the rules: the test run itself fails when a test has no kind mark or two, sits in the wrong place for its mark, lacks a docstring or the labels, or (through Ruff) lacks annotations. The rules arrive as a ratchet, so the suite stays green at every merge.

**Why this priority**: Guards turn the standard from advice into a gate and make the retrofit measurable.

**Independent Test**: Add a deliberately wrong test (wrong folder, missing mark, no docstring) and see the right guard fail with a message that names the test and the rule; remove it and the suite is green.

**Acceptance Scenarios**:

1. **Given** a test under `tests/infrastructure/`, **When** it carries a mark other than `infrastructure`, **Then** the root rule fails it; a `bdd` test outside `tests/bdd/` fails the same way once the move is done.
2. **Given** the stacking marks, **When** a test carries `slow`, `debug` or `flaky` beside its kind mark, **Then** it is accepted; `debug` tests run only with `--run-debug` or `--run-all`, and an unregistered mark is an error.
3. **Given** the style guard and its legacy list, **When** a test in a file not on the list lacks a docstring or a label, **Then** the guard fails; **and** when a file on the list already complies, the guard fails until the entry is removed.
4. **Given** Ruff with all rules enabled, **When** a package's per-package ignore for annotations and docstrings is deleted, **Then** only that package's tests are checked more strictly, and the other packages are unaffected.
5. **Given** the coverage gate, **When** the suite runs, **Then** the 90% branch coverage is measured over `src/aoc_framework` and `tools` only, and the removal of the `aoc` and `utils` tests does not lower it.

---

### User Story 3 - Scenarios are found by spec (Priority: P3)

The BDD scenarios live in `tests/bdd/<NNN-slug>/`, one folder per specification, so a reader who has a spec finds its scenarios in one place. Shared fixtures that the scenarios and other tests use are defined once in `tests/support/`. The guards of the framework boundary still scan every test file, including the moved ones.

**Why this priority**: It changes where 70 files live and is the riskiest mechanical change, so it needs the marks and guards of story 2 first.

**Independent Test**: The collected BDD scenario count is the same before and after the move; the 35 feature files sit under `tests/bdd/` as mapped; no `bdd/` folder remains under `tests/aoc_framework`; a forbidden import placed in a moved BDD file is still reported by the boundary guard.

**Acceptance Scenarios**:

1. **Given** the 35 feature files (specification 001: 9, 002: 8, 003: 8, 004: 7, 005: 2, 006: 1), **When** the move is done, **Then** each is in the folder of the specification that added it, beside a `test_<topic>_bdd.py`, with its `# Covers:` comments unchanged; `private_writes.feature`, whose Covers text cites a cross-reference to specification 001, goes to 002.
2. **Given** the fixtures that the BDD files take from parent conftests (26 files), **When** the move is done, **Then** they are defined in `tests/support/` and registered by the conftests that need them, with no copy.
3. **Given** the merge of `tests/repository` and `tests/infra`, **When** it is done, **Then** all 181 guard tests run from `tests/infrastructure/` with the mark `infrastructure`, every depth-dependent path works, and the one reviewed audit entry that names a moved file is updated so the history audit still exits 0.
4. **Given** the boundary guard (rules T1 and T2), **When** it runs, **Then** it scans `tests/bdd` as well as `tests/aoc_framework`.

---

### User Story 4 - Every test meets the style (Priority: P4)

Every test of `src/aoc_framework`, `tools/`, the BDD scenarios and the infrastructure guards (about 1,535 test functions) has a docstring, the labelled Arrange/Act/Assert comments and type annotations, delivered package by package, each in its own merge request, with no assertion weakened and no behavior changed.

**Why this priority**: It is the largest part of the work, and it is purely mechanical once the guards exist.

**Independent Test**: After a package's merge request, its legacy entries and its Ruff ignores are gone, the guard and Ruff pass for it, the number of tests and the coverage are unchanged, and every test of the package reads against the standard.

**Acceptance Scenarios**:

1. **Given** a package, **When** its merge request is merged, **Then** none of its tests is on the legacy list, none needs a Ruff ignore for annotations or docstrings, and the collected test count of the package is unchanged.
2. **Given** a test whose name does not say the condition and the expected result, **When** it is retrofitted, **Then** it is renamed only where unclear (not machine-checked) and the rename is recorded in the merge request.
3. **Given** the packages `_about`, `private_files`, `package`, `cache`, `site`, `users` (three merge requests), `tools`, the infrastructure guards and the BDD steps, **When** all are merged, **Then** both the legacy list of the style guard and the Ruff per-package ignores are empty.

---

### User Story 5 - Every in-scope module has behavior files (Priority: P5)

A reviewer or the owner opens `behavior/` and finds, for each in-scope module, a reviewed table of what it does in each case. A guard fails for a module without a file and for a file without a module; a row without a test is a missing test and becomes one.

**Why this priority**: It makes the intended behavior reviewable and links the tests to it, but it needs the retrofitted tests to cross-check against.

**Independent Test**: Delete one behavior file and the guard names the module; rename a module and the guard names the orphan file; with all files present the guard passes with an empty legacy list.

**Acceptance Scenarios**:

1. **Given** the 32 modules and 4 non-empty `__init__.py` files of `src/aoc_framework` and the 5 modules of `tools/`, **When** the skill has run and the owner has reviewed the files, **Then** each module has its behavior file and no `NEEDS REVIEW` note is removed silently.
2. **Given** a behavior row with no test, **When** it is found, **Then** a test is written first (red, then green) in the same merge request; a bug found while reading is raised as an issue, not fixed in passing.
3. **Given** the guard with its legacy list, **When** the last module is covered, **Then** the list is deleted and the guard is strict.

---

### User Story 6 - The transition is closed (Priority: P6)

The Transition status table, both legacy lists and their handling are removed, the guards are strict, the owner's full-history audit passes, and the result is mirrored to the public repository by the usual approved hand-run push.

**Why this priority**: It is the last step and only makes sense when everything else is merged.

**Independent Test**: No file named `legacy_*` remains, `PYTEST.md` has no Transition table, a mutation (remove a docstring, a label, a behavior file) fails the right guard, and the audit exits 0.

**Acceptance Scenarios**:

1. **Given** all earlier merge requests are merged, **When** the close-out merge request is merged, **Then** the standard, `CLAUDE.md` and the working documents describe the finished state, with no mention of a transition.
2. **Given** the owner has run the history audit with status 0 on the pushed commit, **When** the mirror push is approved, **Then** `main` and the new tags (none for this feature) reach the `github` remote by an unforced push.

---

### Edge Cases

- A fixture used by both a BDD file and an ordinary test (26 BDD files use parent-conftest fixtures): it is defined once in `tests/support/` and imported by each conftest; copying it is a defect.
- A guard that reads files at a fixed depth (`parents[N]`) breaks silently when its file moves: every moved guard is run, and the call-site, boundary and marker guards are proved by a mutation (a deliberate violation must fail).
- The history audit names the old path of one moved file in its data file: the entry is updated in the same merge request as the move, or the staged audit reports a finding.
- Removing the four `aoc` and `utils` tests while coverage still counts `src/aoc` and `src/utils` would drop coverage below 90%: both changes land in one merge request.
- A legacy entry that is already compliant, or a new entry, must fail the guard: the list only shrinks.
- `debug` and `flaky` start with no tests; a table of known flaky tests exists in the standard and may be empty.
- A feature file used by two specifications, or a Covers text that mixes two: the owner places it; the spec folder is never guessed silently.
- The retrofit must not change what a test asserts: a weakened assertion, a dropped test or a changed expected value is a defect, found by an unchanged collected count and by review.
- A behavior row that the code contradicts is raised as an issue, never fixed inside the behavior-file merge request.
- The Arrange/Act/Assert labels contradict the "comments explain why" rule: the exception is written into `CLAUDE.md` in the same merge request that adds the standard.

## Requirements *(mandatory)*

### Functional Requirements

**The standard and the rules (story 1)**

- **FR-001**: The repository MUST contain a tracked root document `PYTEST.md` that states the layout, naming, marks, test style, BDD, behavior-file and coverage rules of this project.
- **FR-002**: `CLAUDE.md` MUST reference `PYTEST.md` as the testing standard and MUST NOT repeat its rules; its Layout and Testing sections keep only what the standard does not say.
- **FR-003**: The constitution MUST be amended to 3.4.0: Principle VIII points to the standard for layout, marks, style and behavior files and keeps the no-network, test-first, parallel-and-random and 90% coverage rules; the Last Amended date changes; the exemption of `src/aoc` and `src/utils` is stated.
- **FR-004**: A guard test MUST fail when the constitution is below 3.4.0, when `CLAUDE.md` does not name `PYTEST.md`, or when `PYTEST.md` is missing.
- **FR-005**: `PYTEST.md` MUST contain a Transition status table while any rule of this feature is not yet enforced, and MUST NOT after the close-out.
- **FR-006**: The labelled Arrange/Act/Assert comments MUST be recorded in `CLAUDE.md` as the exception to its comment rule.

**Marks, options and coverage (story 2)**

- **FR-007**: The marks `unit`, `integration`, `bdd`, `infrastructure`, `slow`, `debug` and `flaky` MUST be registered, `--strict-markers` MUST stay on, and every test MUST carry exactly one kind mark and any number of stacking marks.
- **FR-008**: The root rule MUST fail a test whose kind mark does not match its place: `unit` and `integration` in the matching subfolders of `tests/aoc_framework` and `tests/tools`, `bdd` only under `tests/bdd`, `infrastructure` only under `tests/infrastructure`; during the transition `bdd` is also accepted under the old module `bdd/` folders, and this allowance MUST be removed by the move.
- **FR-009**: Tests marked `debug` MUST be skipped unless `--run-debug` or `--run-all` is given; `--run-all` MUST run everything.
- **FR-010**: Coverage MUST be measured over `src/aoc_framework` and `tools` only, with the 90% branch gate unchanged, in the pytest configuration and so in pre-commit and CI.
- **FR-011**: The four test files of `src/aoc` and `src/utils` (`tests/aoc`, `tests/utils`) MUST be removed in the same merge request that narrows coverage, and a guard MUST keep those folders from returning and keep coverage scope as stated.
- **FR-012**: A style guard MUST check, for every test file of `tests/aoc_framework`, `tests/tools`, `tests/bdd` and `tests/infrastructure`, that every test function has a docstring and the labels `# Arrange`, `# Act` or `# Act / Assert`, and `# Assert` (BDD step functions need a docstring and annotations only, not the labels); files that do not yet comply MUST be listed, one entry per file, in a legacy list that only shrinks, and the guard MUST fail for a listed file that already complies and for an unlisted file that does not.
- **FR-013**: Annotations and docstrings on tests MUST be enforced by Ruff, ratcheted by per-package ignores that are deleted one package at a time, until no blanket ignore of `ANN`, `D102` or `D103` remains for tests.

**Layout and moves (story 3)**

- **FR-014**: `tests/repository` and `tests/infra` MUST be merged into a flat `tests/infrastructure/` with one conftest; every test there carries the mark `infrastructure`; every depth-dependent path, scan root and comment that named the old folders MUST be corrected.
- **FR-015**: Fixtures, fake drivers and doubles that more than one test tree uses MUST be defined once in `tests/support/` and registered by the conftests that need them; no fixture is copied.
- **FR-016**: The 35 BDD feature files and their test files MUST be moved to `tests/bdd/<NNN-slug>/` as `<topic>.feature` and `test_<topic>_bdd.py`, with scenario text, step text and Covers comments unchanged and the collected BDD scenario count unchanged; the 30 emptied module `bdd/` folders MUST be removed.
- **FR-017**: The framework-boundary guard (rules T1 and T2) MUST scan `tests/bdd` in addition to `tests/aoc_framework`, and its exceptions list MUST name no stale path.
- **FR-018**: The reviewed entry of the history-audit data file that names a moved test file MUST be updated in the same merge request as the move, and the staged audit MUST exit 0 for every commit of the feature.
- **FR-019**: The tests of `src/aoc_framework` and `tools/` MUST stay in `tests/aoc_framework` and `tests/tools` with their `unit/` and `integration/` subfolders; no `tests/src/` is created.

**Retrofit (story 4)**

- **FR-020**: Every test of the in-scope trees MUST have a Google-style docstring, the three labelled comments in the body, and type annotations on the test, its parameters, helpers and fixtures wherever a type can be named (`Any` only with a stated reason).
- **FR-021**: The retrofit MUST be delivered one package per merge request (`_about`, `private_files` and `package` together; `cache`; `site`; `users` in three; `tools`; the infrastructure guards; the BDD steps), each removing that package's legacy entries and Ruff ignores, with the collected test count, the assertions and the coverage unchanged.
- **FR-022**: Test names SHOULD follow `test_<callable>_<condition>_<expected>`; a name is changed only where it is unclear, and that is reviewed by a person, not by a tool.

**Behavior files (story 5)**

- **FR-023**: Every in-scope module MUST have a reviewed behavior file under `behavior/`, written by the tracked skill `extract-python-behavior`, which writes only under `behavior/` and never deletes a file.
- **FR-024**: A guard MUST fail for an in-scope module without a behavior file and for a behavior file whose module no longer exists; a legacy list of modules not yet covered MUST only shrink and MUST be removed when empty.
- **FR-025**: Every row of a behavior file MUST have at least one test; a row without a test MUST be turned into a test, written first, in the same merge request; a code defect found while reading MUST be raised as an issue.
- **FR-026**: A change to an in-scope module MUST be accompanied by a re-run of the skill and a review of the diff of its behavior file, as the standard says.

**Process and close-out (story 6)**

- **FR-027**: The feature MUST be delivered by the branches named `013-000-…` (this specification and design) and `013-001-…` onward, one merge request each, created only with `/gl-branch`, never committed to `main`, never deleted; each leaves the whole suite, the coverage gate, Ruff and Pyrefly green.
- **FR-028**: Every change to a file that a test can read MUST be preceded by its test (red, then green), and each commit and merge request MUST be approved separately.
- **FR-029**: The close-out MUST delete the Transition status table, both legacy lists and the code that reads them, and set the specification status to Implemented.
- **FR-030**: The feature MUST NOT change any file under `src/aoc_framework`, bump the version or add a change-log entry; the sources `src/aoc` and `src/utils` MUST stay where they are.
- **FR-031**: Only once, at close-out, and after the owner's full-history audit exits 0, `main` MUST be mirrored to the `github` remote by an approved, hand-run, unforced push.

### Key Entities

- **The standard**: `PYTEST.md`; has sections, a Transition status table (until close-out) and the BDD mapping appendix.
- **Test file**: has a kind mark, stacking marks, a place in the tree, a style status (listed or compliant).
- **Legacy list**: path, reason, the merge request that removes it; one for style, one for behavior files.
- **Spec folder**: `tests/bdd/<NNN-slug>/`, feature files and their test files, shared fixtures from `tests/support/`.
- **Behavior file**: module path, public callables, case rows (condition, inputs, result, observable effects, note, test names).
- **Merge request**: one branch of the feature, with its scope, its guard changes and its verification.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A contributor finds the layout, mark, naming and style rule for a new test in one document in under two minutes, and `CLAUDE.md` contains no second copy.
- **SC-002**: At the end, 100% of the in-scope tests (about 1,535) carry a docstring, the three labels and annotations; both legacy lists and all per-package ignores are gone.
- **SC-003**: 41 of 41 in-scope modules have a reviewed behavior file, and the guard passes with no legacy list.
- **SC-004**: The 35 feature files sit under `tests/bdd/` exactly as mapped; the collected BDD count before and after the move is the same; no `bdd/` folder remains under `tests/aoc_framework`.
- **SC-005**: The full suite and the coverage gate pass at every merge, with at least 90% branch coverage over `src/aoc_framework` and `tools`.
- **SC-006**: A deliberate violation of each rule (wrong mark, wrong folder, missing docstring, missing label, missing annotation, missing behavior file, forbidden import in a BDD file) is caught by the suite or by Ruff in 7 of 7 cases.
- **SC-007**: The number of collected tests at close-out equals the number at the start plus the new guard tests; no test is dropped.
- **SC-008**: The history audit exits 0 for every commit of the feature and for the whole history before the mirror push; no package version changes.

## Assumptions

- The draft standard exists only as a git-ignored local file; this feature's later branch `013-001-adopt-standard` adds it to the repository, so the specification carries the rules the other branches need.
- The branch order is the dependency order: the documents and marks first, then the style guard, the folder merge, the shared support, the BDD move, the retrofit, the behavior files, the close-out. The plan lists each branch with its scope.
- Tests that the owner calls "examples" (`tests/aoc`, `tests/utils`) have no value to keep; their sources stay until the owner removes them.
- The step functions of the BDD files (about 211 scenarios' steps) are retrofitted with docstrings and annotations only.
- Files that the style rules cover but that are not tests (helpers, fixtures, the shared modules in `tests/support/`) are checked by Ruff for docstrings and annotations from the day they are created; the legacy lists never name them.
- No new dependency is needed: the style guard reads the syntax tree and comments with the standard library; Ruff, Pyrefly and pre-commit stay global.
- The owner merges every merge request in GitLab, runs the history audit and approves the mirror push.
