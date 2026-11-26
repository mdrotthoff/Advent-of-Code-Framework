---

description: "Task list for feature 005 - self-contained and installable framework"
---

# Tasks: Self-Contained and Installable Framework

**Input**: Design documents from `/specs/005-installable-framework/`

**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/ (python-api.md, package-contents.md, boundary-rules.md, errors.md), quickstart.md

**Tests**: REQUIRED. Constitution Principle VIII overrides the template's "tests optional" default: every implementation task is preceded by its test tasks. The guard tests pass on today's tree, so their red evidence is the mutation run (T014), not a failing real tree.

**Organization**: Setup, one foundational phase (the rename), then user-story phases. Dependencies decide the order: US1 (guards) comes right after the rename; US3 (identity and version) and US4 (data folder) come before US2 (the package and the three situations) because the package needs their behaviour final and rule B6 needs the project file; US5 (documents) comes last.

## Format: `[ID] [P?] [Story] Description {Cn}`

- **[P]**: Can run in parallel (different files, no dependency on an incomplete task)
- **[Story]**: US1 to US5 (user-story phases only)
- **{Cn}**: the commit that contains the task (see "Commit slices")

## Working rules (apply to every task)

- **Tests first**: write the test task(s), run them and see them fail (red), then write the code (green). A commit contains one slice's tests **and** code together, because pre-commit runs pytest. Tick a task's checkbox in the commit that completes it.
- **Test layout**: `tests/aoc_framework/<subpackage>/<module>/{unit,integration,bdd}/`; edits to existing tests stay in their current folders. Every test carries the mark matching its folder (`@pytest.mark.unit`, `@pytest.mark.integration`, `@pytest.mark.bdd`; `tests/conftest.py` fails a test that breaks this). The new guards live in `tests/aoc_framework/package/{unit,integration}/`.
- **No network, no real browser, no real prompt, no real waiting**: pytest-socket allows loopback only; the wheel and the sdist are built offline with `uv build --no-build-isolation` (the backend `uv_build`, installed from the dev-group dependency `uv-build`). Every test uses its own `tmp_path`; tests are safe under pytest-xdist and random order. Test data is made up, never a real token or puzzle text.
- **Helpers across test files**: tests run with `--import-mode=importlib`, so a test module cannot import a sibling file by name. Shared helpers are conftest fixtures (`tests/aoc_framework/package/conftest.py` holds the boundary scanner and loads `allowlists.py` by path with `importlib.util`); one-off helpers stay inline in the test module, as in `tests/aoc_framework/users/accounts/unit/test_single_file_owner.py`.
- **Code rules (Principle VI)**: Ruff `select = ["ALL"]`, Pyrefly clean, full annotations, Google docstrings on every module, class and function, keyword-only parameters, DRY. Before every commit run `uvx ruff@0.17.4 format --check .` and `ruff check .` on the **whole tree** (Ruff formats Markdown code blocks, pre-commit skips Markdown).
- **Constraints quoted from the design (use verbatim in code and tests)**: variable `AOC_FRAMEWORK_DATA_DIR`; error class `DataFolderNotFoundError(UserError)` with the message "No data folder could be chosen. Pass `data_dir=` or set the environment variable AOC_FRAMEWORK_DATA_DIR to a folder."; identification text `advent-of-code-framework/<version>` plus ` (<contact>)` when the contact is not empty; `NAME = "advent-of-code-framework"`, `VERSION = "0.2.0"` in `src/aoc_framework/_about.py`; `ProjectIdentityError(*, source, reason)`; licence line `Copyright (c) 2026 David Rotthoff`; project file keys exactly as in `contracts/package-contents.md`; guard rule ids B1 to B6 and T1 to T2 and their messages as in `contracts/boundary-rules.md`.
- Every commit message and the merge request are presented for approval before they run (Principle VII). No branch is deleted. Nothing is pushed before T039.

## Commit slices

