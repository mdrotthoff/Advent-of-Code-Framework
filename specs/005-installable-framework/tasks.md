---

description: "Task list for feature 005 - self-contained and installable framework"
---

# Tasks: Self-Contained and Installable Framework

**Input**: Design documents from `/specs/005-installable-framework/`

**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/ (python-api.md, package-contents.md, boundary-rules.md, errors.md), quickstart.md

**Tests**: REQUIRED. Constitution Principle VIII overrides the template's "tests optional" default: every implementation task is preceded by its test tasks. The guard tests pass on today's tree, so their red evidence is the mutation run (T014), not a failing real tree. The feature goes to GitLab as **three merge requests** (see "Merge requests").

**Organization**: Setup, one foundational phase (the rename), then user-story phases. Dependencies decide the order: US1 (guards) comes right after the rename; US3 (identity and version) and US4 (data folder) come before US2 (the package and the three situations) because the package needs their behaviour final and rule B6 needs the project file; US5 (documents) comes last.

## Format: `[ID] [P?] [Story] Description {Cn}`

- **[P]**: Can run in parallel (different files, no dependency on an incomplete task)
- **[Story]**: US1 to US5 (user-story phases only)
- **{Cn}**: the commit that contains the task (see "Commit slices")

## Working rules (apply to every task)

