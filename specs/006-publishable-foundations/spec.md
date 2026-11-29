# Feature Specification: Foundations for a Publishable Framework

**Feature Branch**: `006-000-publishable-foundations`

**Created**: 2026-11-27

**Status**: Implemented

**Input**: User description: "Feature 006: foundations for a publishable framework (package `aoc_framework`, features 001 to 005 unchanged for callers that use keywords). Positional calls work everywhere (every function and method, public and private, accepts positional arguments, booleans included) while the project's own code and tests always call by keyword, enforced by a guard; annotations of public functions and methods resolve at run time; an explicit, owner-invoked `repair_settings()` repairs `config.json`; the terminal and display error messages name the operation that raised them; the flaky property test `test_any_valid_number_round_trips` is made deterministic; the plan-first rule becomes a numbered constitution principle; the shutdown snapshot is produced by a tested script. Out of scope: publishing (feature 007), the solution runner (feature 008), progress tracking (feature 009)."

## Terms

- **Public function or method**: a function or method that the package documents and that callers may use; it is exported by `aoc_framework.users`, `aoc_framework.cache` or `aoc_framework.site`, or is a method of an object those packages return. All other functions and methods are **private**.
- **Call by keyword**: naming each argument in the call (`get_user(name="me")`). **Call positionally**: passing arguments by position (`get_user("me")`).
- **Settings file**: `config.json` in the data folder, the program-level values of feature 003.
- **Repair**: an explicit operation, started by the owner, that brings the settings file to a good state; never part of a read.
- **Shutdown snapshot**: the restore folder under `local/session-state/` described in `docs/session-handoff.md`.
- **Repository tool**: a committed script in the `tools/` folder at the project root; it is not a package, not part of the installable framework and not imported by it.

## Clarifications

### Session 2026-11-27

- Q: When the project's own code calls a framework function, must every argument be named, or may a single obvious argument be positional? → A: Strict with no exceptions: every argument is named, even for one-parameter helpers; the guard has no allow-list for calls.
- Q: How are Ruff's too-many-positional-arguments and boolean-positional-parameter rules set once the bare `*` is removed? → A: One deliberate per-folder setting for `src/aoc_framework` in `pyproject.toml`: the too-many-positional-arguments and boolean-positional rules are ignored for that folder (Ruff's limit itself is global and cannot be set per folder; wording corrected at the plan step), with one stated reason (the call-site guard forces keyword calls inside the project); no per-line `# noqa` for them.
- Q: How is the positional parameter order of each public function documented and protected from accidental change? → A: The order is the signature order, documented in each docstring's Args section, and one test pins the ordered parameter names of every public function and method so that a reorder fails it; the positional-equals-keyword behaviour test stays.
- Q: Where in the constitution does the plan-first rule go? → A: A new principle appended after Principle VIII (Principle IX); Principles I to VIII keep their numbers, and the Development Workflow section points to the new principle.
- Q: Do the constructors of the framework's data classes (dataclasses and named tuples, such as the two keyword-only ones in `cache/layout.py`) also accept positional arguments? → A: Yes: every dataclass and NamedTuple constructor of the framework accepts positional arguments in field order, `kw_only=True` is removed, and the field order is documented and pinned by the same test as the function order.
- Q: How does the call-site guard decide that a call is to a framework method when a code scan cannot know an object's type? → A: It flags a positional argument on a call to an imported framework name, on a constructor, and on an attribute call whose method name is defined in the framework; a short list of names shared with the standard library or aocd (for example `get`, `open`, `write`) is excluded, and mutation cases check both the detection and the list. That list names calls that are not framework calls; it is not an allow-list for framework calls.
- Q (third review round, independent reviewers): How are the call-site guard and the "every argument named, no exceptions" rule reconciled, given that 60 positional calls to framework names exist today and a name-based method rule cannot tell framework methods from same-named standard-library methods? → A: Fix the calls and keep the rule: the rules for imported names and constructors are strict and have no exclusions (a class derived from a standard-library type such as `PrivatePath` is built through a keyword factory function, and an enum lookup is written `SubmitKind(value=...)`); the rule for method names is a documented name heuristic with a short excluded list derived by running the guard (an excluded name also exempts same-named framework methods, an accepted limitation); the constitution is not changed.
- Q (same round): How does `repair_settings` reach a data folder whose `config.json` is damaged, when a folder chosen by `configure_aocd` or `AOC_FRAMEWORK_DATA_DIR` is refused for that very reason? → A: The repair resolves the folder in a repair mode that skips only the "config.json is a JSON object" check; every other check stays, and the setters keep their check (their error points to the repair).
- Q (same round): Is a backup also kept before replacing an unusable value in an otherwise good `config.json`? → A: No: a backup is kept only when the whole file is damaged; a replaced value is reported by key name.
- Q (fourth review round): How is a deliberate positional call written, given that the guard flags calls by name? → A: Through a local alias with a short comment (the one documented form, used by the body of the `private_path` factory and by the tests that prove positional calls work); the guard does not follow aliases, which is its known limit, and there is no allow-list.
- Q (same round): How does `tools/` avoid Ruff's implicit-namespace-package error without growing the ignore list, given that it is not a package? → A: Ruff's `namespace-packages = ["tools"]` setting; there is no `tools/__init__.py`.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Positional calls work everywhere, and the project still calls by keyword (Priority: P1)