| Tag | Commit |
|-----|--------|
| C1 | `refactor: rename the framework package to aoc_framework` |
| C2 | `test: guard the framework boundary` (US1) |
| C3 | `feat(site): carry the name and version in the package` (US3) |
| C4 | `feat(users): choose the data folder by argument, variable or checkout` (US4) |
| C5 | `feat: build aoc_framework as the installable package advent-of-code-framework` (US2) |
| C6 | `test: run one scenario as a checkout, a source copy and an installed package` (US2) |
| C7 | `docs: document the installable framework and add the Run 6 cases` (US5) |
| C8 | `docs: record the Run 6 acceptance results` (owner-run, after the owner reports) |
| C9 | close-out docs on its own branch after the merge (spec Status, to-do items, memory) |

Task IDs are in dependency order within a phase; commit order is fixed by the tags.

---

## Phase 1: Setup (no commit)

- [ ] T001 Record the baseline: `git status` clean on `005-000-installable-framework`, `uv run pytest` (1687 tests, branch coverage 100%), `uvx ruff@0.17.4 format --check .`, `ruff check .`, `pyrefly check` all green; note the numbers for the later comparison.
- [ ] T002 Write the rename script in the session scratchpad (not committed): `git mv src/framework src/aoc_framework`, `git mv tests/framework tests/aoc_framework`, then rewrite **code-form references only** in tracked text files per research R-09 (`from framework`, `import framework`, `framework.users|site|cache|private_files` in code, strings, patch targets, the lazy-export table and prose, `src/framework`, `tests/framework`, `BDD_ROOT = "framework"` in `tests/conftest.py`, the marker text in `pyproject.toml`), leaving the plain word "framework" and the historical records (`docs/user-acceptance-testing.md` Runs 1 to 5 evidence, `specs/001..004`) untouched. Dry-run it on a copy of the repository: zero code-form references remain outside the historical files, and the same number of tests pass.
- [ ] T003 Write the guard mutation driver in the scratchpad (not committed), modelled on the feature 004 driver: plants each violation of `contracts/boundary-rules.md` into a copy of the real tree and runs only the self-contained tests; used by T014.

**Checkpoint**: baseline recorded; the rename dry-run passes.

---

## Phase 2: Foundational (the rename) {C1}

**Purpose**: every later slice is written against the final name (FR-024, SC-010).

- [ ] T004 Run the rename script for real: the two `git mv` commands and the rewrite (T002); `git status` shows renames, not delete-and-add. {C1}
- [ ] T005 Run `uvx ruff@0.17.4 format .`; fix by hand any E501 or wrapping issue that the longer name causes (long strings in tests stay as plain wrapped strings); `ruff check .` and `pyrefly check` clean. {C1}
- [ ] T006 Clean stale caches so nothing shadows the new package: remove `__pycache__` folders and `.pyc` files under `src/` and `tests/` (and check `find . -name framework -type d -not -path './.venv/*'` finds nothing). {C1}
- [ ] T007 Run the whole suite: the same test count and coverage as T001; `grep -rnE "(from|import) framework\b|src/framework|tests/framework" . --include=* -I` (excluding `.git`, `.venv`, `local/`, `coverage/`, `specs/005-installable-framework/` where the rename is described on purpose, and the historical records `docs/user-acceptance-testing.md` Runs 1 to 5 and `specs/001..004`) prints nothing. Commit C1. {C1}

**Checkpoint**: the repository imports `aoc_framework` everywhere; behaviour unchanged.

---

## Phase 3: User Story 1 - The boundary is enforced (Priority: P1) {C2}

**Goal**: a change that breaks the boundary fails an automated check with file, line and rule.

**Independent Test**: planted violations in temporary trees are all caught; the real source and test trees pass.