- **Tests first**: write the test task(s), run them and see them fail (red), then write the code (green). A commit contains one slice's tests **and** code together, because pre-commit runs pytest. Tick a task's checkbox in the commit that completes it.
- **Test layout**: `tests/aoc_framework/<subpackage>/<module>/{unit,integration,bdd}/`; edits to existing tests stay in their current folders. Every test carries the mark matching its folder (`@pytest.mark.unit`, `@pytest.mark.integration`, `@pytest.mark.bdd`; `tests/conftest.py` fails a test that breaks this). The source-level guards live in `tests/aoc_framework/package/{unit,integration}/` (and the identity constants in `tests/aoc_framework/_about/`); the repository-level checks (project file, versions, lock file, build contents, the three-situation scenario, the old-name scan) live in the new tree `tests/repository/{unit,integration}/`, documented in `CLAUDE.md` next to `tests/infra` (they test the repository, not a source module).
- **No network, no real browser, no real prompt, no real waiting**: pytest-socket allows loopback only; the wheel and the sdist are built offline with `uv build <repository> --no-build-isolation --offline --python <sys.executable> --out-dir <tmp_path>/dist` (the backend `uv_build`, installed from the dev-group dependency `uv-build`; the child environment holds `PATH`, a temporary `HOME`, the parent's `UV_CACHE_DIR` and `UV_PYTHON_INSTALL_DIR`; a missing `uv` skips the test with a stated reason, a `uv-build` outside the pinned range fails it with a clear message). Every test uses its own `tmp_path`; tests are safe under pytest-xdist and random order. Test data is made up, never a real token or puzzle text.
- **Helpers across test files**: tests run with `--import-mode=importlib`, so a test module cannot import a sibling file by name. Shared helpers are conftest fixtures (`tests/aoc_framework/package/conftest.py` holds the boundary scanner and loads `allowlists.py` by path with `importlib.util`; `tests/repository/conftest.py` loads the same file by path); one-off helpers stay inline in the test module, as in `tests/aoc_framework/users/accounts/unit/test_single_file_owner.py`.
- **Code rules (Principle VI)**: Ruff `select = ["ALL"]`, Pyrefly clean, full annotations, Google docstrings on every module, class and function, keyword-only parameters, DRY. Before every commit run `uvx ruff@0.17.4 format --check .` and `ruff check .` on the **whole tree** (Ruff formats Markdown code blocks, pre-commit skips Markdown).
- **Data folder state (use verbatim)**: only an explicit `configure_aocd(data_dir=...)` sets the private record `_CONFIGURED`; `data_dir()` returns it, else resolves on every call (variable `AOC_FRAMEWORK_DATA_DIR`, then checkout, else the lazy error) and aligns aocd when `aocd.models.AOCD_DATA_DIR` differs from the chosen folder; the import-time call never sets the record; a raw `AOCD_DIR` is **ignored**; the variable and the explicit argument must be absolute (stripped; whitespace-only counts as empty; the argument is resolved at configure time); a second explicit, different folder is last-wins and existing `AocUser` and store objects keep their folder; the autouse `aocd_state` fixture saves and restores `_CONFIGURED` and `AOC_FRAMEWORK_DATA_DIR`; the `no_data_folder` fixture (patches `find_checkout_root` to `None`, clears the record and the variable) is the seam for "nothing chosen" tests.
- **Constraints quoted from the design (use verbatim in code and tests)**: variable `AOC_FRAMEWORK_DATA_DIR`; error class `DataFolderNotFoundError(UserError)` with the message "No data folder could be chosen. Call configure_aocd(data_dir=...) or set the environment variable AOC_FRAMEWORK_DATA_DIR to an absolute folder path."; `configure_aocd(*, data_dir=None, create=True, required=True)` (at import `_aocd.py` calls it with `create=False, required=False`, which never raises and changes nothing when no folder can be chosen); `find_checkout_root(*, start: Path | None = None) -> Path | None` (a checkout also needs `[project].name == "advent-of-code-framework"` in `<root>/pyproject.toml`); `BOUNDARY_SCAN_ROOT` and `REPOSITORY_ROOT` (environment variables read by the guard fixtures and by `tests/repository/conftest.py`, default the repository, used by the mutation runs); the variable must be an absolute path (a relative or `~` value raises the error naming the variable, an empty value is ignored); identification text `advent-of-code-framework/<version>` plus ` (<contact>)` when the contact is not empty; `NAME = "advent-of-code-framework"`, `VERSION = "0.2.0"` in `src/aoc_framework/_about.py`; `ProjectIdentityError(*, source, reason)`; licence line `Copyright (c) 2026 David Rotthoff`; project file keys exactly as in `contracts/package-contents.md`; guard rule ids B1 to B6 and T1 to T2 and their messages as in `contracts/boundary-rules.md`.
- Every commit message and the merge request are presented for approval before they run (Principle VII): a task that says "commit Cn" means "present the message for approval, then commit". No branch is deleted. Nothing is pushed before T039; the C8 commit gets its own approved push.

## Commit slices

| Tag | Commit |
|-----|--------|
| C1 | `refactor: rename the framework package to aoc_framework` (MR A) |
| C1a | `docs: amend constitution to v2.1.0 (browser probe, runtime data folder, non-mirroring test trees)` (MR B, first commit; T031a) |
| C2 | `test: guard the framework boundary` (US1; MR B; T013 is committed in C4) |
| C3 | `feat(site): carry the name and version in the package` (US3; MR B) |
| C4 | `feat(users): choose the data folder by argument, variable or checkout` (US4; MR B) |
| C5 | `feat: build aoc_framework as the installable package advent-of-code-framework` (US2; MR C) |
| C6 | `test: run one scenario as a checkout, a source copy and an installed package` (US2; MR C) |
| C7 | `docs: document the installable framework and add the Run 6 cases` (US5; MR C) |
| C8 | `docs: record the Run 6 acceptance results` (MR C; owner-run, after the owner reports) |
| C9 | close-out docs on its own branch after the merge (spec Status, to-do items, memory) |

Task IDs are in dependency order within a phase; commit order is fixed by the tags (C1, C1a, C2, C3, C4, C5, C6, C7, C8, C9).

## Merge requests

| MR | Branch | Contents |
|----|--------|----------|
| A | `005-000-installable-framework` | the spec documents, constitution 2.0.0 (`cec6730`) and **C1 (the rename)**; mechanical, reviewable with `git diff -M` |
| B | `005-001-guards-identity-data-folder` | **C1a** (constitution 2.1.0, first, so the browser-probe clause, the Principle IV wording and the non-mirroring trees are in force), then C2, C3, C4 |
| C | `005-002-package-and-acceptance` | C5, C6, C7, then the owner's Run 6 and C8; the close-out C9 follows on its own branch |

After each merge: `/gl-sync`, then `/gl-branch --feature 5 <name>` for the next branch (the naming rule keeps `005-000`, `005-001`, `005-002`). Each MR passes the gates alone; the constitution already says "installable" after MR A, before the package exists (an accepted ordering).

---

## Phase 1: Setup (no commit)

- [ ] T001 Record the baseline: `git status` clean on `005-000-installable-framework`, `uv run pytest` (1687 tests, branch coverage 100%), `uvx ruff@0.17.4 format --check .`, `ruff check .`, `pyrefly check` all green; note the numbers for the later comparison, the count of Python files under `src/framework` and `tests/framework` (34 and 161 today) and the sorted collected test ids (`uv run pytest --collect-only -q`).
- [ ] T002 Write the rename script in the session scratchpad (not committed): `git mv src/framework src/aoc_framework`, `git mv tests/framework tests/aoc_framework`, then rewrite **code-form references only** in tracked text files per research R-09: any token `\bframework\.(users|site|cache|private_files)\b` anywhere (code, strings, patch targets, logger names, ast module checks, docstrings, messages, the lazy-export table in `src/aoc_framework/site/__init__.py`), `(from|import) framework\b`, `src/framework`, `tests/framework`, bare string literals `["']framework["']` and path joins `/ "framework"`; plus hand edits listed in the script: `tests/conftest.py` (lines 6 and 14: docstring and `BDD_ROOT`; line 46 uses `{BDD_ROOT}` and needs no edit), `tests/infra/unit/test_marker_rules.py` (lines 31, 71, 77; line 77 must then assert `aoc_framework`, not the bare word, so it cannot pass by accident), the three tests that join `"src" / "framework"` (`tests/aoc_framework/users/_aocd/unit/test_gateway.py`, `users/accounts/unit/test_single_file_owner.py`, `users/public_api/unit/test_no_browser_library.py`) and the marker text in `pyproject.toml`; leave the plain word "framework" in prose (for example the docstring "Framework for interacting") and the historical records (`docs/user-acceptance-testing.md` Runs 1 to 5 evidence, `specs/001..004`) untouched. Dry-run it on a copy of the repository: zero code-form references remain outside the historical files, the same number of tests pass, `ruff check`, `ruff format --check` and `pyrefly check` are clean, and each of the three path-join tests still scans at least one file.
- [ ] T003 Write the guard mutation driver in the scratchpad (not committed): plants each violation of `contracts/boundary-rules.md` (ten planted cases of eight kinds in C2: B1 at top level, in a function and under `TYPE_CHECKING`, B2, B3, B4 twice, B5, T1, T2; B6 is added in C5) into a copy of the real tree and runs only the guard tests (`tests/aoc_framework/package`) with the environment variable `BOUNDARY_SCAN_ROOT` set to the copy; used by T014 and T023.

**Checkpoint**: baseline recorded; the rename dry-run passes.

---

## Phase 2: Foundational (the rename) {C1}

**Purpose**: every later slice is written against the final name (FR-024, SC-010).

- [ ] T004 Run the rename script for real: the two `git mv` commands and the rewrite (T002); `git status` shows renames, not delete-and-add, and `git diff -M --name-status` shows no unmatched delete and add pair (file history kept; if tiny files such as `__init__.py` fall below git's similarity threshold, accept it and say so, because the pre-commit gates forbid a pure-rename commit). {C1}
- [ ] T005 Run `uvx ruff@0.17.4 format .`; `ruff check --fix` is allowed for import order only; fix by hand any E501 or wrapping issue that the longer name causes (long strings in tests stay as plain wrapped strings); `ruff check .` and `pyrefly check` clean. {C1}
- [ ] T006 Clean stale caches so nothing shadows the new package: remove `__pycache__` folders and `.pyc` files under `src/` and `tests/` and the `coverage/` folder (and check `find . -name framework -type d -not -path './.venv/*'` finds nothing). {C1}
- [ ] T007 Run the whole suite: the same test count, coverage and sorted collected test ids as T001 (modulo the path rename); `grep -rnE "\bframework\.(users|site|cache|private_files)\b|(from|import) framework\b|src/framework|tests/framework|[\"']framework[\"']|/ *\"framework\"" . -I` (excluding `.git`, `.venv`, `local/`, `coverage/`, `specs/005-installable-framework/` where the rename is described on purpose, and the historical records `docs/user-acceptance-testing.md` Runs 1 to 5 and `specs/001..004`) prints nothing. Present the C1 commit message for approval, then commit. {C1}

**Checkpoint**: the repository imports `aoc_framework` everywhere; behaviour unchanged.

---

## Phase 3: User Story 1 - The boundary is enforced (Priority: P1) {C2}

**Goal**: a change that breaks the boundary fails an automated check with file, line and rule.

**Independent Test**: planted violations in temporary trees are all caught; the real source and test trees pass.

- [ ] T031a [US5] (MR B, first task) Amend the constitution with `/speckit-constitution` as one **MINOR** amendment (2.1.0), its own approved commit (**C1a**, planned and approved separately, with the whole-tree ruff checks): Principle I says the framework's only references outside its own tree are the project file, the data folder and the browser probe used by the sign-in; Principle IV says runtime data lives in a gitignored data folder (`aoc-data/` in a checkout); Principle VIII allows the non-mirroring trees `tests/infra` (test tooling) and `tests/repository` (repository-level checks) {C1a}

- [ ] T008 [P] [US1] Write unit tests in `tests/aoc_framework/package/unit/test_boundary_scanner.py` for rules B1 to B5 on temporary trees through `scan_source(*, root, allow) -> list[Violation]` (a parametrized table of at least ten planted cases: forbidden import at top level, inside a function and under `TYPE_CHECKING`, where B1 compares the exact top-level module so `aocd` and `aoc_framework` are not flagged; relative imports that leave the package, including in an `__init__.py` where the depth differs (B2); an undeclared third-party library, with standard-library names recognised by `sys.stdlib_module_names` (B3); a dynamic `importlib.import_module` to a non-`aoc_framework` target, an aliased `from importlib import import_module as x` call, `getattr(importlib, ...)`, `importlib.util.spec_from_file_location`, `runpy`, `exec`, `eval` and `__import__` at an unlisted site, and a lazy-export table at the listed site that holds a value not starting with `aoc_framework.` (B4); a new reference to `pyproject.toml`, to a home or system path (`Path.home`, `expanduser`, `~`, `/home`, `/etc`, `/usr`, `/tmp`), to `Path.cwd`, `os.getcwd`, `os.environ["HOME"]` or `XDG_*`, or to `__file__` parents outside the listed modules (B5, a tripwire for accidents and not a barrier against a determined author)); each expects the matching rule id and the message `<file>:<line>: ... (rule Bn)` with `<file>` relative to `root`; the scanner finds the lazy-export table as the dict literal of string values at the listed site {C2}
- [ ] T009 [P] [US1] Write unit tests in `tests/aoc_framework/package/unit/test_test_tree_boundary.py` for rules T1 and T2 on a temporary test tree (a test importing `aoc` or `utils` fails T1; a fresh-process or project-file test missing from the exception list fails T2); T2 is AST-based: a call to `subprocess.*`, `os.system`, `os.popen` or `multiprocessing`, a use of `sys.executable`, or a string constant containing `pyproject.toml`, never a docstring and never a mere constant such as `subprocess.DEVNULL`; T2 scans `test_*.py` and `conftest.py` files under `tests/aoc_framework` except the guard's own folder `tests/aoc_framework/package/` (it holds planted sample text); an allow-list entry that nothing uses fails a test with a message that prints the entry to delete (stale entries) {C2}
- [ ] T010 [US1] Create `tests/aoc_framework/package/allowlists.py` (typed constants, entries per (file, pattern) with substring matching, a reason comment per entry, and the table of distribution name to import name for rule B6: `advent-of-code-data` to `aocd`, `urllib3` to `urllib3`, `aocd-example-parser` is a plugin with no import): third-party imports `aocd`, `urllib3`; **temporary** entries, each commented "removed by T017 (C3)": `bs4` under `TYPE_CHECKING` in `cache/pages.py` (replaced by a `Protocol` in T017), and the references to `pyproject.toml` in `site/identity.py` and `site/errors.py`; the project-file reference in `users/paths.py`; the **browser probe** category (`Path.home()`, `/snap` and `/usr/lib/snapd/snapd` only in `users/browser.py` and `users/plain_browser.py`: where the Firefox of the sign-in lives, not data; `tempfile` only in `users/plain_browser.py` and `private_files.py`); the dynamic-import site `site/__init__.py` with the target prefix `aoc_framework.`; the documented test exceptions, **generated by the T2 scan** at this task and not typed from memory (`users/paths/bdd/test_runtime_data.py` has no match and is not an exception; files that only import `subprocess.DEVNULL` or mention it in a docstring, such as `users/plain_browser/conftest.py` and `unit/test_plain_session_lifecycle.py`, are not exceptions); the scan finds, for example, `cache/errors/integration/test_errors_across_processes.py`, `site/identity/integration/test_identity_real_project.py`, `site/package/integration/test_lazy_exports.py`, `users/_aocd/integration/test_gateway_order.py`, `users/paths/unit/test_paths.py`, `users/plain_browser/integration/test_plain_firefox_process.py`, `users/public_api/integration/test_fresh_import.py`, `users/public_api/unit/test_no_browser_library.py`, `users/registry/integration/test_token_file_failures.py`, `users/store/integration/test_record_verified_atomic.py`, `users/store/integration/test_store_integration.py`, `site/errors/bdd/test_error_messages.py`, `site/errors/integration/test_errors_raised.py`, `site/errors/unit/test_errors.py`, `site/identity/bdd/test_request_identity.py`, `site/identity/unit/test_identity.py`, `site/policy/unit/test_policy.py`; every later task in `tests/aoc_framework` (outside the `package` folder) that adds such a test (T015, T019, T020) adds its file here with a reason; `tests/repository` is not scanned by T2 {C2}
- [ ] T011 [US1] Implement the scanning functions in `tests/aoc_framework/package/scanning.py` (a plain module loaded by path, like `allowlists.py`, by `tests/aoc_framework/package/conftest.py` and later by `tests/repository/conftest.py`) with the standard `ast` module: `scan_source(*, root, allow) -> list[Violation]` and `scan_tests(*, root, allow) -> list[Violation]`, where a `Violation` holds the relative file, line, rule id and message; imports at any depth, relative levels, aliases of `import_module` and `__import__`, dynamic-import call sites and the lazy-export table, references to `pyproject.toml` and to home or system paths outside docstrings; the package conftest exposes them as fixtures whose default root is the repository and which read `BOUNDARY_SCAN_ROOT` when set; run T008 and T009 first and record why they fail, then make them pass {C2}
- [ ] T012 [US1] Write unit tests in `tests/aoc_framework/package/unit/test_real_tree_boundary.py`: the real `src/aoc_framework` tree has no violation of B1 to B5 and the real `tests/aoc_framework` tree none of T1 and T2 (FR-001 to FR-006); each test asserts a minimum number of scanned files (non-empty in every top-level folder, and at least 90% of the counts recorded in T001) so a wrong scanner root cannot make it pass vacuously; the guard fails on none of the browser-probe, project-file or lazy-export entries listed in `allowlists.py` {C2}
- [ ] T013 [US1] Add an import-only integration test in `tests/aoc_framework/package/integration/test_source_copy_imports.py` (written after T021, because it needs the lazy import; committed in **C4**; the `package` folder is not scanned by T2, so no allow-list entry is added): a copy of `src/aoc_framework` alone (no `aoc`, no `utils`, no project file) is imported in a fresh process started as `[sys.executable, "-S", "-c", SCRIPT]` with `PYTHONPATH` set to the copy followed by the parent's `sysconfig` purelib and platlib folders and `PYTHONDONTWRITEBYTECODE=1` (so the editable install's `.pth` is never processed; not `python -I`, which ignores `PYTHONPATH`); with no `AOC_FRAMEWORK_DATA_DIR` set, the import of `aoc_framework.users`, `.site` and `.cache` succeeds, `AOCD_DIR` stays unset and nothing is created (FR-007, FR-019); the script asserts that `aoc_framework.__file__` lies inside the copy and that the example-parser entry-point group `adventofcode.examples` is not empty {C4}
- [ ] T014 [US1] Run the mutation driver (T003, with `BOUNDARY_SCAN_ROOT` set to a copy of the real tree): every one of the ten planted cases makes the guards fail with the matching rule; draft the C2 commit message with the real count (for example "10/10 caught") and a sentence that the guards pass on the real tree on arrival, so the mutation run is their red evidence; present it for approval, run the gates, then commit C2 {C2}

**Checkpoint**: the source-level boundary is enforced (MVP step 1); nothing else behaves differently. The fresh-process import of a copy (T013) needs the lazy import and is committed in C4, so FR-007 and FR-019 are met from C4.

---

## Phase 4: User Story 3 - Identity, version and licence are carried by the package (Priority: P3) {C3}

**Goal**: the request identification is `advent-of-code-framework/<version>` and no code reads the project file for it.

**Independent Test**: with no project file next to the source, the identity and `__version__` are available and equal to the constants.

- [ ] T015 [P] [US3] Write unit tests in `tests/aoc_framework/site/identity/unit/test_identity.py` (replace the file-reading cases): `project_identity()` returns `("advent-of-code-framework", VERSION)` read from `_about` and reads no file; `user_agent(*, contact_email="")` is `advent-of-code-framework/<VERSION>` and with a contact `advent-of-code-framework/<VERSION> (<contact>)` (the expected version is derived from `_about.VERSION`, never typed; patched `_about` values must take effect, so there is no cache); an unsafe name or version (patched `_about` values) raises `ProjectIdentityError(source=, reason=)` before any request (the old `path=` argument becomes `source=`); `aoc_framework.__version__` equals `_about.VERSION`; and give `_about` the three test folders Principle VIII requires: `tests/aoc_framework/_about/unit/test_about.py` (the constants), `tests/aoc_framework/_about/integration/test_about_fresh_process.py` (a fresh `python -c` prints `aoc_framework.__version__` and the name, equal to the constants; add this file to `allowlists.py`) and `tests/aoc_framework/_about/bdd/test_about.py` with `bdd/features/about.feature` (two scenarios: the package reports its name and version; the same version appears in the identification text); add an integration check of `__version__` in `tests/aoc_framework/site/package/integration/` {C3}
- [ ] T016 [P] [US3] Update `tests/aoc_framework/site/identity/bdd/test_request_identity.py` and its feature file (name part `advent-of-code-framework`, the same text in all situations), `tests/aoc_framework/site/identity/integration/test_identity_real_project.py` (now a source-copy run, identity text only: no project file, same text) and every test that calls `user_agent(... root=...)`, `project_identity(` or `ProjectIdentityError(` (found with `grep -rnE "user_agent\(.*root=|project_identity\(|ProjectIdentityError\(" tests/aoc_framework`): `site/errors/bdd/test_error_messages.py`, `site/errors/integration/test_errors_raised.py`, `site/errors/unit/test_errors.py:68-72` (asserts the `path` payload and the `pyproject.toml` text) and `site/policy/unit/test_policy.py:207` (builds `ProjectIdentityError(path=...)`); after the rewrite remove from `allowlists.py` each T2 entry whose file no longer matches (`site/identity/unit/test_identity.py`, `site/identity/bdd/test_request_identity.py`, `site/errors/unit/test_errors.py`, `site/errors/bdd/test_error_messages.py`, `site/errors/integration/test_errors_raised.py`, `site/policy/unit/test_policy.py`; `test_identity_real_project.py` stays because it starts a process); the two files that quote `advent-of-code/0.1.0` are `site/identity/unit/test_identity.py` (rewritten by T015) and `site/identity/integration/test_identity_real_project.py`; `site/conftest.py` and the other `site/policy/*` tests call `user_agent` without `root=` and need no edit unless an assertion quotes the text {C3}
- [ ] T017 [US3] Run T015 and T016 first and record why they fail; then create `src/aoc_framework/_about.py` (`NAME = "advent-of-code-framework"`, `VERSION = "0.2.0"` in strict `X.Y.Z` form, module docstring) and expose `__version__` in `src/aoc_framework/__init__.py` (import only `_about`); rewrite `src/aoc_framework/site/identity.py` (no file read, no `find_project_root` import, the `root` parameter removed, no cache, `NAME` and `VERSION` read as attributes of the `_about` module at call time so tests can patch them, `SAFE_TOKEN` check kept); change `ProjectIdentityError(*, source, reason)` and its message in `src/aoc_framework/site/errors.py` per `contracts/errors.md`; replace the type-only `from bs4 import Tag` in `src/aoc_framework/cache/pages.py` by a structural `Protocol` `ArticleLike` defined in that module (`find_all("p")` returning items with `get_text` and `decompose`; assignable from `bs4.Tag`; the existing pages tests cover it); in `pyproject.toml` change `[project].name` to `advent-of-code-framework` and `[project].version` to `0.2.0` (the project stays `package = false` until C5), run `uv lock` and `uv sync --locked`, so that no commit has a name or version mismatch and `find_checkout_root` works in C4; update every caller; update the module docstring of `identity.py`; **remove the three temporary entries** (`bs4` in `cache/pages.py`, `pyproject.toml` in `site/identity.py` and `site/errors.py`) from `allowlists.py` {C3}
- [ ] T018 [US3] Gates (whole-tree ruff format and check, pyrefly, pytest with coverage >= 90%), then present the C3 commit message for approval and commit {C3}

**Checkpoint**: the identification text is the same string in any situation; the version is `0.2.0` in the package (the project file is brought in line in C5).

---

## Phase 5: User Story 4 - An installed copy or a source copy finds its data folder (Priority: P4) {C4}

**Goal**: argument, then `AOC_FRAMEWORK_DATA_DIR`, then the checkout default, else a clear error that creates nothing.

**Independent Test**: each of the four resolution steps in a temporary layout.

- [ ] T019 [P] [US4] Write unit tests in `tests/aoc_framework/users/paths/unit/test_paths.py`: `find_checkout_root(*, start=None)` returns the root for the layout `<root>/src/aoc_framework/users/paths.py` with `<root>/pyproject.toml` whose `[project].name` is `advent-of-code-framework` (the resolved path's `parents[2].name` is `src`), returns `None` for an installed layout (`.../site-packages/aoc_framework/...`), for a copy inside another project's virtual environment and for a copy inside another src-layout project (another project name), with a `start` path injected and symlinks resolved (an extracted sdist counts as a checkout: documented); `resolve_data_dir` order (argument beats variable beats checkout; an empty or whitespace-only variable is ignored; a relative or `~` value raises `DataFolderNotFoundError` naming the variable; an explicit relative argument is refused or resolved at configure time; none gives `DataFolderNotFoundError`); the error case creates no folder; `configure_aocd(create=False, required=False)` with no folder returns without error (an invalid variable is ignored at import and refused lazily), sets no `AOCD_DIR`, sets no record and patches nothing; only an explicit `configure_aocd(data_dir=...)` sets `_CONFIGURED`; `data_dir()` ignores a preset raw `AOCD_DIR` (with nothing chosen it raises `DataFolderNotFoundError`), resolves the variable set after import on every call and aligns aocd when its constants differ, and a second explicit, different folder is last-wins while existing stores keep their folder; a guard test calls every public gateway entry point (`aocd_get_owner` through the registry, `AocUser.puzzle`, `CachedPuzzle` construction, `check_token`, `get_user`, `list_users`) with nothing chosen and `HOME` pointed at a temporary folder in a fresh process and asserts nothing is created under `~/.config/aocd` (add that file to `allowlists.py` with a reason); add `users/paths/integration/test_data_folder_choice.py` (real folders and the real variable); update `tests/aoc_framework/conftest.py` so that `aocd_state` also saves and restores `_CONFIGURED` and `AOC_FRAMEWORK_DATA_DIR`, and add the `no_data_folder` fixture; update `users/paths/bdd/test_runtime_data.py` and `users/_aocd/integration/test_gateway_order.py`, which depend on the old checkout detection {C4}
- [ ] T020 [P] [US4] Write unit tests for `DataFolderNotFoundError` in `tests/aoc_framework/users/errors/unit/test_data_folder_error.py` (message exactly as quoted above, names `configure_aocd(data_dir=...)` and the variable, pickling rebuild through `UserError._details`), `tests/aoc_framework/users/errors/integration/test_data_folder_error_process.py` (raised in a child process and rebuilt in the parent; add this file to `allowlists.py` with a reason), extend the BDD feature in `tests/aoc_framework/users/paths/bdd/` with the five scenarios of User Story 4, and update the existing exhaustiveness tests: `users/public_api/unit/test_public_api.py` (the `configure_aocd` parameter list gains `required`; the new error is exported) and `users/errors/unit/test_errors.py` (the `error_cases` fixture and the exported-errors test) {C4}
- [ ] T021 [US4] Run T019 and T020 first and record why they fail; then implement in `src/aoc_framework/users/paths.py` (`find_checkout_root(*, start=None)` including the project-name check with the name taken from `_about`, the new `resolve_data_dir` order, variable constant `ENV_FRAMEWORK_DATA_DIR = "AOC_FRAMEWORK_DATA_DIR"`, the private record `_CONFIGURED` set only by an explicit argument, `configure_aocd(*, data_dir=None, create=True, required=True)`, and `data_dir()` that returns the record, else resolves on every call and aligns aocd, never trusting a raw `AOCD_DIR`; remove `find_project_root`), change the import-time call in `src/aoc_framework/users/_aocd.py` to `configure_aocd(create=False, required=False)`, add `DataFolderNotFoundError` to `src/aoc_framework/users/errors.py` and export it from `aoc_framework.users`; the gateway entry points: `users/registry.py` factories and `site/settings.py` already call `paths.data_dir()` first and `AocUser.puzzle` uses the account store's folder, so the one genuinely new call is in `CachedPuzzle.__init__` (`cache/puzzle.py`) and each new call has a test for the 90% gate; update every caller and test that used `find_project_root` (only `tests/aoc_framework/users/paths/unit/test_paths.py` and `src/aoc_framework/site/identity.py`, already changed in C3) and the tests that read `AOCD_DIR` directly (`users/paths/*`, `site/settings/unit/test_settings_read.py`, `users/_aocd/integration/test_gateway_order.py`; `tests/aoc_framework/conftest.py` only saves and restores it); then write T013 (the source-copy import test) and run it {C4}
- [ ] T022 [US4] Gates, then present the C4 commit message for approval and commit {C4}

**Checkpoint**: an installed or source-copy use can choose its data folder; a checkout still defaults to `aoc-data/`.

---

## Phase 6: User Story 2 - The framework works installed or from a source copy, and a package can be built (Priority: P2) {C5, C6}

**Goal**: build the package from the one project file, with only `aoc_framework` inside, and prove the same behaviour in three situations.

**Independent Test**: build offline, list the archives, unpack the wheel, run the shared scenario in the checkout, a source copy and the unpacked wheel with equal output.

### Package {C5}

- [ ] T023 [P] [US2] Write unit tests in `tests/repository/unit/test_project_file.py` (`tests/repository/conftest.py` loads `scanning.py` and `allowlists.py` by path and honours `REPOSITORY_ROOT`): the project file's `name`, `version` equal to `_about.VERSION`, the exact dependency set, `license = "MIT"`, `license-files`, `[build-system]` (`uv_build`), `module-name`, `module-root`, no `readme`, no `package = false`; the `LICENSE` file contains the exact line `Copyright (c) 2026 David Rotthoff`; an unparsable project file fails with a clear message; the consistency guard V1 (`_about.NAME` and `_about.VERSION` equal `[project].name` and `[project].version` equal the `advent-of-code-framework` entry of `uv.lock`, SC-006; message `V1: _about.py=<a>, pyproject.toml=<b>, uv.lock=<c>`); rule B6 using the shared scanning functions (every third-party import of `src/aoc_framework` is backed by a declared dependency through the table in `allowlists.py`, and every declared import name is allow-listed or the plugin `aocd-example-parser`; message with `<file>:<line>` of the import); extend the mutation run of T014 with the B6 case (an undeclared dependency) and record the result {C5}
- [ ] T024 [P] [US2] Write integration tests in `tests/repository/integration/test_build_contents.py`: `uv build <repository> --wheel ...` and `uv build <repository> --sdist ...` run with `--no-build-isolation --offline --python <sys.executable> --out-dir <tmp_path>/dist` and `UV_OFFLINE=1` in a child environment (`PATH`, a temporary `HOME`, the parent's `UV_CACHE_DIR` and `UV_PYTHON_INSTALL_DIR`) and must exit 0, which verifies FR-010 (pytest-socket does not cover subprocesses; nothing is written to the repository's `dist/`); the test skips with a stated reason when `uv` is not on `PATH` and fails with a clear message when the installed `uv-build` is outside the pinned range; the wheel lists only `aoc_framework/` (with `py.typed`, and no `__pycache__` or `.pyc`) and the `*.dist-info` folder including the licence; the wheel's `METADATA` has `Name: advent-of-code-framework`, `Version` equal to `_about.VERSION`, `Requires-Dist` equal to the FR-025 set and `License-Expression: MIT`; the sdist lists the framework, `pyproject.toml` and `LICENSE` and none of `src/aoc`, `src/utils`, `tests/`, `specs/`, `docs/`, `coverage/`, `local/`, `aoc-data/`, `.specify/`, `.claude/` (FR-009, SC-003) {C5}
- [ ] T025 [US2] Run T023 and T024 first and record why they fail; then rewrite `pyproject.toml` per `contracts/package-contents.md` (`[build-system]`, `[tool.uv.build-backend]` with `source-exclude`, `uv-build>=0.13.7,<0.14` (the PyPI name of the backend `uv_build`) in the dev group, remove `package = false`; the name and version were changed in C3); run `uv lock && uv sync` **first**, then **probe**: `uv build --no-build-isolation --out-dir <tmp>` and, if uv 0.13.7 rejects `source-exclude` or `license-files`, adjust the keys and record the final keys in `contracts/package-contents.md` and research R-01 in the same commit; create `LICENSE` (standard MIT text with `Copyright (c) 2026 David Rotthoff`; **show the text to the owner for approval before writing**) and the empty `src/aoc_framework/py.typed`; add `/dist/` to `.gitignore` (it is not ignored today); update the `CLAUDE.md` line "not an installable package", which is untrue from this commit on, and mention the new `tests/repository` tree next to `tests/infra` there; the README licence line is part of C7 {C5}
- [ ] T026 [US2] Gates (the editable install means `uv sync --locked` must pass), then present the C5 commit message for approval and commit {C5}

### Three situations {C6}

- [ ] T027 [US2] Write the shared scenario inside `tests/repository/integration/test_three_situations.py` as one script text run with `python -c`: it prints the Python version, the package name and version, `__version__`, `user_agent(contact_email="")`, the resolved data folder with `AOC_FRAMEWORK_DATA_DIR` set to a temp folder, `list_users()` of the empty temp folder, `aoc_framework.__file__` and `find_checkout_root()`; the child environment is minimal (`PATH`, `PYTHONPATH`, a temporary `HOME`, `PYTHONDONTWRITEBYTECODE=1`) and the working folder is a temp folder, never the repository; the test creates the temporary data folder with mode 0700 {C6}
- [ ] T028 [US2] In the same file, run the full scenario (a) in the checkout (normal start), (b) as a source copy (copy of `src/aoc_framework` alone, no project file), (c) from the unpacked wheel built offline into `<tmp_path>/dist` and unpacked into a temp site folder; (b) and (c) start the child as `[sys.executable, "-S", "-c", SCRIPT]` with `PYTHONPATH` = the copy or unpacked wheel first, then the parent's `sysconfig` purelib and platlib folders, so the editable install's `.pth` is never applied; for (b) and (c) assert that `aoc_framework.__file__` lies inside the copy or the wheel folder, that `aoc` and `utils` are not resolved from under the repository and that `find_checkout_root()` is `None`; assert the three outputs are equal apart from the location lines (`__file__`, `find_checkout_root()` and the data folder) and the identification text is `advent-of-code-framework/<version from _about>`; take before-and-after listings (names and modes) of the data folder, the working folder and the temporary `HOME` and assert only the data folder changes, with modes 0700/0600 (FR-008, FR-012, FR-015, SC-002, SC-004, SC-005, SC-007) {C6}
- [ ] T029 [US2] Show the scenario can fail: with `REPOSITORY_ROOT` pointing at a copy (mutation, scratchpad) alter `__version__` and break the wheel file list and record that the scenario and the contents test fail; gates; present the C6 commit message (stating which guards pass on arrival and the mutation result) for approval and commit {C6}

**Checkpoint**: an installable package exists (MVP step 2); both ways of use are tested.

---

## Phase 7: User Story 5 - The rules are written down (Priority: P5) {C7}

**Goal**: the documents agree with the constitution 2.0.0 and the owner can find the rules.

**Independent Test**: read the constitution, `CLAUDE.md` and the README: the package rule, the self-contained rule, both allow-lists and the build, install and source-copy instructions are present; no statement says the project cannot be installed.

- [ ] T030 [P] [US5] Update `README.md`: line 3 and line 25 no longer say the project is not installable; what the package is, build (`uv build`), install from a wheel, source-copy use, the variable `AOC_FRAMEWORK_DATA_DIR` (an absolute path), `configure_aocd(data_dir=...)` and the behaviour change that a raw `AOCD_DIR` is ignored, the identification text written as `advent-of-code-framework/<version>` (never a literal version) with the name and version said to come from the package and not from `pyproject.toml`, the licence line and the sentence "This licence covers this repository's own code only; Advent of Code puzzle text and inputs are not included and are never committed or redistributed.", a "Framework boundary" section pointing to `tests/aoc_framework/package/allowlists.py`; commands lose `PYTHONPATH=src` only where the editable install makes it unnecessary; every other version or identification string follows FR-017 {C7}
- [ ] T031 [P] [US5] Update `CLAUDE.md`: the Layout, Tooling and Multi-user lines (package `aoc_framework`, one project file, build and install commands, the variable and `configure_aocd`, `tests/repository`), remove any remaining "not an installable package" (line 5), keep the no-CLI rule {C7}
- [ ] T032 [P] [US5] Add a short "Versions" section to `docs/working-agreements.md`: semantic versions, while the major number is 0 a MINOR bump may break, the bump is made in the merge request of the change that needs it, optional tags `vX.Y.Z` on `main` (never deleted), no `CHANGELOG.md`, the guard that keeps the package, the project file and `uv.lock` equal {C7}
- [ ] T033 [P] [US5] In `docs/user-acceptance-testing.md`: extend the history note (the import name changed to `aoc_framework`; earlier commands name the old module), update the current safety rule at line 13 (it says the workspace is not installable), and add **Run 6** cases written in full (Traces, Preconditions, Steps, Expected, result row), every case "Not run", with the Run 6 result table and run-table row and no sign-off row: one scenario as a `python -c` string run unchanged in all three situations (prints the Python version, name, version, `__version__`, identification text, data folder, `list_users()`, `__file__`, `find_checkout_root()`), with the working folder stated, `.venv/bin/python -S` with `PYTHONPATH` from `sysconfig` for the source copy, `uv venv --python 3.15` for the throwaway environment and `dist/` cleaned so the exact wheel name is used; **UAT-59** follows the README build and install instructions literally, inspects the wheel (licence line, `License-Expression: MIT`, dependencies) and installs it; **UAT-60** source copy; **UAT-61** data folder (the variable, the error with none and nothing created, and `AOCD_DIR=/tmp/x` set in the environment is ignored); **UAT-62** the identification text is the same in all three situations; **UAT-63** the sweep with exact commands (token-like scan `grep -rEn '[0-9a-f]{64,}|session='` over tracked files, `dist/` and the unpacked archives; `stat` modes of the data folder; leftover processes and temporary folders; `git status`); **UAT-64** the boundary: copy the repository, append `import utils` to a framework module of the copy, run `BOUNDARY_SCAN_ROOT=<copy> uv run pytest tests/aoc_framework/package` and see a failure naming the file, the line and rule B1; optional **UAT-65** a version mismatch in a copy of `pyproject.toml` makes guard V1 fail {C7}
- [ ] T034 [P] [US5] Add a one-line note to the header of each of `specs/001-multi-user-support/spec.md`, `specs/002-page-caching/spec.md`, `specs/003-site-interaction/spec.md` and `specs/004-account-identity/spec.md`: the package was renamed `aoc_framework` by feature 005; the text keeps the old name as history {C7}
- [ ] T035 [US5] Write a test in `tests/repository/unit/test_old_name_gone.py`, the permanent form of the check in T007, that scans the **tracked** text files (`git ls-files`, so `aoc-data/`, `dist/`, caches and the gitignored `src/aoc` are never read) for the code-form regexes of T007 (any `framework.users|site|cache|private_files` token, `(from|import) framework`, `src/framework`, `tests/framework`, bare `"framework"` strings and `/ "framework"` path joins; a short list of allowed prose lines, for example the docstring "Framework for interacting") and allows only the listed historical files (SC-010; its patterns are built by string concatenation, for example `"from " + "framework"`, so its own source never matches, and its exclusions live in one constant: `specs/001..005`, `docs/user-acceptance-testing.md`; a unit check of its own logic uses a temporary tree where one offending line is reported and one in an excluded folder is not; it asserts a minimum number of scanned files taken from the tracked-file counts), and also fails when `README.md`, `CLAUDE.md`, `docs/working-agreements.md`, `docs/README.md` or anything under `tests/` still quotes the old identification text (`advent-of-code/0.1.0` or `advent-of-code/<version>`, built by concatenation too), a literal `advent-of-code-framework/0.` version or the phrases "not an installable package" and "non-installable" (FR-017, FR-021), or says the identification comes from `pyproject.toml`, and when `README.md` lacks the licence-scope sentence of T030 (FR-016); `docs/user-acceptance-testing.md` and `specs/001..004` are historical records and excluded (the Run 6 text is checked by reading); write and run it **before** T030 to T034 and record that it fails, then make it pass {C7}
- [ ] T036 [US5] Whole-tree `uvx ruff@0.17.4 format --check .` and `ruff check .` (Markdown code blocks too), gates, then present the C7 commit message for approval and commit {C7}

**Checkpoint**: the documents agree with the constitution; the Run 6 cases are ready for the owner.

---

## Phase 8: Polish (no commit)

- [ ] T037 Run `uv build` for real (network allowed on the owner's machine) and inspect both archives against `contracts/package-contents.md`; report the file lists.
- [ ] T038 Run a fresh `uv sync --locked`, then the full gates: `uv run pytest` (coverage >= 90%, expect 100%), `uvx ruff@0.17.4 format --check .`, `ruff check .`, `pyrefly check`, and the token-like scan `grep -rEn '[0-9a-f]{64,}|session=' $(git ls-files)` plus the same over `dist/` and the unpacked archives (SC-008): it must print nothing.
- [ ] T039 At the end of each merge request: push the branch after approval (`git push -u origin <branch>`: `005-000-installable-framework`, `005-001-guards-identity-data-folder`, `005-002-package-and-acceptance`) and check the pipeline with `glab ci status` (lint and test green).

---

## Phase 9: Owner acceptance and merge {C8, C9}

- [ ] T040 Owner runs the Run 6 cases UAT-59 to UAT-63 and reports each outcome (the assistant never marks Pass); commands are given one test at a time.
- [ ] T041 Record the Run 6 results and the run-table row from the owner's reports only; the sign-off row is the owner's {C8} After approval, push the C8 commit (its own approved push).
- [ ] T042 `/gl-mr` (owner-invoked) for each merge request A, B and C after the title, description and target are approved; the owner merges in GitLab; `/gl-sync` afterwards and `/gl-branch --feature 5 <name>` for the next branch
- [ ] T043 Close-out on a new branch (`/gl-branch --feature 5 close-out`): spec Status to Implemented; `local/to-do.md` (TODO-014, 019, 020, 021 and 024 to Done; follow-ups); memory notes (the rename, `python -c` for interactive commands, the data-folder variable); delete scratch files {C9}
- [ ] T044 Plan feature 006 (the remaining foundations: TODO-022, 017, 023, 031, 032 and the follow-ups)

---

## Requirement coverage

| Requirement | Tasks |
|-------------|-------|
| FR-001 to FR-007 (boundary; the fresh-process import T013 lands in C4) | T008 to T014, T031a |
| FR-008, FR-011 (usable in three situations, install) | T027, T028, T040 |
| FR-009, FR-010 (build contents, no publishing) | T024, T025, T037 |
| FR-012, FR-013 (identity, safety rule) | T015 to T017 |
| FR-014, FR-017 (`__version__`, guard, hand-written strings) | T015, T017, T023, T030, T032 |
| FR-015 (identification text) | T015, T016, T028, T030 |
| FR-016 (licence) | T023, T025, T030 |
| FR-018, FR-019 (data folder) | T019 to T021 |
| FR-020 (constitution 2.0.0 and 2.1.0) | 2.0.0 done in `cec6730`; 2.1.0 is T031a |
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

- **Merge requests**: A (C1) first; B (C1a, C2, C3, C4) after A is merged; C (C5, C6, C7, C8) after B is merged. **Phase 6**: C5 needs C3 (the name and version) and C4; rule B6 (T023) needs the project file of T025. **Phase 3**: C1a first, then C2 needs only C1.
- **Phase 7** after the API and the package are final; **Phase 8** after C7; **Phase 9** after the push.

```text
T001..T003 -> T004..T007 (MR A) -> T031a -> T008..T012, T014 -> T015..T018 -> T019..T022 incl. T013 (MR B)
T022 -> T023..T026 -> T027..T029 -> T030..T036 (MR C) -> T037..T039 -> T040 -> T041 -> T042 -> T043 -> T044
```

### Parallel opportunities

- T008 and T009; T015 and T016; T019 and T020; T023 and T024 (separate test files, before their implementation).
- T030 to T034 (five documents).

## Implementation Strategy

1. **MVP step 1**: MR A and the first half of MR B (C1, C1a, C2): the rename and the guards, so the boundary is enforced and the framework is movable.
2. **MVP step 2**: C3 to C6: the identity, the data folder, the package and the proof that both ways of use work.
3. Then C7 (documents and Run 6 cases), the owner's acceptance (C8) and the close-out (C9).
4. Each slice is planned and approved before it starts; each commit message is approved before it runs; the mutation run (T014) happens inside C2.

## Notes

- 45 tasks (T001 to T044 and T031a), 10 commit slices in three merge requests; every task lists exact paths; tests precede code in every slice.
- The rename (C1) is the riskiest step and is mechanical: the whole suite and the dry run (T002) are the safety net.
- `uv_build` must be resolvable offline for T024 and T028 (its dependency `uv-build` is in the dev group, so `uv sync` installs it); if a test cannot build offline, fail it with a clear message instead of reaching for the network.
