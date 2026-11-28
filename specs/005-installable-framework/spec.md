# Feature Specification: Self-Contained and Installable Framework

**Feature Branch**: `005-000-installable-framework`

**Created**: 2026-11-26

**Status**: Implemented (merged as merge requests !21, !22, !23 and !24; acceptance Run 6 written and not yet run)

**Input**: User description: "Feature 005: a self-contained, installable framework (package currently imported as `framework`, renamed by this feature to `aoc_framework`; extends feature 001 to 004; aocd reached only through the existing gateway). The framework (`src/aoc_framework`) and its tests (`tests/aoc_framework`) depend on nothing else in this repository: no import of `aoc` or `utils`, no relative import that leaves the package, only the standard library, `aoc_framework` itself and declared third-party libraries (aocd, urllib3 today); enforced by guard tests that parse every module (including imports inside functions and dynamic imports) and by a fresh-process import of a copy of `src/aoc_framework` alone. The only run-time reads outside the tree are the project file and the data folder, kept as an explicit allow-list that a new read must join deliberately. The framework is usable in two supported ways, both tested: as an installed package, or from a local copy of the source (a copy of `src/aoc_framework` on the import path, with or without the rest of the repository and with or without a project file). A package can be built and installed locally: the distribution is named `advent-of-code-framework`, contains the `aoc_framework` package only (not `aoc` or `utils`), is built explicitly as a wheel and a source distribution, and is never published by this feature. The request identity (project name and version for the User-Agent) is available, with the same value, in a checkout, in a source copy and when installed, carried by the package itself (see Clarifications); `aoc_framework.__version__` exposes the version and a guard keeps the lock file in agreement; the package metadata carries the MIT licence (the licence covers this repository's own code only; puzzle text and inputs stay excluded). A minimal data-folder override (explicit argument, then an environment variable, then the checkout default) lets an installed copy or a source copy choose where its data lives, never with an ambient default user. The rules are written into the constitution as a MAJOR amendment (2.0.0: Principle I is redefined, the no-CLI rule is unchanged, and the self-contained layout rule is added) followed by a MINOR clarification (2.1.0) and into CLAUDE.md and the README. No behaviour change for callers in a checkout; keyword-only parameters, owner-only modes (0700/0600), atomic writes, no network and no real browser in automated verification. Out of scope: publishing to any registry, the GitHub remote, a command-line front end, a GUI, positional-parameter support (TODO-022), changes to the logic of `src/aoc` and `src/utils`."

## Clarifications

### Session 2026-11-26

- Q: Which name should the identification sent with every request carry, given that the identity must be identical in a checkout, a source copy and an installed package? -> A: The distribution name, `advent-of-code-framework/<version>`, followed by the contact part as today, in all three situations (the text changes once from `advent-of-code/<version>`).
- Q: Where should the framework's version number live and be changed, and is it independent of the root project's version? -> A: In two places kept equal by a guard: the package carries the version (so a source copy with no project file still reports it) and the project file holds a copy; a guard fails when the project file or the lock file differs from the package. The identity is read from the package itself, never from the project file.
- Q: Which run-time dependencies should the built package declare? -> A: `advent-of-code-data`, `aocd-example-parser` and `urllib3`: everything the framework imports directly (`aocd`, `urllib3`) plus the example-parser plugin that aocd loads by name, so an installed package works for examples too.
- Q: What copyright holder and year should the MIT licence carry? -> A: "Copyright (c) 2026 David Rotthoff".
- Q: How should the project files be laid out now that the framework becomes a package? -> A: The repository keeps one project file, and it becomes the framework's: it is renamed from `advent-of-code` to `advent-of-code-framework`, builds only the `aoc_framework` package (solutions and helpers stay in the repository but are not built), and keeps the development tooling and test settings; its version is the framework's version.
- Design refinement (analysis, 2026-11-26): the checkout default data folder is used only when the source really is a checkout (package folder `<root>/src/aoc_framework` beside `<root>/pyproject.toml`), so that an installed copy inside another project's virtual environment never picks that project's data folder.

## Terms