- [ ] T008 [P] [US1] Write unit tests in `tests/aoc_framework/package/unit/test_boundary_scanner.py` for rules B1 to B5 on temporary trees (a parametrized table of at least eight planted violations: forbidden import at top level, inside a function and under `TYPE_CHECKING`; a relative import that leaves the package; an undeclared third-party library; a dynamic `importlib.import_module` to a non-`aoc_framework` target; a dynamic import at an unlisted site; a new `pyproject.toml` string); each expects the matching rule id and the message format `<file>:<line>: ... (rule Bn)` {C2}
- [ ] T009 [P] [US1] Write unit tests in `tests/aoc_framework/package/unit/test_test_tree_boundary.py` for rules T1 and T2 on a temporary test tree (a test importing `aoc` or `utils` fails T1; a fresh-process test missing from the exception list fails T2) {C2}
- [ ] T010 [US1] Create `tests/aoc_framework/package/allowlists.py` (typed constants with a reason comment per entry): third-party imports `aocd`, `urllib3`; permitted outside reads (`pyproject.toml` only in `users/paths.py`); the dynamic-import site `site/__init__.py` with the target prefix `aoc_framework.`; the documented test exceptions, taken from the real tests that start a process or copy the project file (`tests/aoc_framework/cache/errors/integration/test_errors_across_processes.py`, `site/identity/integration/test_identity_real_project.py`, `site/package/integration/test_lazy_exports.py`, `users/_aocd/integration/test_gateway_order.py`, `users/paths/bdd/test_runtime_data.py`, `users/paths/unit/test_paths.py`, `users/plain_browser/conftest.py`, `users/plain_browser/unit/test_plain_session_lifecycle.py`, `users/public_api/integration/test_fresh_import.py`, `users/registry/integration/test_token_file_failures.py`, `users/store/integration/test_record_verified_atomic.py`, `users/store/integration/test_store_integration.py`; adjust to what the scan finds) {C2}
- [ ] T011 [US1] Implement the scanner in `tests/aoc_framework/package/conftest.py` with the standard `ast` module (imports at any depth, relative levels, dynamic-import call sites, `pyproject.toml` string constants outside docstrings) and the loader for `allowlists.py` (`importlib.util.spec_from_file_location`); make T008 and T009 pass {C2}
- [ ] T012 [US1] Write unit tests in `tests/aoc_framework/package/unit/test_real_tree_boundary.py`: the real `src/aoc_framework` tree has no violation of B1 to B5 and the real `tests/aoc_framework` tree none of T1 and T2 (FR-001 to FR-007) {C2}
- [ ] T013 [US1] Add an import-only integration test in `tests/aoc_framework/package/integration/test_source_copy_imports.py`: a copy of `src/aoc_framework` alone (no `aoc`, no `utils`, no project file) is imported in a fresh process with `PYTHONPATH` set to the copy (not `python -I`, which ignores `PYTHONPATH`); the import of `aoc_framework.users`, `.site` and `.cache` succeeds (FR-007); the full scenario run is T028 {C2}
- [ ] T014 [US1] Run the mutation driver (T003) against a copy of the real tree: every planted violation of the set in `contracts/boundary-rules.md` makes the guards fail with the matching rule; record the count (for example "9/9 caught") in the C2 commit message; gates; commit C2 {C2}

**Checkpoint**: the boundary is enforced (MVP step 1); nothing else behaves differently.

---

## Phase 4: User Story 3 - Identity, version and licence are carried by the package (Priority: P3) {C3}

**Goal**: the request identification is `advent-of-code-framework/<version>` and no code reads the project file for it.

**Independent Test**: with no project file next to the source, the identity and `__version__` are available and equal to the constants.