A person who uses the framework from another project can call any function or method with positional arguments, as they would in any Python library, in the order the documentation gives. Inside this repository the code and the tests keep calling by keyword, so every call stays readable and survives a change of parameter order.

**Why this priority**: It changes the public interface of every function, so it must be settled before the package is published and before anything else relies on it; the other stories do not depend on it.

**Independent Test**: Call a sample of public functions and methods once by keyword and once positionally and get the same result; plant a positional call in a copy of the source and see the guard fail naming the file and line.

**Acceptance Scenarios**:

1. **Given** any function, method, dataclass constructor or named tuple of the framework, public or private, **When** its parameters are inspected, **Then** none is marked keyword-only.
2. **Given** a public function with a documented parameter order, **When** it is called positionally in that order, **Then** it gives the same result as the keyword call, for every public function.
3. **Given** the source and the tests of the repository, **When** the guard runs, **Then** it passes: every call to a framework function names every argument, with no exceptions.
4. **Given** a planted positional call to a framework function in a copy, **When** the guard runs on the copy, **Then** it fails naming the file and the line.
5. **Given** the constitution, **When** it is read after this feature, **Then** it says that the project's own code calls by keyword and that parameters may also be passed positionally.

---

### User Story 2 - Annotations of public functions resolve at run time (Priority: P2)

A person who inspects the framework with `help()`, `inspect.signature`, `typing.get_type_hints`, an editor or a documentation tool sees complete signatures and never an error about an undefined name.

**Why this priority**: It is a usability fault that appears as soon as the package is used by others; it does not change behaviour, so it comes after the interface change.

**Independent Test**: Run `inspect.signature` and `typing.get_type_hints` on every public function and method of the three packages and see no error.

**Acceptance Scenarios**:

1. **Given** every public function and method of `aoc_framework.users`, `aoc_framework.cache` and `aoc_framework.site`, **When** its signature is inspected, **Then** no error is raised.
2. **Given** the same set, **When** its type hints are resolved, **Then** no error is raised and each hint names the intended type.
3. **Given** a new public function whose annotation cannot be resolved, **When** the tests run, **Then** a test fails naming the function.

---

### User Story 3 - The owner can repair the settings file on demand (Priority: P3)

The owner can bring a missing, incomplete, unusable or damaged settings file to a good state with one explicit call, see what would change before it does, and read what it changed afterwards, without any value being shown.

**Why this priority**: Today the owner must edit or delete the file by hand; it is a convenience that matters mostly once others use the package.

**Independent Test**: For each of the four starting states, run the dry run (nothing changes, the report names what would), then the repair (the file is good, the report names what changed), and run it again (nothing to do).

**Acceptance Scenarios**:

1. **Given** no settings file, **When** the repair runs, **Then** the file is created with the defaults.
2. **Given** a file that lacks some keys, **When** the repair runs, **Then** only the missing keys are added with their defaults and every valid value and every unknown key is kept.
3. **Given** a file with an unusable value (negative, not a number, a bad address), **When** the repair runs, **Then** that key gets its default, the report names the key and never its value.
4. **Given** a damaged file (empty, not text, not JSON, not an object), **When** the repair runs, **Then** the damaged file is kept as a backup, a good file with the defaults is written, and the report names the backup.
5. **Given** any state, **When** the dry run is requested, **Then** nothing is written and the report says what the repair would do.
6. **Given** a read of the settings, a test, or background code, **When** it runs, **Then** it never repairs anything.
7. **Given** two repairs started at the same time, **When** both finish, **Then** one complete file remains and no backup is lost.

---

### User Story 4 - The terminal and display error messages name the operation (Priority: P4)

A person who calls `sign_in()`, `enter_token()` or `refresh_token()` from a place that has no terminal or no display is told which of the three they called and what is wrong, including the case that a here-document or a pipe has replaced standard input.

**Why this priority**: The messages are misleading today (they always name `refresh_token`); the fix changes wording only.

**Independent Test**: Provoke each error from each of the three operations and read the message.

**Acceptance Scenarios**:

1. **Given** `sign_in()`, `enter_token()` or `refresh_token()` called with no interactive terminal, **When** the error is raised, **Then** its message names the operation that was called and says that a here-document or a pipe replaces standard input.
2. **Given** the same operations with no display available, **When** the error is raised, **Then** its message names the operation that was called.
3. **Given** the same situations as before this feature, **When** the operations run, **Then** the errors are raised exactly when they were raised before.

---

### User Story 5 - A property test that failed once is deterministic (Priority: P5)

The test suite gives the same result every time. The property test `test_any_valid_number_round_trips`, which failed once and passed in later runs, is reproduced under load and fixed.

**Why this priority**: It is a test-only fix with no effect on the package, but a test that fails at random hides real failures.

**Independent Test**: Run the test many times in parallel under load and see no failure.

**Acceptance Scenarios**:

1. **Given** the test run repeatedly in parallel under load, **When** the runs finish, **Then** none fails.
2. **Given** the cause is found, **When** the fix is read, **Then** it changes only the test (or its settings), and the cause is recorded.

---

### User Story 6 - The plan-first rule is a numbered principle (Priority: P6)

The rule that every task is planned and approved before any file is edited, and that each commit and merge request is approved separately, is a numbered principle of the constitution, so it governs like the other principles.

**Why this priority**: It is written down already in `CLAUDE.md` and the working agreements; making it a principle is a governance change.

**Independent Test**: Read the constitution and find the principle, its rationale and its place in the numbering and the workflow section.

**Acceptance Scenarios**:

1. **Given** the constitution after this feature, **When** it is read, **Then** Principle IX (after Principle VIII) states the plan-first rule and the separate approval of each commit and merge request.
2. **Given** `CLAUDE.md` and `docs/working-agreements.md`, **When** they are read, **Then** they agree with the principle and name it.

---

### User Story 7 - The shutdown snapshot is produced by a tested script (Priority: P7)

When the owner says "shut down", the restore snapshot is written by a script that is committed in the `tools/` folder and covered by tests that run with the rest of the suite, instead of being written by hand from a document, and it never writes a token or the data folder.

**Why this priority**: It removes a manual, error-prone procedure; it is tooling, independent of the package.

**Independent Test**: Run the script in a temporary repository and compare the folder it writes with the layout of `docs/session-handoff.md`; plant a token-like string and see the script stop.

**Acceptance Scenarios**:

1. **Given** a repository state, **When** the script runs, **Then** it writes the snapshot folder with the files and layout that `docs/session-handoff.md` defines, owner-only, and updates `LATEST`.
2. **Given** a token-like string among the files it would copy, **When** the script runs, **Then** it stops, reports the file, and leaves no complete snapshot behind.
3. **Given** the data folder or the glab configuration, **When** the script runs, **Then** neither is read or copied.
4. **Given** the document and the script, **When** both are read, **Then** they describe the same snapshot, and the document names the script, where it lives and how to run it.
5. **Given** the repository, **When** the pipeline runs the whole suite, **Then** the script's tests are part of it and count in the coverage gate.