- **Self-contained**: depends on nothing else in this repository. For the framework, that means it can be moved, tested, built and installed on its own.
- **The boundary**: the rule that `src/aoc_framework` and `tests/aoc_framework` do not use `aoc` or `utils`, and the automated checks (the guards) that enforce it.
- **Allow-list**: an explicit, documented list that a change must join deliberately. There are two: the third-party libraries the framework may import, and the run-time reads outside the source tree.
- **Checkout**: the repository as it is today, with its project file and `aoc-data/` folder.
- **Source copy**: a copy of `src/aoc_framework` alone, put on the import path without installing anything; it may have no project file next to it.
- **Installed**: the built distribution installed into an environment, with no repository present.
- **Distribution**: the built package, named `advent-of-code-framework`; the import name is `aoc_framework` (renamed from `framework`).
- **Project file**: the repository's single `pyproject.toml`; it describes the distribution `advent-of-code-framework` (renamed from `advent-of-code`) and also keeps the development tooling and test settings.
- **Data folder**: the private folder that holds tokens, accounts and caches (`aoc-data/` in a checkout).

## User Scenarios & Testing *(mandatory)*

### User Story 1 - The boundary is enforced (Priority: P1)

The owner changes the framework later. If that change makes the framework use solution code or helper code, import a library nobody declared, or read a new file outside the source tree, an automated check fails and names the file, the line and the rule, so the framework stays movable and installable by itself.

**Why this priority**: Today the framework is self-contained only by accident (read-only checks found no offending import), and nothing enforces it. Every other part of this feature (a package, a source copy) depends on it staying true.

**Independent Test**: Plant each kind of violation in a copy of the tree and run the checks: each is caught with file and line; the real tree reports no violation; a copy of `src/aoc_framework` alone, with no other folder of the repository, imports in a fresh process.

**Acceptance Scenarios**:

1. **Given** a framework module that imports `aoc` or `utils`, **When** the checks run, **Then** they fail naming the module, the line and the rule. This holds for an import at the top of the file, inside a function, and under a type-checking condition.
2. **Given** a framework module with a relative import that leaves the `aoc_framework` package, **When** the checks run, **Then** they fail.
3. **Given** a framework module that imports a third-party library that is not on the allow-list, **When** the checks run, **Then** they fail; the two libraries imported today are on the list and are declared dependencies.
4. **Given** a dynamic import whose target is not a `aoc_framework` module, or a dynamic import at a place that is not listed, **When** the checks run, **Then** they fail; the one dynamic import used today (lazy exports) passes.
5. **Given** a new reference to the project file or to a home or system path (for example `Path.home`, `expanduser`, `/etc`, `/usr`) outside the listed module, **When** the checks run, **Then** they fail until the reference is added to the allow-list on purpose.
6. **Given** a test under `tests/aoc_framework` that imports `aoc` or `utils`, **When** the checks run, **Then** they fail; tests that deliberately start a fresh process or copy the project file are listed as documented exceptions.
7. **Given** a copy of `src/aoc_framework` alone, **When** a fresh process imports the framework, **Then** the import succeeds.

---

### User Story 2 - The framework works installed or from a source copy, and a package can be built (Priority: P2)

The owner (or anyone with the code) can use the framework in two supported ways: install it as a package, or drop a copy of its source on the import path. Both give the same public interface and the same behaviour, and the owner can build the package from the repository on request.

**Why this priority**: This is what "installable" means for the owner and what lets the framework be reused outside this repository. It needs the boundary (User Story 1) first.

**Independent Test**: Build the package; list its contents and see only the framework, the package metadata and the licence; install it into a temporary environment with no repository present and run a small scenario; run the same scenario in a source copy with no installation and no project file; the results are equal.

**Acceptance Scenarios**:

1. **Given** the repository, **When** the owner asks for a build, **Then** a wheel and a source distribution of `advent-of-code-framework` are produced locally, containing the `aoc_framework` package, the package metadata and the licence, and nothing from `aoc`, `utils`, `aoc-data/`, `tests/`, `specs/` or `docs/`.
2. **Given** a temporary environment with only the built wheel installed, **When** the framework is imported there, **Then** the public interface works and reports the package name and version.
3. **Given** a source copy on the import path with no installation and no project file, **When** the same small scenario runs, **Then** the results equal those of the installed package.
4. **Given** the repository (a checkout), **When** the existing tests run, **Then** they pass unchanged in behaviour: the checkout remains a supported way to use the framework.
5. **Given** a build, **When** it runs, **Then** it publishes nothing and contacts no registry; fetching the build tools is the only network use, and it is explicit.