- [ ] T015 [P] [US3] Write unit tests in `tests/aoc_framework/site/identity/unit/test_identity.py` (replace the file-reading cases): `project_identity()` returns `("advent-of-code-framework", "0.2.0")` and reads no file; `user_agent(*, contact_email="")` is `advent-of-code-framework/0.2.0` and with a contact `advent-of-code-framework/0.2.0 (<contact>)`; an unsafe name or version (patched `_about` values) raises `ProjectIdentityError(source=, reason=)` before any request; `aoc_framework.__version__` equals `_about.VERSION`; and give `_about` the three test folders Principle VIII requires: `tests/aoc_framework/_about/unit/test_about.py` (the constants), `tests/aoc_framework/_about/integration/test_about_fresh_process.py` (a fresh `python -c` prints `aoc_framework.__version__` and the name, equal to the constants) and `tests/aoc_framework/_about/bdd/test_about.py` with `bdd/features/about.feature` (two scenarios: the package reports its name and version; the same version appears in the identification text) {C3}
- [ ] T016 [P] [US3] Update `tests/aoc_framework/site/identity/bdd/test_request_identity.py` and its feature file (name part `advent-of-code-framework`, the same text in all situations), `tests/aoc_framework/site/identity/integration/test_identity_real_project.py` (now a source-copy run, identity text only: no project file, same text), and every test or fixture that passed `root=` or quoted `advent-of-code/0.1.0` (found with `grep -rn "root=\|advent-of-code/" tests/aoc_framework`: includes `tests/aoc_framework/site/conftest.py`, `site/errors/bdd/test_error_messages.py`, `site/errors/integration/test_errors_raised.py`, `site/policy/*`) {C3}
- [ ] T017 [US3] Create `src/aoc_framework/_about.py` (`NAME = "advent-of-code-framework"`, `VERSION = "0.2.0"`, module docstring) and expose `__version__` in `src/aoc_framework/__init__.py` (import only `_about`); rewrite `src/aoc_framework/site/identity.py` (no file read, no `find_project_root` import, the `root` parameter removed, `SAFE_TOKEN` check kept); change `ProjectIdentityError(*, source, reason)` and its message in `src/aoc_framework/site/errors.py` per `contracts/errors.md`; update every caller; update the module docstring of `identity.py` {C3}
- [ ] T018 [US3] Gates (whole-tree ruff format and check, pyrefly, pytest with coverage >= 90%), then commit C3 {C3}

**Checkpoint**: the identification text is the same string in any situation; the version is `0.2.0` in the package (the project file is brought in line in C5).

---

## Phase 5: User Story 4 - An installed copy or a source copy finds its data folder (Priority: P4) {C4}

**Goal**: argument, then `AOC_FRAMEWORK_DATA_DIR`, then the checkout default, else a clear error that creates nothing.

**Independent Test**: each of the four resolution steps in a temporary layout.

- [ ] T019 [P] [US4] Write unit tests in `tests/aoc_framework/users/paths/unit/test_paths.py`: `find_checkout_root()` returns the root for the layout `<root>/src/aoc_framework/users/paths.py` with `<root>/pyproject.toml`, returns `None` for an installed layout (`.../site-packages/aoc_framework/...`) and for a copy inside another project's virtual environment; `resolve_data_dir` order (argument beats variable beats checkout; an empty variable is ignored; none gives `DataFolderNotFoundError`); the error case creates no folder {C4}
- [ ] T020 [P] [US4] Write unit tests for `DataFolderNotFoundError` in `tests/aoc_framework/users/errors/unit/test_data_folder_error.py` (message exactly as quoted above, names the argument and the variable, pickling rebuild through `UserError._details`) and extend the BDD feature in `tests/aoc_framework/users/paths/bdd/` with the five scenarios of User Story 4 {C4}
- [ ] T021 [US4] Implement in `src/aoc_framework/users/paths.py` (`find_checkout_root()`, the new `resolve_data_dir` order, variable constant `ENV_FRAMEWORK_DATA_DIR = "AOC_FRAMEWORK_DATA_DIR"`; remove `find_project_root`) and add `DataFolderNotFoundError` to `src/aoc_framework/users/errors.py` and the public exports; update every caller and test that used `find_project_root` (`tests/aoc_framework/users/paths/*`, `users/registry/integration/test_user_lifecycle.py`, others found by grep) {C4}
- [ ] T022 [US4] Gates, then commit C4 {C4}

**Checkpoint**: an installed or source-copy use can choose its data folder; a checkout still defaults to `aoc-data/`.

---

## Phase 6: User Story 2 - The framework works installed or from a source copy, and a package can be built (Priority: P2) {C5, C6}