### Edge Cases

- A positional call passes a value that used to be a keyword-only boolean: the call works, and the guard still rejects it inside the repository.
- A function whose parameters are all optional and was called positionally in the wrong order by an outside caller: the documented order is the contract; the order is part of the interface and is pinned by a test, so changing it is a deliberate edit of that test.
- A dataclass that is declared keyword-only today (`kw_only=True`): its constructor accepts positional arguments in field order after this feature, and adding or reordering a field later changes that order, so it is a deliberate edit of the pinning test.
- The aocd subclass `CachedPuzzle` keeps aocd's own positional signatures where it overrides aocd methods; those do not change.
- A public function whose annotation names a type that is only imported for checking: the annotation must still resolve at run time.
- The settings file is damaged while another program reads it: the repair works under the shared lock and the reader sees either the old or the new file, never a partial one.
- A backup name that already exists: the earlier backup is never overwritten.
- The settings file exists but cannot be read for another reason (permission, or it is a directory): the operating-system error propagates and nothing is changed.
- The snapshot is started while a file it would copy is unreadable: the script reports the file and stops.
- A snapshot folder with the same timestamp already exists: it is not overwritten.

## Requirements *(mandatory)*

### Functional Requirements

**Positional calls**

- **FR-001**: No function or method of `aoc_framework`, public or private, MUST declare a keyword-only parameter, including boolean flags; every parameter MUST be positional-or-keyword. The same holds for the constructor of every dataclass and named tuple of the framework, public or private: no `kw_only=True`, fields positional-or-keyword in the order they are declared, and the order of the public ones is documented and pinned like the function order (FR-002).
- **FR-002**: Each public function and method MUST document the order of its parameters in its docstring's Args section (the order of its signature), a test MUST show that a positional call in that order gives the same result as the keyword call, and one test per package MUST pin the ordered parameter names of every public function and method, so that a reorder, a rename or a new public function without a pinned entry fails it.
- **FR-003**: The source and the tests of the repository MUST call framework functions and methods by keyword; a guard test MUST parse the calls and fail, naming the file and the line, on any positional argument; there is no allow-list for framework calls, even for a function with one parameter. Because a scan cannot know an object's type, the guard recognises a framework call as a call to an imported framework name, a constructor, or an attribute call whose method name is defined in the framework; a short, documented list of names shared with the standard library or aocd (for example `get`, `open`, `write`) is excluded, and a mutation run MUST show that planted positional calls of each recognised kind fail and that the excluded names do not. The rules for imported names and constructors are strict and have no exclusions; the rule for method names is a documented name heuristic, and an excluded name also exempts a framework method of the same name (an accepted limitation). A class that derives from a standard-library type and cannot take keywords is constructed through a keyword factory function and an enum lookup is written with `value=`, so no call is exempt; the one deliberate positional call that remains (the body of that factory, and the tests that prove positional calls work) is written through a local alias with a short comment, which the guard does not follow (its known limit); the existing positional calls to framework names are fixed in the same change.
- **FR-004**: The lint configuration MUST set the positional-argument and boolean-trap rules deliberately in one per-folder setting for `src/aoc_framework` in `pyproject.toml` (the too-many-positional-arguments and boolean-positional rules ignored for that folder, because Ruff's limit itself can only be set globally), with one stated reason (the call-site guard of FR-003 forces keyword calls inside the project); it MUST NOT use per-line exceptions for them, MUST NOT apply the relaxation to any other folder, and MUST NOT otherwise grow its ignore list.
- **FR-005**: The constitution MUST say that the project's own code calls by keyword and that parameters may also be passed positionally; the contracts of earlier features that state "keyword-only" MUST be marked as superseded where they are kept as history.

**Annotations**

- **FR-006**: `inspect.signature` and `typing.get_type_hints` MUST work on every public function and method of `aoc_framework.users`, `aoc_framework.cache` and `aoc_framework.site`, and a test MUST fail naming any that does not. The names that a public signature needs MUST be imported at run time, with a one-line justified lint exception per import and no wider relaxation of the lint rules, and a guard test MUST keep this true.

**Settings repair**

- **FR-007**: A public function `repair_settings` MUST bring the settings file to a good state: a missing file is created with the defaults; a file that lacks keys gets only those keys with their defaults and keeps every valid value and every unknown key; an unusable value is replaced by the default for that key (without a backup); a damaged file (empty, not valid text, not JSON, not an object) is kept as a backup and replaced by a file with the defaults. The repair resolves the data folder in a repair mode that skips only the check that `config.json` is a JSON object, so that a folder chosen by `AOC_FRAMEWORK_DATA_DIR`, the checkout's `aoc-data/`, or a folder configured earlier and damaged since can be repaired whatever state `config.json` is in (`configure_aocd` itself still refuses a folder whose `config.json` is already damaged).
- **FR-008**: The repair MUST return a report of what it did (created, added, replaced, backed up) that names keys and the backup but never a value, MUST support a dry run that only reads (no lock, no folder, no lock file, no backup, no write) and reports what it would do, and MUST be idempotent (a second run finds nothing to do).
- **FR-009**: The repair MUST write under the shared lock, atomically, with owner-only modes, MUST reload the cached settings afterwards, and MUST never overwrite or delete a backup: every repair of a damaged file writes a new backup with a unique name next to the settings file, owner-only, and the owner removes old ones by hand.
- **FR-010**: Only an explicit call by the owner MAY repair; a read of the settings, a setter, a test, and background code MUST NOT, and the existing message of the damaged-file error MUST point to the repair.

**Error messages**

- **FR-011**: The terminal error and the display error MUST name the operation that raised them (`sign_in`, `enter_token` or `refresh_token`) and the terminal error MUST say that a here-document or pipe replaces standard input; the conditions that raise them MUST NOT change.

**Test determinism**

- **FR-012**: The property test `test_any_valid_number_round_trips` MUST be reproduced under load, its cause recorded, and the test changed so that it passes in every run, without changing the package.

**Constitution and tooling**

- **FR-013**: The constitution MUST contain a new Principle IX, appended after Principle VIII so that Principles I to VIII keep their numbers, for the plan-first rule (plan, approval, separate approval of each commit and merge request), with a rationale; its Development Workflow section MUST point to it, and `CLAUDE.md` and `docs/working-agreements.md` MUST name it.
- **FR-014**: The shutdown snapshot MUST be produced by a script with automated tests that writes exactly the folder layout of `docs/session-handoff.md`, owner-only, with `LATEST` updated, never overwrites an existing snapshot, scans what it wrote for token-like text and stops without leaving a complete snapshot if it finds any, and never reads or copies the data folder or the glab configuration; the script lives in the `tools/` folder at the project root (repository tooling: not a package, not built into the distribution, not imported by the framework), its tests are mirrored under `tests/tools/` (unit and integration, marked like every other test), and `docs/session-handoff.md` names the script, its place and how it is run.

**Rules that stay**

- **FR-015**: Owner-only modes (0700 folders, 0600 files), atomic writes and the exclusive lock MUST be unchanged; no test MUST use the network or a real browser; coverage MUST stay at or above 90% (branch) and MUST now also cover `tools/`; the lint, type-check and formatting configuration, and the pre-commit scope, MUST include `tools/`.
- **FR-013a**: The constitution MUST say where repository tooling lives: scripts live in `tools/` at the project root, are not packages, are never imported by the framework or built into the distribution, and follow the toolchain, typing, code-standard and testing principles (typed, tested, called by keyword); the mirror rule of the testing principle MUST name `tests/tools` as the tree for them.
- **FR-016**: The boundary guards of feature 005 MUST stay green: the framework imports only the standard library, itself and its declared dependencies, and any new file or reference outside the package tree is added to the allow-list on purpose.
- **FR-017**: The cache layout of feature 002, the site rules of feature 003 and the account rules of feature 004 MUST be unchanged for callers that use keywords; the version of the package is bumped as feature 005's rule says (a MINOR bump, because positional parameters change the interface).

### Key Entities

- **Public interface**: the functions and methods of `aoc_framework.users`, `.cache` and `.site` with their documented parameter order.
- **Call-site guard**: the test that parses calls in `src/` and `tests/` and reports positional arguments, with no allow-list.
- **Repair report**: what a repair or dry run found or did, by key name, with the backup name when one was made; it holds no value.
- **Shutdown snapshot**: the restore folder, its manifest and `LATEST` pointer.
- **Repository tool**: a committed script in `tools/`, with its tests in `tests/tools/`.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: For 100% of the public functions and methods, a positional call in the documented order gives the same result as the keyword call, and 0 functions or methods of the framework declare a keyword-only parameter.
- **SC-002**: The call-site guard reports 0 positional calls in the repository and fails, naming file and line, on every planted case in a mutation run.
- **SC-003**: 100% of the public functions and methods can be inspected and have their type hints resolved with no error.
- **SC-004**: In each of the four starting states the repair reaches a good settings file in one run, a second run finds nothing to do, and no report or log line contains a settings value.
- **SC-005**: Each of the three operations gives a message that names it in 100% of the terminal and display error cases, and the conditions that raise the errors are unchanged.
- **SC-006**: The flaky test passes in 100 consecutive parallel runs under load.
- **SC-007**: The constitution holds the plan-first principle and the two project documents name it.
- **SC-008**: The script writes a snapshot identical in layout to the document in every test, and stops with no complete snapshot in 100% of the planted token cases.
- **SC-009**: The whole suite (including the tests of `tools/`), the boundary guards and the coverage gate (at least 90%) pass.

## Assumptions

- The keyword rule: the project's own code and tests call by keyword (guarded); the framework's functions accept positional arguments everywhere, so an outside caller is not forced to use keywords. The lint relaxation for boolean flags and for the number of positional arguments is limited to `src/aoc_framework` (FR-004), because the guard makes keyword calls certain inside the project.
- The documented parameter order of each public function is the order of its signature today with the bare `*` removed; changing an order later is a MAJOR (or, below 1.0, MINOR) change of the package.
- Nothing outside the repository calls the framework, so no deprecation period is needed.
- The settings repair applies to `config.json` only; account limits in `accounts.json` are not repaired by this feature.
- A backup of a damaged settings file is a copy in the data folder next to it, owner-only, named so that it cannot clash with the settings file.
- The error wording change is text only; `NotInteractiveError` and `NoDisplayError` keep their names, their details and the conditions that raise them.
- The constitution amendment (keyword rule, plan-first principle) was made in its own step with the constitution skill (version 3.0.0, commit `df7dd14`); the package version is 0.3.0 (research R-10).
- The snapshot script is a single module in `tools/` that the owner (or the assistant on the owner's words "shut down") runs with `uv run python tools/session_snapshot.py` (the file name was chosen in the plan). It imports only the standard library, so it needs no new dependency. `tools/` and `tests/tools/` are created in the implementation slice for this story; `pythonpath`, the coverage source and the Ruff, Pyrefly and pre-commit settings gain `tools` where needed (decided in the plan step). The snapshot itself is still written under the git-ignored `local/session-state/` (owner decision, 2026-11-27: the script is committed in `tools/`, not kept in `local/`).
- The snapshot script follows `docs/session-handoff.md` as it stands; it is invoked by the owner's words "shut down" through the assistant, never automatically. It writes the mechanical parts of the snapshot itself (git state, plan and memory copies, the standing expiry list, the manifest, `LATEST`); the three parts that need judgement (`decisions.md`, `todo.md`, `gitlab.md`) are supplied by the assistant in one notes file (with the plan files to copy named in a fourth section) that the script scans before any copy and then writes into the snapshot, so the notes are scanned too, and the resulting layout is exactly the document's.
- Publication, the solution runner and progress tracking are later features (007, 008, 009).