---

### User Story 3 - Identity, version and licence are carried by the package (Priority: P3)

Every request to Advent of Code identifies itself by the framework's name and version. The owner sees one version number whichever way the framework is used: the package carries it, the project file holds a copy, and a guard keeps the two and the lock file equal; the package also carries its licence.

**Why this priority**: The identity is read from the project file today, which a source copy and an installed copy do not have; the version also has no single exposed source. It comes before User Story 2 in the implementation order, because the package needs the identity final; the identity must work in all three situations.

**Independent Test**: In a checkout, in a source copy with no project file, and installed, read the identity and the version and see the same values; change the version in the package and in the project file together and see every consumer follow it; make the project file or the lock file disagree with the package and see the guard fail.

**Acceptance Scenarios**:

1. **Given** a checkout, a source copy or the installed package, **When** a request is prepared, **Then** the identification text is the same in all three: `advent-of-code-framework/<version>` followed by the contact part as before (the name part differs from the text before this feature, which was `advent-of-code/<version>`, and the version is the package's, `0.2.0` first).
2. **Given** a source copy with no project file and no installation, **When** the identity is read, **Then** it succeeds with the same name and version as in a checkout.
3. **Given** the installed package, **When** the identity is read, **Then** it succeeds with the same name and version, taken from the package itself.
4. **Given** the version is changed in the package (and in its copy in the project file), **When** the framework reports its version, **Then** `aoc_framework.__version__`, the identification text and the package metadata all follow it.
5. **Given** the project file or the lock file records a different version from the package, **When** the checks run, **Then** a guard fails.
6. **Given** a name or version in the package with characters that are not safe to send in a request header, **When** the identity is read, **Then** the existing identity error is raised and no request is made.
7. **Given** the built package, **When** its metadata is read, **Then** it carries the MIT licence and includes the licence file; the licence covers this repository's own code only.

---

### User Story 4 - An installed copy or a source copy finds its data folder (Priority: P4)

Tokens, accounts and caches live in a private data folder. An installed package has no repository next to it, so the owner must be able to choose the folder, and the same rules apply to a source copy.

**Why this priority**: Without it an installed package cannot find its data and is not usable; it is the smallest part of the data-folder item that this feature needs.

**Independent Test**: With the setting chosen in each of the three ways, see which folder is used; with no checkout and no setting, see an error that names the fix and creates nothing; confirm modes and atomic writes are unchanged.

**Acceptance Scenarios**:

1. **Given** an explicit data folder passed to `configure_aocd(data_dir=...)`, **When** the framework needs its data, **Then** it uses that folder (this may be done after import).
2. **Given** no argument and an environment variable naming a folder, **When** the framework needs its data, **Then** it uses that folder.
3. **Given** neither, and the source is a checkout (the package folder is `<root>/src/aoc_framework` and `<root>/pyproject.toml` exists with `[project].name` equal to `advent-of-code-framework`), **When** the framework needs its data, **Then** it uses the `aoc-data/` folder in that root, as today.
4. **Given** none of the three (installed or source copy with no setting), **When** the framework needs its data, **Then** the operation that needs the folder stops with an error that names `configure_aocd(data_dir=...)` and the variable, and creates no folder and no user; merely importing the framework never raises this error and creates nothing.
5. **Given** any chosen folder, **When** data is written, **Then** the owner-only modes (0700 folders, 0600 files), atomic writes and the exclusive lock of features 001 to 004 apply, and there is still no default or ambient user.
6. **Given** a chosen folder that cannot be used (an existing file, a folder not owned by the user or not writable, a non-empty folder that is not already a data folder, a relative, `~` or empty value, or a second explicit configuration naming a different folder), **When** the folder is needed, **Then** the operation stops with a clear error that names the source, the folder and the reason, and changes nothing (an existing folder is never given owner-only modes unless it is empty or already a data folder).

---

### User Story 5 - The rules are written down (Priority: P5)

The owner and any later contributor can find the rules without reading code: that the framework is an installable package built from `src/aoc_framework`, that `aoc` and `utils` stay outside it, that the framework is self-contained, and how the version is changed.

**Why this priority**: The constitution governs; the guards enforce the rule, but the rule must also be stated where decisions are made.

**Independent Test**: Read the constitution, `CLAUDE.md` and the README and find the package rule, the self-contained rule, the two allow-lists and the build and install instructions, with no statement left that says the project cannot be installed.

**Acceptance Scenarios**:

1. **Given** the constitution, **When** it is read after this feature, **Then** Principle I describes the framework as an installable package built from `src/aoc_framework` (solutions and helpers stay in the repository and are not built into the package, the no-CLI rule is unchanged) and the layout rule states that the framework is self-contained; its version is a MAJOR bump (2.0.0).
2. **Given** `CLAUDE.md` and the README, **When** they are read, **Then** they state the same, show how to build and install the package and how to use a source copy, and no longer say that the project is not installable.
3. **Given** the allow-lists, **When** the owner looks for them, **Then** both are in one documented place that the guards also read or mirror.

### Edge Cases

- A dynamic import whose target cannot be known by reading the code: it is refused unless it is a listed call site whose targets are checked another way.
- An import under a type-checking condition, in a function body, or after a `__future__` import: all are examined like a top-level import.
- Standard-library module names, and a third-party library whose import name differs from its distribution name.
- A name or version with characters that are not safe to send in a request header: refused, as today.
- A project file without a `[project]` table, or with a version that differs from the package's: the guard fails; the framework itself does not read the project file for its identity.
- Tests that deliberately start a fresh process or copy the project file and `src`: they stay, and are listed as the documented exceptions to the test boundary.
- Building from a repository with uncommitted changes, or with a version bumped but the lock file not refreshed: the guard reports the disagreement; the build does not hide it.
- A data-folder environment variable that names a folder that does not exist: the folder is created owner-only when data is first written (the existing rule); a relative or `~` value is refused with `DataFolderRejectedError` naming the variable and the value; an empty value is ignored; a variable that names an existing file, a folder not owned by the user or not writable, or a non-empty folder that is not a data folder is refused the same way.
- Importing any framework module in an installed or source-copy setting with no variable: the import succeeds and creates nothing; the error appears only when an operation needs the data folder.
- Solutions may import the framework (a one-way dependency) and are not part of the package; the framework must never import them.
- The source copy and the installed package both exist on the same machine: the import path decides which is used, and the identity read matches whichever is imported.
- The rename changes logger names, the lazy-export table, patch-target strings in tests and the marker text; a stale `framework` folder or leftover compiled cache MUST NOT shadow the new package.

## Requirements *(mandatory)*

### Functional Requirements

**The boundary**

- **FR-001**: No module of `src/aoc_framework` MAY import `aoc` or `utils`, at the top of the file, inside a function, under a type-checking condition, or dynamically.
- **FR-002**: Relative imports in `src/aoc_framework` MUST NOT leave the `aoc_framework` package.
- **FR-003**: Third-party imports in `src/aoc_framework` MUST be limited to an allow-list (`aocd` and `urllib3` today, each a dependency declared by the distribution); a new library MUST join the list deliberately and be declared.
- **FR-004**: Dynamic imports in `src/aoc_framework` MUST occur only at listed call sites and MUST target `aoc_framework` modules.
- **FR-005**: The only references to files outside the source tree MUST be the project file (only looked for and its project name checked, to find the default data folder in a checkout), the data folder and the browser probe (the Firefox and snap locations that the sign-in looks for: `Path.home()`, `/snap`, `/usr/lib/snapd/snapd`, in two listed modules), kept as an explicit allow-list that a new reference (to the project file, a home or a system path) must join deliberately.
- **FR-006**: Modules under `tests/aoc_framework` MUST NOT import `aoc` or `utils` (they may import `aoc_framework`, the standard library and installed test tools); tests that start a fresh process or touch the project file MUST be listed as documented exceptions; repository-level checks (project file, versions, build contents, the three-situation scenario) live in `tests/repository`, outside this boundary.
- **FR-007**: A copy of `src/aoc_framework` alone MUST import in a fresh process; every source-code guard failure MUST name the file, the line and the rule, and every repository-level guard failure MUST name the compared files and the rule.

**Two ways of use and the package**

- **FR-008**: The framework MUST be usable, with the same public interface and behaviour, in a checkout, from a source copy, and installed; the tests MUST cover all three (in automation the installed case is the unpacked wheel plus a test of the wheel's metadata; a real install into a throwaway environment is the owner's acceptance case).
- **FR-009**: The owner MUST be able to build a wheel and a source distribution of the distribution `advent-of-code-framework` explicitly and locally; it MUST contain only the `aoc_framework` package, the package metadata and the licence; it MUST NOT contain `aoc`, `utils`, `aoc-data/`, tokens, puzzle text, tests, specs or docs.
- **FR-010**: Building MUST NOT publish anything or contact a registry.
- **FR-011**: The built package MUST install into an environment with no repository present and run the public interface there (verified by the owner's acceptance run; automation verifies the unpacked wheel and its metadata).

**Identity, version and licence**

- **FR-012**: The request identity (name and version) MUST be available, with the same value, in a checkout, in a source copy (with no project file and no installation) and installed; it MUST be read from the package itself, which carries the name and the version, and never from the project file.
- **FR-013**: The existing safety rule for the characters of the name and version MUST still apply, with the existing identity error when it fails.
- **FR-014**: `aoc_framework.__version__` MUST report the version; the identification text MUST contain it; the project file MUST hold a copy of the version, and a guard MUST fail when the project file or the lock file records a different version from the package.
- **FR-015**: The identification text MUST be the distribution name and the version (`advent-of-code-framework/<version>`) followed by the contact part exactly as before, the same in a checkout, a source copy and an installed package; it changes once, in the name part and in the version (the package's own, `0.2.0` first), from the text before this feature (`advent-of-code/0.1.0`); the contact part, the length and the character rules are unchanged.
- **FR-016**: The package metadata MUST carry the MIT licence and include the licence file; the licence line MUST read "Copyright (c) 2026 David Rotthoff"; the licence MUST cover this repository's own code only, and puzzle text and inputs MUST stay excluded; the README states the scope in the sentence "This licence covers this repository's own code only; Advent of Code puzzle text and inputs are not included and are never committed or redistributed." and a test checks it.
- **FR-017**: Every place that states the current version or the identification text by hand (documents such as the README and the acceptance record, test data) MUST either derive it from the version held in the package or be updated together with it.

**Data folder**

- **FR-018**: The data folder MUST be chosen in this order: an explicit argument, then an environment variable, then the `aoc-data/` folder of the checkout (the package folder is `<root>/src/aoc_framework` and `<root>/pyproject.toml` exists with `[project].name` equal to `advent-of-code-framework`); the argument is passed to `configure_aocd(data_dir=...)`; the variable and the explicit argument MUST be absolute paths and are then resolved (`Path.resolve()`); an empty or whitespace-only variable is ignored, while a relative, `~` or empty explicit argument and a relative or `~` variable are refused with `DataFolderRejectedError`; a chosen folder that exists MUST be a directory owned by the user and writable, and MUST be empty or already a data folder (holding any of `accounts.json`, `config.json`, `tokens.json`, `users.json`, `token2id.json` or `.tokens.lock`, each a regular file owned by the user, and `config.json` a JSON object; the framework's own lock file counts, so a folder it created never locks it out), otherwise it is refused with `DataFolderRejectedError` before anything is written or its modes are changed (the checkout default is not checked; the check is repeated on every call); a folder at or under the package folder is refused; a missing folder is created owner-only together with its missing parents and is verified afterwards to be a real directory owned by the user, not a symlink; a second explicit `configure_aocd` naming a **different** folder is refused with `DataFolderRejectedError` (the same folder again is harmless), so two different explicit configurations cannot split the data (callers configure before first use; the variable or the checkout default followed by an explicit folder is allowed); with none of the three, an operation that needs the folder MUST stop with `DataFolderNotFoundError` naming `configure_aocd(data_dir=...)` and the variable, and create nothing; importing the framework MUST NOT raise, create anything or require a data folder (it may point aocd at a folder that is already determined, and an invalid variable is ignored at import and refused lazily); the framework MUST honour only a data folder that it configured itself or resolved by the order above, never a raw `AOCD_DIR` left in the environment by another aocd installation (a deliberate behaviour change from features 001 to 004: that variable is ignored, and a README note and an acceptance case say so), and every operation that can reach aocd MUST establish the folder first, so aocd's own default folder is never used.
- **FR-019**: The same order and error MUST apply to installed and source-copy use; there MUST be no default or ambient user.

**Rules and documents**

- **FR-020**: (2.0.0 done in commit `cec6730`; the 2.1.0 follow-up is task T031a) The constitution MUST be amended MAJOR (2.0.0) and then once more MINOR (2.1.0, to name the browser probe, the data folder wording of Principle IV and the non-mirroring test trees); the 2.0.0 text: Principle I describes the framework as an installable package built from `src/aoc_framework`, solutions and helpers stay in the repository and are not built into the package, the no-CLI rule is unchanged, and the self-contained layout rule is added.
- **FR-021**: `CLAUDE.md` and the README MUST state the same, give the build, install and source-copy instructions, and drop every statement that the project is not installable; the two allow-lists MUST be documented in one place.

**Rules that stay**

- **FR-022**: Parameters of new functions MUST be keyword-only; owner-only modes (0700 folders, 0600 files), atomic writes and the exclusive lock MUST be unchanged; tokens MUST never be logged or printed; no network and no real browser MUST be used in automated verification; coverage MUST stay at or above 90% (branch).
- **FR-023**: The cache layout of feature 002, the site rules of feature 003 (apart from the name part of the identification text, FR-015) and the account rules of feature 004 MUST be unchanged for callers in a checkout.

**The rename**

- **FR-024**: The import name of the package MUST be `aoc_framework` (source folder `src/aoc_framework`, tests folder `tests/aoc_framework`), renamed from `framework` with the file history kept; no module, test, configuration, guard or current document MAY use the old import name; the signed-off acceptance runs and the specifications of features 001 to 004 keep their text as history with a short note; no compatibility alias is provided (the framework has never been published or used from outside this repository); public behaviour, file layouts and data and cache formats are otherwise unchanged.

**Dependencies**

- **FR-025**: The distribution MUST declare as its run-time dependencies `advent-of-code-data` (imported as `aocd`), `aocd-example-parser` (the example-parser plugin that aocd loads by name) and `urllib3`; the dependency declaration MUST match what the framework imports and loads, and a guard MUST fail when an imported third-party library is not declared; the declared range of `advent-of-code-data` MUST stay below the next major version (`>=2.2.0,<3`), because the framework relies on private aocd names that guard tests pin.

**Project file**

- **FR-026**: The repository MUST keep a single project file; it MUST describe the distribution `advent-of-code-framework` (renamed from `advent-of-code`), MUST restrict what is built to the `aoc_framework` package, and MUST keep the development tooling and test settings; the solutions (`aoc`) and helpers (`utils`) stay in the repository and are not built into the package.

### Key Entities

- **Boundary rule**: what the framework and its tests may import and read; has the two allow-lists and the guards.
- **Allow-list**: a documented list of permitted third-party libraries, or of permitted reads outside the tree; a change that needs a new entry must add it on purpose.
- **Distribution**: the built package (name, version, licence, contents), with only the framework inside.
- **Project identity**: the name and version carried by the package and sent to Advent of Code.
- **Project file**: the single `pyproject.toml`; describes the distribution, holds a copy of the version that a guard keeps equal to the package's, and keeps the development tooling.
- **Data folder**: the private folder chosen by argument, variable or checkout default.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: Every planted violation of a defined set of at least eight kinds (forbidden import at top level, in a function, under a type-checking condition, leaving relative import, undeclared library, bad dynamic import, new reference outside the tree, forbidden import in a test) is caught with file and line, and the real tree reports zero violations.
- **SC-002**: A copy of the framework alone, with no installation and no project file, imports in a fresh process and runs the shared small scenario with results equal to those of the installed package apart from the lines that show where the code was loaded from.
- **SC-003**: A built wheel and source distribution contain the `aoc_framework` package, the metadata and the licence, and zero files from `aoc`, `utils`, `aoc-data/`, `tests/`, `specs/` or `docs/`.
- **SC-004**: The unpacked wheel (automation) and an environment with only the built wheel installed (owner acceptance) import the framework and report the same name and version as the package carries, and the wheel's metadata matches the declared dependencies and licence.
- **SC-005**: The identification text is the same string in a checkout, a source copy and an installed package, and differs from the text before this feature only in the name part and the version number.
- **SC-006**: A test fails whenever any two of the package's version, the project file's version and the lock file's version differ.
- **SC-007**: With the data folder chosen by argument or by variable, the framework reads and writes only inside that folder, with the modes of features 001 to 004; with no setting and no checkout, it creates nothing.
- **SC-008**: No token-like string appears in the built archives or the repository (a scan in the final gates and the owner's sweep: the 96-hex-character pattern over the working tree, and the 64-hex-character and `session=` patterns over the unpacked archives; the package hashes in `uv.lock` are not tokens), and automated builds run offline.
- **SC-009**: The owner can find the package rule, the self-contained rule, both allow-lists and the build and install instructions in named places (the constitution Principle I text, the `CLAUDE.md` layout lines, the README sections "Framework boundary" and the build and install instructions, and `tests/aoc_framework/package/allowlists.py`).
- **SC-010**: After the rename the repository holds zero references to the old import name outside the historical records, and the whole existing suite passes with the same results (the tests renamed, not rewritten).

## Assumptions

- The build tool, the version scheme and when the version is bumped, the tag and changelog policy, the name of the data-folder variable and the exact allow-lists are decisions for the planning step, within the requirements above.
- The third-party allow-list is what the framework imports today (`aocd`, `urllib3`); `aocd-example-parser` is loaded by `aocd` by name, is not imported by the framework, and is declared as a dependency of the distribution (FR-025).
- The package is built and installed locally for now; publishing to a registry, the GitHub remote and the "All threads must be resolved" setting stay with the publication feature (TODO-011, TODO-012).
- Positional-parameter support stays with TODO-022; the rest of the foundation items (TODO-017, TODO-023, TODO-031, TODO-032) stay with their feature.
- The repository keeps one project file, which becomes the framework's (FR-026); the checkout default data folder is still `aoc-data/` beside it; a source copy works without it because the identity is carried by the package and does not depend on the project file being present.
- A source copy (and a checkout) needs the three declared dependencies installed in the environment: the source copy is self-contained with respect to this repository, not with respect to third-party libraries.
- The rename is the first implementation slice, done mechanically with the history preserved, before the guards are written, so they are written against the final name; the constitution amendment (2.0.0) names `aoc_framework`; the shorter distribution name `aoc-framework` was considered and not chosen (the owner kept `advent-of-code-framework`).
- Acceptance Run 6 (the owner, Bash as planned and confirmed again when Run 6 is planned, `python -c`, a throwaway environment for the install) is added in a later step; results are recorded only from the owner's reports.
- The constitution amendments (2.0.0, done in `cec6730`, and the 2.1.0 follow-up of task T031a, the first commit of the second merge request) are made in their own steps with the constitution skill; this specification only requires them.
- The work goes to GitLab as four merge requests (A0: the documents; A: the rename; B: guards, identity and data folder; C: the package, documents and acceptance), each green on its own.
- The data-folder state is deliberately small: only an explicit `configure_aocd(data_dir=...)` creates a record, the variable and the checkout default are resolved on every call, a second explicit, different folder is refused (the same folder again is harmless), and callers configure before first use (the variable or the checkout default followed by an explicit folder is allowed, so the guarantee covers two explicit folders only).
- The built-in contact address of the identification text stays the owner's (feature 003); the README documents it and how to change or empty it; a different packaged default is not part of this feature.