**Goal**: build the package from the one project file, with only `aoc_framework` inside, and prove the same behaviour in three situations.

**Independent Test**: build offline, list the archives, unpack the wheel, run the shared scenario in the checkout, a source copy and the unpacked wheel with equal output.

### Package {C5}

- [ ] T023 [P] [US2] Write unit tests in `tests/aoc_framework/package/unit/test_project_file.py`: the project file's `name`, `version` equal to `_about.VERSION`, the exact dependency set, `license = "MIT"`, `license-files`, `[build-system]` (`uv_build`), `module-name`, `module-root`, no `readme`, no `package = false`; the version-consistency guard (`_about.VERSION` equals `[project].version` equals the `advent-of-code-framework` entry of `uv.lock`, SC-006); rule B6 (every allow-listed third-party import is backed by a declared dependency, and every declared import name is allow-listed or the plugin `aocd-example-parser`) {C5}
- [ ] T024 [P] [US2] Write integration tests in `tests/aoc_framework/package/integration/test_build_contents.py`: `uv build --wheel --no-build-isolation --out-dir <tmp>` and `uv build --sdist ...` succeed offline (every `uv build` runs with `--offline` and `UV_OFFLINE=1` in the child environment and must exit 0, which verifies FR-010; pytest-socket does not cover subprocesses); the wheel lists only `aoc_framework/` (with `py.typed`) and the `*.dist-info` folder including `LICENSE`; the sdist lists the framework, `pyproject.toml` and `LICENSE` and none of `src/aoc`, `src/utils`, `tests/`, `specs/`, `docs/`, `coverage/`, `local/`, `aoc-data/`, `.specify/`, `.claude/` (FR-009, SC-003) {C5}
- [ ] T025 [US2] Rewrite `pyproject.toml` per `contracts/package-contents.md` (project table, `[build-system]`, `[tool.uv.build-backend]` with `source-exclude`, `uv-build>=0.13.7,<0.14` (the PyPI name of the backend `uv_build`) in the dev group, remove `package = false`); **start with a probe**: run `uv build --no-build-isolation --out-dir <tmp>` right after the edit and, if uv 0.13.7 rejects `source-exclude` or `license-files`, adjust the keys and record the final keys in `contracts/package-contents.md` and research R-01 in the same commit; create `LICENSE` (standard MIT text with `Copyright (c) 2026 David Rotthoff`; **show the text to the owner for approval before writing**) and the empty `src/aoc_framework/py.typed`; confirm `dist/` is gitignored (add it if not); run `uv lock` and `uv sync`; the README licence line is part of C7 {C5}
- [ ] T026 [US2] Gates (the editable install means `uv sync --locked` must pass), then commit C5 {C5}

### Three situations {C6}

- [ ] T027 [US2] Write the shared scenario inside `tests/aoc_framework/package/integration/test_three_situations.py` as one script text run with `python -c`: it prints the package name and version, `__version__`, `user_agent(contact_email="")`, the resolved data folder with `AOC_FRAMEWORK_DATA_DIR` set to a temp folder, and `list_users()` of the empty temp folder; the environment is minimal (`PATH`, `PYTHONPATH`) and the working folder is a temp folder, never the repository {C6}
- [ ] T028 [US2] In the same file, run the full scenario (a) in the checkout, (b) as a source copy (copy of `src/aoc_framework` alone, `PYTHONPATH` only, no project file), (c) from the unpacked wheel built offline into a temp site folder; assert the three outputs are equal and the identification text is `advent-of-code-framework/0.2.0` (FR-008, FR-012, FR-015, SC-002, SC-004, SC-005) {C6}
- [ ] T029 [US2] Gates, then commit C6 {C6}

**Checkpoint**: an installable package exists (MVP step 2); both ways of use are tested.

---

## Phase 7: User Story 5 - The rules are written down (Priority: P5) {C7}

**Goal**: the documents agree with the constitution 2.0.0 and the owner can find the rules.

**Independent Test**: read the constitution, `CLAUDE.md` and the README: the package rule, the self-contained rule, both allow-lists and the build, install and source-copy instructions are present; no statement says the project cannot be installed.

- [ ] T030 [P] [US5] Update `README.md`: what the package is, build (`uv build`), install from a wheel, source-copy use, the variable `AOC_FRAMEWORK_DATA_DIR`, the identification text, the licence line (covers this repository's own code only; puzzle text and inputs are never committed or redistributed), a "Framework boundary" section pointing to `tests/aoc_framework/package/allowlists.py`; commands lose `PYTHONPATH=src` only where the editable install makes it unnecessary; all version and identification strings follow FR-017 (`advent-of-code-framework/0.2.0`) {C7}
- [ ] T031 [P] [US5] Update `CLAUDE.md`: the Layout, Tooling and Multi-user lines (package `aoc_framework`, one project file, build and install commands, the variable), remove "not an installable package", keep the no-CLI rule {C7}
- [ ] T032 [P] [US5] Add a short "Versions" section to `docs/working-agreements.md`: semantic versions, while the major number is 0 a MINOR bump may break, the bump is made in the merge request of the change that needs it, optional tags `vX.Y.Z` on `main` (never deleted), no `CHANGELOG.md`, the guard that keeps the package, the project file and `uv.lock` equal {C7}
- [ ] T033 [P] [US5] In `docs/user-acceptance-testing.md`: extend the history note (the import name changed to `aoc_framework`; earlier commands name the old module), and add **Run 6** cases UAT-59 to UAT-63 per `quickstart.md` and research R-12 (Bash, `python -c`, a throwaway environment outside the repository for the install), every case "Not run", the Run 6 result table, the run-table row and no sign-off row {C7}
- [ ] T034 [P] [US5] Add a one-line note to the header of each of `specs/001-multi-user-support/spec.md`, `specs/002-page-caching/spec.md`, `specs/003-site-interaction/spec.md` and `specs/004-account-identity/spec.md`: the package was renamed `aoc_framework` by feature 005; the text keeps the old name as history {C7}
- [ ] T035 [US5] Write a test in `tests/aoc_framework/package/unit/test_old_name_gone.py`, the permanent form of the check in T007, that scans the tracked text files for code-form references to the old import name and allows only the listed historical files (SC-010; its patterns are built by string concatenation, for example `"from " + "framework"`, so its own source never matches, and its exclusions live in one constant: `specs/001..005`, `docs/user-acceptance-testing.md`, `local/`, `coverage/`, `.git`, `.venv`; a unit check of its own logic uses a temporary tree where one offending line is reported and one in an excluded folder is not), and also fails when `README.md`, `CLAUDE.md`, `docs/working-agreements.md`, `docs/README.md` or anything under `tests/` still quotes the old identification text (`advent-of-code/0.1.0` or `advent-of-code/<version>`; FR-017); `docs/user-acceptance-testing.md` and `specs/001..004` are historical records and excluded (the Run 6 text is checked by reading); run it after T030 to T034 {C7}
- [ ] T036 [US5] Whole-tree `uvx ruff@0.17.4 format --check .` and `ruff check .` (Markdown code blocks too), gates, then commit C7 {C7}

**Checkpoint**: the documents agree with the constitution; the Run 6 cases are ready for the owner.

---

## Phase 8: Polish (no commit)

- [ ] T037 Run `uv build` for real (network allowed on the owner's machine) and inspect both archives against `contracts/package-contents.md`; report the file lists.
- [ ] T038 Run a fresh `uv sync --locked`, then the full gates: `uv run pytest` (coverage >= 90%, expect 100%), `uvx ruff@0.17.4 format --check .`, `ruff check .`, `pyrefly check`.
- [ ] T039 Push the branch after approval (`git push -u origin 005-000-installable-framework`) and check the pipeline with `glab ci status` (lint and test green).

---

## Phase 9: Owner acceptance and merge {C8, C9}

- [ ] T040 Owner runs the Run 6 cases UAT-59 to UAT-63 and reports each outcome (the assistant never marks Pass); commands are given one test at a time.
- [ ] T041 Record the Run 6 results and the run-table row from the owner's reports only; the sign-off row is the owner's {C8}
- [ ] T042 `/gl-mr` (owner-invoked) after the title, description and target are approved; the owner merges in GitLab; `/gl-sync` afterwards
- [ ] T043 Close-out on a new branch (`/gl-branch --feature 5 close-out`): spec Status to Implemented; `local/to-do.md` (TODO-014, 019, 020, 021 and 024 to Done; follow-ups); memory notes (the rename, `python -c` for interactive commands, the data-folder variable); delete scratch files {C9}
- [ ] T044 Plan feature 006 (the remaining foundations: TODO-022, 017, 023, 031, 032 and the follow-ups)

---

## Requirement coverage

| Requirement | Tasks |
|-------------|-------|
| FR-001 to FR-007 (boundary) | T008 to T014 |
| FR-008, FR-011 (usable in three situations, install) | T027, T028, T040 |
| FR-009, FR-010 (build contents, no publishing) | T024, T025, T037 |
| FR-012, FR-013 (identity, safety rule) | T015 to T017 |
| FR-014, FR-017 (`__version__`, guard, hand-written strings) | T015, T017, T023, T030, T032 |
| FR-015 (identification text) | T015, T016, T028, T030 |
| FR-016 (licence) | T023, T025, T030 |
| FR-018, FR-019 (data folder) | T019 to T021 |
| FR-020 (constitution 2.0.0) | done in `cec6730`; verified by T031 and T035 |
| FR-021 (documents, allow-lists in one place) | T010, T030 to T034 |
| FR-022, FR-023 (rules that stay) | every gate task (T007, T014, T018, T022, T026, T029, T036, T038) |
| FR-024 (rename) | T002, T004 to T007, T035 |
| FR-025 (dependencies) | T023, T025 |
| FR-026 (project file) | T023, T025 |
| SC-001 | T008, T014 |
| SC-002, SC-004 | T013, T028, T040 |
| SC-003 | T024, T037, T040 |
| SC-005 | T016, T028 |
| SC-006 | T023 |
| SC-007 | T019, T028, T040 |
| SC-008 | T038, T040 (no-token sweep) |
| SC-009 | T030, T031, T010 |
| SC-010 | T007, T035 |

---

## Dependencies & Execution Order

- **Phase 6**: C5 needs C3 (the version) and C4; rule B6 (T023) needs the project file of T025. **Phase 3**: C2 needs only C1.
- **Phase 7** after the API and the package are final; **Phase 8** after C7; **Phase 9** after the push.

```text
T001..T003 -> T004..T007 -> T008..T014 -> T015..T018 -> T019..T022
T022 -> T023..T026 -> T027..T029 -> T030..T036 -> T037..T039 -> T040 -> T041 -> T042 -> T043 -> T044
```

### Parallel opportunities

- T008 and T009; T015 and T016; T019 and T020; T023 and T024 (separate test files, before their implementation).
- T030 to T034 (five documents).

## Implementation Strategy

1. **MVP step 1**: C1 and C2 (the rename and the guards): the boundary is enforced and the framework is movable.
2. **MVP step 2**: C3 to C6: the identity, the data folder, the package and the proof that both ways of use work.
3. Then C7 (documents and Run 6 cases), the owner's acceptance (C8) and the close-out (C9).
4. Each slice is planned and approved before it starts; each commit message is approved before it runs; the mutation run (T014) happens inside C2.

## Notes

- 44 tasks, 9 commit slices; every task lists exact paths; tests precede code in every slice.
- The rename (C1) is the riskiest step and is mechanical: the whole suite and the dry run (T002) are the safety net.
- `uv_build` must be resolvable offline for T024 and T028 (its dependency `uv-build` is in the dev group, so `uv sync` installs it); if a test cannot build offline, fail it with a clear message instead of reaching for the network.
