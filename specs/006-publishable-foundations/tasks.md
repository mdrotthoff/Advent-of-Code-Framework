---

description: "Task list for feature 006 - foundations for a publishable framework"
---

# Tasks: Foundations for a Publishable Framework

**Input**: Design documents from `/specs/006-publishable-foundations/`

**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/ (python-api.md, repair-settings.md, errors.md, call-site-guard.md, snapshot-script.md), quickstart.md

**Tests**: REQUIRED. Constitution Principle VIII overrides the template's "tests optional" default: every implementation task is preceded by its test tasks. Where a guard already passes on today's tree (the call-site guard, the tools guard), its red evidence is a mutation run, not a failing run on the real tree; where the tree really violates the rule (the signature guard, the annotation guard, the repair tests, the error-wording tests, the flaky test) the red evidence is the real failure, recorded before the code is written.

**Organization**: Documents first (Phase 0), a setup phase, then user-story phases ordered by dependency, not priority: US5 (flaky test, independent and unblocks a stable suite), US4 (error wording), US1 (positional calls: the guard, then the sweep, so that every later slice is written against the final rule), US2 (annotations), US3 (settings repair), US7 (the `tools/` script), US6 (Principle IX in the documents, inside Phase 0 because the constitution already holds it).

## Format: `[ID] [P?] [Story] Description {Cn}`

- **[P]**: Can run in parallel (different files, no dependency on an incomplete task)
- **[Story]**: US1 to US7 (user-story phases only)
- **{Cn}**: the commit that contains the task (see "Commit slices")

## Working rules (apply to every task)

- **Tests first**: write the test task(s), run them and see them fail (red), then write the code (green). A commit contains one slice's tests **and** code together, because pre-commit runs pytest. Tick a task's checkbox in the commit that completes it.
- **Test layout**: `tests/aoc_framework/<subpackage>/<module>/{unit,integration,bdd}/` for framework modules, `tests/tools/<module>/{unit,integration}/` for `tools/` (no BDD), `tests/repository/{unit,integration}/` for repository-level checks. The public-interface tests mirror each package `__init__`: `tests/aoc_framework/users/public_api/`, `tests/aoc_framework/site/package/` and the new `tests/aoc_framework/cache/public_api/` (each with `unit/` and `integration/`, no BDD; their shared helpers are fixtures in `tests/aoc_framework/conftest.py`); no new test tree is created that mirrors no source module (Principle VIII). Every test carries the mark matching its folder (`@pytest.mark.unit`, `@pytest.mark.integration`, `@pytest.mark.bdd`; async tests also `@pytest.mark.asyncio`); `tests/conftest.py` fails any test that breaks this.
- **No network, no real browser, no real prompt, no real waiting**: pytest-socket allows loopback only; clocks are controlled with time-machine; collaborators with pytest-mock.
- **Helpers across test files**: tests run with `--import-mode=importlib`, so a test module cannot import a sibling file by name. Shared helpers are conftest fixtures, or plain modules loaded by path (as `tests/aoc_framework/package/scanning.py` is). The call-site scanner (`callsites.py`) and `excluded_names.py` live in `tests/repository/unit/` and are loaded by path by `tests/repository/conftest.py`.
- **Guard-only runs**: the coverage gate (`--cov-fail-under=90`, now over `src` and `tools`) fails any partial run on its own, so every run of only some tests (a mutation run, a slice's tests) passes `--no-cov`; only the whole-suite run is judged by the gate.
- **Code rules (Principle VI, constitution 3.0.0)**: Ruff `select = ["ALL"]` (only the stated relaxation of FR-004 from C4), Pyrefly clean, full annotations, Google docstrings on every module, class and function, DRY. **New** functions and methods of `aoc_framework` never declare a bare `*` (parameters are positional-or-keyword; inside a signature that still has `*` until the sweep in C4, a new parameter sits after it and is temporarily keyword-only, and the sweep removes the marker); document the public parameter order in the docstring's Args section; **calls** to framework functions, constructors and methods name every argument, always, from the first commit. Before every commit run `uvx ruff@0.17.4 format --check .` and `ruff check .` on the **whole tree** (Ruff formats Markdown code blocks, pre-commit skips Markdown).
- **Constraints quoted from the design (use verbatim in code and tests)**: signature table `dict[str, tuple[str, ...]]`, key `module.qualname`, value the ordered parameter names without `self` or `cls` (data-model.md); guard rules C1, C2, C3 with messages `<file>:<line>: positional argument in call to <callee> (rule C1)`, `... call to constructor <callee> (rule C2)`, `... call to method <method> (rule C3)` (call-site-guard.md); `RepairAction(kind, subject)` with kind in `created`, `added`, `replaced`, `backed_up`, `RepairReport(dry_run, actions)` with property `changed`; backup file `config.json.damaged-<YYYYMMDDTHHMMSSZ>` then `-2`, `-3`, mode 0600, `O_CREAT|O_EXCL|O_NOFOLLOW`; `NotInteractiveError(operation)` and `NoDisplayError(operation)` with `error.details == {"operation": operation}` (a new public read-only property `UserError.details`) and a terminal message that contains the operation name and the words "here-document" and "pipe" (the new messages keep the fragments "interactive terminal" and "DISPLAY"); snapshot scan patterns `session=` plus 20 or more hex characters, `glpat-` plus 10 or more characters, and `(?<!sha256:)` followed by 64 or more hex characters (lock-file hashes pass); snapshot built as `<timestamp>.partial` and renamed only when the scan of the whole folder, notes included, is clean; the call-site guard rules C1 and C2 are strict and C3 is a documented name heuristic.
- Every commit message and every merge request is presented for approval before it runs (Principle IX): a task that says "commit Cn" means "present the message for approval, then commit". No branch is deleted. Nothing is pushed before its checkpoint task, and each push is approved on its own. Branches are created only by the owner's `/gl-branch`.

## Commit slices

| Tag | Commit |
|-----|--------|
| C0 | `docs: align CLAUDE.md, working agreements and README with constitution 3.0.0` (MR A0; US6, FR-005, FR-013) |
| C1 | `test: make the settings round-trip property test deterministic` (US5; MR B) |
| C2 | `fix(users): name the operation in the terminal and display errors` (US4; MR B) |
| C3 | `refactor: name every argument in calls to the framework, and guard it` (US1; MR C; the guard is red on the real tree, the calls are fixed in the same commit) |
| C4 | `refactor: accept positional arguments everywhere in the framework` (US1; MR C; includes the version bump to 0.3.0) |
| C5 | `feat: resolve annotations of the public API at run time` (US2; MR D) |
| C6 | `feat(site): add repair_settings for config.json` (US3; MR E) |
| C7 | `feat(tools): write the shutdown snapshot with a tested script` (US7; MR F; includes the `tools` settings and the guard B1 change, folded in because the settings need the script to pass pre-commit) |
| C8 | `docs: name the snapshot script in the handoff document and CLAUDE.md` (US7; MR F) |
| C9 | close-out docs on its own branch after the merges (spec Status, to-do items, memory) |

The `tasks:` commit of this file rides in MR A0 with the spec, clarification, constitution and plan commits already on the branch. Commit order is fixed by the tags.

## Merge requests

| MR | Branch | Contents |
|----|--------|----------|
| A0 | `006-000-publishable-foundations` | spec, two clarification rounds, constitution 3.0.0, plan, this task list and **C0**; documentation only, no source or test file except the text tests of C0 |
| B | `006-001-test-and-message-fixes` | **C1**, **C2** |
| C | `006-002-positional-calls` | **C3**, **C4** (mechanical; review with `git diff -w`) |
| D | `006-003-annotations` | **C5** |
| E | `006-004-settings-repair` | **C6** |
| F | `006-005-snapshot-tool` | **C7**, **C8** |
| G | `006-006-close-out` | **C9** |

After each merge: `/gl-sync`, then `/gl-branch --feature 6 <name>` for the next branch (the naming rule gives `006-001` to `006-006`). Each MR passes the gates alone.

---

## Phase 0: Documents (MR A0) {C0}

**Goal**: the documents agree with constitution 3.0.0 (FR-005, FR-013); US6 is complete here because the constitution already holds Principle IX.

- [ ] T001 [US6] Write text tests in `tests/repository/unit/test_documents.py` (stale and required phrases built by concatenation so the test file does not contain the literal stale text): `CLAUDE.md` no longer instructs to "declare keyword-only parameters" and says that the project's code calls by keyword and that framework parameters are positional-or-keyword; `CLAUDE.md` and `docs/working-agreements.md` name Principle IX; every kept contract of features 001 to 005 that says "keyword-only" (the files that `grep -rl keyword-only specs/00*/contracts` finds today: `specs/001-multi-user-support/contracts/python-api.md`, `specs/002-page-caching/contracts/python-api.md`, `specs/003-site-interaction/contracts/python-api.md`, `specs/004-account-identity/contracts/python-api.md`, `specs/005-installable-framework/contracts/errors.md`; the test finds them by scanning, not from a fixed list) carry the line "Superseded for the framework's own signatures by feature 006" near the top. Run them and record that they fail. {C0}
- [ ] T002 [US6] Edit `CLAUDE.md`: the "Plan first, then approve" bullet names Principle IX; the Code rule "Pass parameters as keyword arguments whenever possible; declare keyword-only parameters (`*`) in new functions" becomes the 3.0.0 rule (the project's own code and tests call framework functions by keyword, every argument named; framework parameters are to be positional-or-keyword, no bare `*`; a guard test enforces it), worded as the rule the code must follow, not as a statement that the sweep has happened (it lands in C4); do **not** mention `tools/` yet (C8). {C0}
- [ ] T003 [P] [US6] Edit `docs/working-agreements.md`: section "1. Plan first, then approve" says it is Principle IX of the constitution and that approval of a plan does not carry over to a commit, a push or a merge request. {C0}
- [ ] T004 [P] [US1] Edit `README.md`: where it shows or describes calling the framework, say that the project's own code calls by keyword (add no statement that functions accept positional arguments yet: that sentence is added in the sweep commit, T030; add nothing about `repair_settings` or `tools/` yet). {C0}
- [ ] T005 [P] [US1] Add the one-line note "Superseded for the framework's own signatures by feature 006: parameters are positional-or-keyword; this text is kept as history." near the top of every contract that T001's scan finds (five today; their text stays otherwise unchanged). {C0}
- [ ] T006 Whole-tree `uvx ruff@0.17.4 format --check .` and `ruff check .`, `uv run pytest` green (T001 now passes); amend nothing else; present the C0 commit message for approval and commit (MR A0 also carries the commits already on the branch: the spec, the two clarification rounds, the constitution, the plan, this task list and its fixes). **MR A0 checkpoint**: after approval push `006-000-publishable-foundations`, check the pipeline, the owner runs `/gl-mr` and merges; then `/gl-sync` and `/gl-branch --feature 6 test-and-message-fixes` {C0}

**Checkpoint**: the documents state the 3.0.0 rules; no code changed.

---

## Phase 1: Setup (no commit)

- [ ] T007 Record the baseline on the new branch: `git status` clean, `uv run pytest` (record the real test count and branch coverage), `uvx ruff@0.17.4 format --check .`, `ruff check .`, `pyrefly check` all green; note the numbers; also count the public functions, methods and constructors per package (`aoc_framework.users`, `.site`, `.cache`, through `__all__`) and record the three numbers (they size T023 and T024).
- [ ] T008 Write the scratch tools in the session scratchpad (not committed): (a) the sweep script of research R-01 (`ast` finds each parameter list with a bare `*`, removes the `*,` token pair from the text, removes `kw_only=True`, with a dry-run listing and a stop on `f(*, a=1, b)`; a scan on 2026-11-27 found no such case in 201 definitions, so the stop is a safeguard); (b) the load driver for the flaky test (the loop and the CPU burner of the quickstart); (c) the mutation driver for the guards (copies the repository with `git ls-files` plus the new files only, never `aoc-data/`, `local/`, `.env*` or `.git`, plants the cases of `contracts/call-site-guard.md`, runs `REPOSITORY_ROOT=<copy> uv run pytest --no-cov tests/repository`).

**Checkpoint**: baseline recorded; the scratch tools exist.

---

## Phase 2: User Story 5 - A property test that failed once is deterministic (Priority: P5) {C1}

**Goal**: `test_any_valid_number_round_trips` passes in every run (FR-012, SC-006).

**Independent Test**: 100 consecutive parallel runs under load pass.

- [ ] T009 [US5] Reproduce first: with the load driver (T008b) run `tests/aoc_framework/site/settings/unit/test_settings_set.py::test_any_valid_number_round_trips` repeatedly with `-n 4 -p no:randomly --no-cov` while a CPU burner runs per core, up to 100 runs; record the failure text and which Hypothesis health check or deadline fired. If it does not fail in 100 runs, raise the load (more workers, more burners) and record what was tried; the red evidence is the recorded failure. {C1}
- [ ] T010 [US5] Fix the cause on the test side only in `tests/aoc_framework/site/settings/unit/test_settings_set.py` (expected: `deadline=None` in `hyp_settings`, the example count stays 40; if the reproduction shows another cause, for example the settings cache shared between examples, reset it per example with an explicit call); write the cause in the test's docstring; no change under `src/`. {C1}
- [ ] T011 [US5] Repeat the load loop: 100 consecutive clean runs; whole gates; present the C1 commit message (stating the cause and the 100-run result) for approval and commit {C1}

**Checkpoint**: the suite no longer fails at random on this test.

---

## Phase 3: User Story 4 - The terminal and display error messages name the operation (Priority: P4) {C2}

**Goal**: each error names `sign_in`, `enter_token` or `refresh_token`, with the here-document and pipe sentence for the terminal case; the conditions that raise them do not change (FR-011, SC-005).

**Independent Test**: provoke each error from each operation and read the message.

- [ ] T012 [P] [US4] Write unit tests in `tests/aoc_framework/users/errors/unit/test_operation_errors.py`: for each of `sign_in`, `enter_token`, `refresh_token` the message of `NotInteractiveError(operation=...)` contains the operation name, "here-document" and "pipe", and `NoDisplayError(operation=...)` contains the operation name; `error.details == {"operation": operation}` through the new public read-only property `UserError.details` (a copy; `_details` and `__reduce__` stay); both rebuild from pickling; the class names and the base `UserError` are unchanged. {C2}
- [ ] T013 [P] [US4] Write unit tests in `tests/aoc_framework/users/acquire/unit/test_operation_names.py` and `tests/aoc_framework/users/manual/unit/test_operation_name.py`: with `sys.stdin` not a terminal each of the three public operations raises `NotInteractiveError` whose message names that operation, checked first; with a terminal and no `DISPLAY` or `WAYLAND_DISPLAY`, `sign_in` and `refresh_token` raise `NoDisplayError` naming their own operation and `enter_token` raises neither; the existing tests that pin when the errors are raised stay and still pass. `operation` is a required parameter, so update in this slice every existing test that builds the errors without it, passing the operation by keyword: `tests/aoc_framework/users/conftest.py` (lines 95-96 build `errors.NotInteractiveError` and `errors.NoDisplayError` from `{}`; no test calls `require_terminal()` or `_require_display()` directly, the tests in `acquire/unit/test_preconditions.py` and `test_sign_in.py` and `manual/unit/test_enter_token.py` go through the public operations and must still pass), and any other hit of `grep -rn "NotInteractiveError\|NoDisplayError\|require_terminal\|_require_display" tests`; the new messages keep the fragments "interactive terminal" and "DISPLAY" that those tests match. {C2}
- [ ] T014 [P] [US4] Update the BDD feature and steps of the acquire and manual modules (`tests/aoc_framework/users/acquire/bdd/`, `tests/aoc_framework/users/manual/bdd/`) with scenarios for US4 acceptance 1 and 2 (the message names the operation; a here-document or pipe is mentioned). {C2}
- [ ] T015 [US4] Run T012 to T014 first and record why they fail; then implement per `contracts/errors.md` and `contracts/python-api.md`: `NotInteractiveError(operation: str)` and `NoDisplayError(operation: str)` in `src/aoc_framework/users/errors.py` (message texts fixed here, `details={"operation": operation}`) and a public read-only property `UserError.details` returning a copy of the stored dictionary, `require_terminal(operation: str)`, `_require_display(operation: str)` and `_preconditions(operation: str)` in `src/aoc_framework/users/acquire.py`; `sign_in` and `refresh_token` pass their own names to `_preconditions` and `enter_token` passes its own to `require_terminal` (`src/aoc_framework/users/manual.py`); `collect_session` does not change (it never checks the terminal or display); docstrings (Raises sections) updated; no condition changes. {C2}
- [ ] T016 [US4] Gates, then present the C2 commit message for approval and commit. **MR B checkpoint**: after approval push `006-001-test-and-message-fixes`, check the pipeline; the owner runs `/gl-mr` and merges; then `/gl-sync` and `/gl-branch --feature 6 positional-calls` {C2}

**Checkpoint**: the error messages name the operation.

---

## Phase 4: User Story 1 - Positional calls work everywhere, and the project still calls by keyword (Priority: P1) {C3, C4}

**Goal**: no keyword-only parameter anywhere in the framework; the repository calls by keyword, guarded (FR-001 to FR-005, FR-017, SC-001, SC-002).

**Independent Test**: sample calls give equal results positionally and by keyword; a planted positional call in a copy makes the guard fail naming file and line.

### The call-site guard {C3}

- [ ] T017 [P] [US1] Write unit tests in `tests/repository/unit/test_call_sites.py` for the scanner on temporary trees through `scan_calls(*, root) -> list[Violation]` (a parametrised table): C1 imported function by name, by `import ... as`, as `module.name` of an imported framework module, and as a same-module call inside a framework file; C2 constructor of a class; C3 method call with a framework method name (a documented name heuristic); a `*args` call; keyword calls pass; a call to an excluded name with a positional argument passes; a dunder method and `super().__init__("text", details={})` are not flagged; a lambda and a nested `def` are covered by the keyword-only scan (T022); calls to the standard library and aocd are not flagged; messages exactly as in `contracts/call-site-guard.md`; `EXCLUDED_NAMES` has no entry without a reason and no stale entry (a name the framework does not define). {C3}
- [ ] T018 [US1] Create `tests/repository/unit/excluded_names.py` (typed tuple of `(name, reason)`; the list is derived by running the guard on the real tree and keeping only the names that cause false hits on non-framework calls, each with a reason and each a method the framework really defines, because a stale-entry test fails otherwise; a scan found 485 hits with the first hand-picked candidates, from names such as `parse`, `write_text`, `register`, `replace`, `get_cookie`, `filter` and `from_record`, and four candidates (`close`, `open`, `reset`, `update`) are not framework methods; an excluded name also exempts same-named framework methods, a limitation the contract states) and `tests/repository/unit/callsites.py` (plain module with `scan_calls`, `Violation`, the collection of `FUNCTIONS`, `CLASSES`, `METHODS` from `src/aoc_framework` by `ast`); load both by path in `tests/repository/conftest.py`; the scan reads `REPOSITORY_ROOT` (default the repository). {C3}
- [ ] T019 [US1] Write the real-tree test in `tests/repository/unit/test_call_sites.py`: `scan_calls` over `src/`, `tests/` and `tools/` (skipped when absent) reports nothing, with a minimum number of scanned files and a minimum number of collected names. Run it first and record that it is red on the real tree (a scan found 60 positional calls to framework names in 18 files today, because many functions already take positional parameters); T019a fixes them, and `EXCLUDED_NAMES` is pruned to the names that are needed. {C3}
- [ ] T019a [US1] Fix every finding of T019 by naming the arguments (about 60 calls in 18 files: `PrivatePath(x)` 15 times through a new keyword factory function `private_path(path)` in `src/aoc_framework/private_files.py`, called `private_path(path=...)` because `PrivatePath` derives from `pathlib.Path` and cannot take keywords; `account_of` 12, `is_verified` 7, `is_valid_seconds` 7, `Refuse` 4, `SubmitResult` 3, `BrowserGoneError` 2, `IdentifiedHeaders`, `CacheError` and a few private helpers; the enum lookup `SubmitKind(reply)` becomes `SubmitKind(value=reply)`); no behaviour changes; run the affected tests after each file group; the real-tree test of T019 is then green. {C3}
- [ ] T020 [US1] Run the mutation driver (T008c) with `--no-cov`: a planted positional call of each kind (C1 name, C1 `module.name`, C2, C3) in `src/aoc`, `src/utils`, `src/aoc_framework`, `tests` and `tools`, and a `*args` call, each fails with the matching rule, and each excluded name does not; draft the C3 commit message with the real counts (the findings fixed in T019a, for example "9/9 planted cases caught, N excluded names pass") and a sentence that C3 is a name heuristic while C1 and C2 are strict. {C3}
- [ ] T021 [US1] Gates, then present the C3 commit message for approval and commit {C3}

### The sweep {C4}

- [ ] T022 [P] [US1] Write unit tests in `tests/repository/unit/test_no_keyword_only.py` (beside the call-site guard; scans by `ast`, honours `REPOSITORY_ROOT`): a source scan of `src/aoc_framework` finds no bare `*` in any `def`, lambda or nested `def` and no `kw_only=True` in any dataclass (message `<file>:<line>: keyword-only marker (FR-001)`), with a minimum number of scanned files. The run-time check (no exported public function, method or constructor has a `KEYWORD_ONLY` parameter) is part of each package's pin test (T023). {C4}
- [ ] T023 [US1] Add the shared introspection fixtures to `tests/aoc_framework/conftest.py` (collect a package's public surface through `__all__`: functions, methods of public classes, dataclass and NamedTuple constructors) and, per package, `unit/test_signature_order.py` (research R-02) in `tests/aoc_framework/site/package/` and the new `tests/aoc_framework/cache/public_api/` (no new conftest is needed for `cache/public_api`: it inherits `tests/aoc_framework/conftest.py` and `tests/aoc_framework/cache/conftest.py`); each holds its table as a module-level constant `EXPECTED_SIGNATURES` inside the test file (a sibling module cannot be imported under `--import-mode=importlib`). For `users`, do not add a parallel table: generalise the existing `EXPECTED_PARAMETERS` and `tests/aoc_framework/users/public_api/unit/test_public_api.py`, which already pins the ordered parameter names of every public function, so that it also covers methods and constructors and checks the run-time kinds; T023 owns this file's generalisation, T026 only rewrites its keyword-only assertion. Two parts: (1) the table check: generate each table from today's signatures with a scratch script (ordered parameter names, valid before and after the sweep, so this part passes on arrival and its proof is the mutation run in T030): every public name of that package matches its table, and a missing entry, a stale entry, a reorder and a rename fail naming the key; (2) the run-time kind check: no parameter is `KEYWORD_ONLY`, red on the real tree until the sweep; plus the docstring check: the Args section of each public function (and the Attributes section of each public dataclass) lists the parameters or fields in signature order. {C4}
- [ ] T024 [US1] (after T023, which adds the shared fixtures it uses) Write, per package, `integration/test_positional_equals_keyword.py` in the same three folders (the recipes are a module-level constant `RECIPES` inside each test file; split into two tasks if one package has more than about 40 recipes, using the counts from T007): a recipe per public function (a callable that builds fakes and returns `(args, kwargs)` in table order, using the function's injectable parameters such as the fake owner lookup, the fake driver and the fake sleeper, so no recipe needs the network or a browser), each function called once by keyword and once positionally with equal results, and a test that every public function has a recipe and every recipe a function. {C4}
- [ ] T025 [P] [US1] Extend `tests/repository/unit/test_project_file.py`: `[tool.ruff.lint.per-file-ignores]` has `"src/aoc_framework/**"` with exactly `PLR0917`, `FBT001`, `FBT002` and a reason comment, no other folder gains those rules, and the ignore list of `[tool.ruff.lint]` is unchanged (FR-004). {C4}
- [ ] T026 [US1] First rewrite the existing tests that assert the old rule so that they assert the new one (they fail on the real tree, together with T022 and T024): `tests/aoc_framework/users/manual/unit/test_enter_token.py` (`test_no_parameter_can_carry_a_token`: keep the check that the names are `["prompt", "owner_of"]`, drop the `KEYWORD_ONLY` line); `tests/aoc_framework/users/models/unit/test_aoc_user.py` (`year` and `day` of `AocUser.puzzle` become `POSITIONAL_OR_KEYWORD`); `tests/aoc_framework/users/errors/unit/test_errors.py` (`test_every_error_takes_keyword_only_arguments` becomes `test_every_error_accepts_keyword_and_positional_arguments`: no `KEYWORD_ONLY` kind, and each error builds both from its keyword arguments and from the same values in signature order); `tests/aoc_framework/users/public_api/unit/test_public_api.py` (`test_every_public_function_takes_only_keyword_parameters` becomes "takes only positional-or-keyword parameters", the ordered names check stays; see T023); `tests/aoc_framework/cache/layout/unit/test_layout.py` (`test_the_parameters_are_keyword_only` becomes `test_the_parameters_accept_positional_arguments`: `CacheLayout(ROOT, "1")` equals the keyword construction). Then run T022 to T025 and record why they fail (the real tree has 201 definitions with keyword-only parameters and 2 `kw_only=True`; record the exact counts from the guard; T022, the run-time kind check of T023 and T024 fail on the real tree, while the table check of T023 passes on arrival because its table is generated from today's signatures, so its red evidence is the mutation run of T030). {C4}
- [ ] T027 [US1] Run the sweep script (T008a) as a dry run, review the list, fix by hand the order of any `f(*, a=1, b)` parameter list it stops at (none was found on 2026-11-27; list any in the commit message), then apply it to `src/aoc_framework` (functions, methods, error classes, `PuzzlePaths`, `CacheLayout`); `uvx ruff@0.17.4 format .`; check that `CachedPuzzle` overrides still match aocd's own signatures; docstring Args sections follow signature order. {C4}
- [ ] T028 [US1] Add the `per-file-ignores` entry of T025 to `pyproject.toml` with one comment giving the reason (the call-site guard forces keyword calls inside the project; Ruff's `max-positional-args` is global); run `ruff check .`; if any rule other than `PLR0917`, `FBT001` and `FBT002` now fires, stop and ask the owner before widening anything. {C4}
- [ ] T029 [US1] Bump the version to `0.3.0` in `src/aoc_framework/_about.py` and `pyproject.toml` together, run `uv lock`; guard V1 and the build contents tests stay green. {C4}
- [ ] T030 [US1] Rerun the mutation driver on the swept tree (a planted `*` in a signature and a planted `kw_only=True` fail T022; four pin-table cases, reordered parameters, a renamed parameter, a public function missing from its table and a stale table entry, each fail T023 naming the key; the C3 cases still fail the call-site guard); re-run `grep -rn "KEYWORD_ONLY\|kwonlyargs\|keyword-only\|keyword_only\|kw_only" tests` and rewrite any further hit; add to `README.md` the sentence that framework functions accept positional arguments in the documented order (the project's own code still calls by keyword) and to `CLAUDE.md` that the sweep is done; gates (`uv sync --locked`, whole suite, coverage at least 90%); present the C4 commit message (counts of removed markers, the hand-fixed orders, the mutation result) for approval and commit. **MR C checkpoint**: after approval push `006-002-positional-calls`, check the pipeline; the owner runs `/gl-mr` and merges; then `/gl-sync` and `/gl-branch --feature 6 annotations` {C4}

**Checkpoint**: positional calls work everywhere (MVP); the project still calls by keyword, guarded.

---

## Phase 5: User Story 2 - Annotations of public functions resolve at run time (Priority: P2) {C5}

**Goal**: `inspect.signature` and `typing.get_type_hints` work on every public function, method and class of the three packages (FR-006, SC-003).

**Independent Test**: the guard test passes on the whole public API.

- [ ] T031 [US2] Write `integration/test_annotations_resolve.py` in `tests/aoc_framework/users/public_api/`, `tests/aoc_framework/site/package/` and `tests/aoc_framework/cache/public_api/` (using the shared fixtures of T023): for every public name of that package (through `__all__`, including the methods of public classes and the fields of dataclasses) call `inspect.signature` and `typing.get_type_hints` (only on functions and classes whose module starts with `aoc_framework`, so an aocd base class of `CachedPuzzle` is not walked), failing with a message that names the function and the unresolved name; also a source test that every `# noqa: TC00x` on a run-time import in `src/aoc_framework` carries a reason on the same line. Run it and record the failing names (red). {C5}
- [ ] T032 [US2] Research step (record the result in `research.md` R-05 as a short "Observed" paragraph): which `TC` codes Ruff reports for a plain import used only in annotations and for a `lazy from` import; which modules import names under `TYPE_CHECKING` that a public annotation needs (of the 24); the cycle risks. No wider lint relaxation. {C5}
- [ ] T033 [US2] Move the needed imports out of `if TYPE_CHECKING` in `src/aoc_framework/` (representative modules: `users/models.py`, `users/registry.py`, `site/settings.py`, `cache/puzzle.py`, `cache/layout.py`), one line per import with `# noqa: TC00x  # reason`, using `lazy from x import Y` where an import cycle or import cost is the reason (`site/policy.py` keeps its `SiteSettings` import deferred this way, because the gateway design forbids a plain import there); names used only by private code stay under `TYPE_CHECKING`; `import aoc_framework.site` stays free of aocd (the existing fresh-process tests stay green, and one new fresh-process test shows `typing.get_type_hints` on the policy functions works and still avoids aocd); then switch the helpers that read signatures with `annotationlib.Format.FORWARDREF` (`signature_of` in `tests/aoc_framework/users/public_api/unit/test_public_api.py`, the helper in `tests/aoc_framework/users/manual/unit/test_enter_token.py`) to the default annotation format, so they would show a regression. {C5}
- [ ] T034 [US2] Run the boundary guards of feature 005 (`tests/aoc_framework/package`, `tests/repository`) and the call-site guard: all green; gates; present the C5 commit message (listing the failing names before and the codes used) for approval and commit. **MR D checkpoint**: push `006-003-annotations`, check the pipeline; the owner runs `/gl-mr` and merges; then `/gl-sync` and `/gl-branch --feature 6 settings-repair` {C5}

**Checkpoint**: the public API can be inspected without error.

---

## Phase 6: User Story 3 - The owner can repair the settings file on demand (Priority: P3) {C6}

**Goal**: `repair_settings(dry_run=False)` repairs `config.json` in the four states, keeping every backup, reporting names only (FR-007 to FR-010, SC-004).

**Independent Test**: for each starting state run the dry run, the repair and the repair again.

- [ ] T035 [P] [US3] Write unit tests in `tests/aoc_framework/site/repair/unit/test_repair_states.py`: missing (`created`), empty, non-UTF-8 bytes, a JSON array, invalid JSON (each `backed_up` then `replaced`), incomplete (`added` per missing key), unusable values (negative, boolean, NaN, a bad address; `replaced` per key), good (no actions, `changed` false), unknown keys and valid values kept, idempotence (second run returns no actions), a file that cannot be read for another reason (a directory) propagates the `OSError` and changes nothing; an unusable value in an otherwise good file is replaced without a backup (backups only for a damaged whole file). {C6}
- [ ] T036 [P] [US3] Write unit tests in `tests/aoc_framework/site/repair/unit/test_repair_report.py`: a dry run takes no lock, writes nothing, creates no backup, no lock file and no folder (also on a missing data folder), does not reload, and still reports on a folder it cannot lock (its report is advisory); the report, its `repr` and `str`, every log line (`caplog`) and the text of every exception the repair raises contain no settings value (use distinctive made-up values) and no token-like text (SC-004); the backup name is `config.json.damaged-<YYYYMMDDTHHMMSSZ>` under time-machine, `-2` and `-3` when the name exists, and an existing backup is never overwritten; the backup holds the exact bytes of the damaged file. {C6}
- [ ] T037 [P] [US3] Write integration tests in `tests/aoc_framework/site/repair/integration/test_repair_files.py`: modes 0600 for files and 0700 for the folder; two repairs started together (threads or processes) leave one complete file and every backup; a failure while writing leaves the old file; the settings of the running process are reloaded after a repair (`current_settings()` shows the repaired values) and not after a dry run; a missing data folder is created owner-only; `DataFolderNotFoundError` propagates when no folder can be chosen; a folder chosen by `AOC_FRAMEWORK_DATA_DIR` or `configure_aocd(data_dir=...)` that holds a damaged `config.json` (empty, a JSON array, binary) is repaired (repair mode skips only the "config.json is a JSON object" check), while a setter on the same folder raises `DataFolderRejectedError` whose fix sentence names `repair_settings`. {C6}
- [ ] T038 [P] [US3] Write the BDD feature and steps in `tests/aoc_framework/site/repair/bdd/` for the seven acceptance scenarios of US3 (created, keys added, unusable value replaced, damaged file backed up, dry run, never automatic, two repairs at once). {C6}
- [ ] T039 [P] [US3] Write `tests/aoc_framework/site/repair/unit/test_never_automatic.py`: a source scan finds no call to `repair_settings` in `src/aoc_framework` outside `site/repair.py`; reading the settings (`current_settings`, `wait_limit_for`, `reload_settings`) and each setter on a damaged file leaves the file byte-for-byte unchanged (setters still raise `SettingsFileDamagedError`); the message of `SettingsFileDamagedError` names `repair_settings` and says a backup is kept (`contracts/errors.md`). {C6}
- [ ] T040 [US3] Run T035 to T039 first and record why they fail; then implement `src/aoc_framework/site/repair.py` per `contracts/repair-settings.md` and research R-06 (`repair_settings(dry_run: bool = False) -> RepairReport`, `RepairReport`, `RepairAction`), importing the shared pieces from where they live (`exclusive_lock` and `LockSettings` in `users/store_core.py`, `write_private_atomic` in `private_files.py`, `DEFAULT_CONTACT_EMAIL` and `is_valid_contact` in `site/identity.py`) and promoting only the private names it needs from `site/settings.py` (`_defaults_text`, `_pick_number`, `_pick_contact`, `LOCK_SETTINGS`) to shared module-level names instead of copying them; resolve the data folder in repair mode through a keyword `repairing` (positional-or-keyword, default false) on the folder resolution of `users/paths.py` that skips only the "config.json is a JSON object" check, used only by `repair.py`, and add "If config.json is damaged, run repair_settings." to the fix sentence of row 7 of the `DataFolderRejectedError` table; a dry run reads without the lock and creates nothing; reload the settings after the lock is released; also keep `tests/aoc_framework/site/package/unit/test_lazy_exports.py` green (add the three names to its export table); export the three names lazily in `src/aoc_framework/site/__init__.py` (table and `__all__`); change the message of `SettingsFileDamagedError` in `src/aoc_framework/site/errors.py`; add the three names to `EXPECTED_SIGNATURES` in `tests/aoc_framework/site/package/unit/test_signature_order.py` and a recipe to the positional-equals-keyword test of the site package; the boundary guards stay green (no new reference outside the tree). {C6}
- [ ] T041 [P] [US3] Mention `repair_settings` in `README.md` and the settings line of `CLAUDE.md` (explicit, owner-invoked, dry run, backups kept by hand-removal) and add a text test for it in `tests/repository/unit/test_documents.py`. {C6}
- [ ] T042 [US3] Gates, then present the C6 commit message for approval and commit. **MR E checkpoint**: push `006-004-settings-repair`, check the pipeline; the owner runs `/gl-mr` and merges; then `/gl-sync` and `/gl-branch --feature 6 snapshot-tool` {C6}

**Checkpoint**: the owner can repair the settings file on demand.

---

## Phase 7: User Story 7 - The shutdown snapshot is produced by a tested script (Priority: P7) {C7, C8}

**Goal**: `tools/session_snapshot.py` writes the snapshot of `docs/session-handoff.md`, safely and tested (FR-013a, FR-014, FR-015, SC-008, SC-009).

**Independent Test**: run the script in a temporary repository and compare the folder with the document; plant a token-like string and see it stop.

### Script, settings and guards {C7}

- [ ] T043 [P] [US7] Write unit tests in `tests/tools/session_snapshot/unit/test_session_snapshot.py`: the three scan patterns (each matches its case; a 40-character commit hash does not match; a `sha256:`-prefixed 64-character hash, as in a `uv.lock` diff, does not match while a bare 64-character hex string does), the timestamp and folder naming (built from the parsed `--now`), the notes parser (`## decisions`, `## todo`, `## gitlab`; a missing section becomes "not supplied"), file modes (outputs created with `os.open` and 0600), the argument parser and exit codes (0, 1, 2), the report never contains the matching text, the input refusals (a path resolving under `aoc-data/`, `.config/glab-cli`, `.env*` or a `.jsonl` file; a symlink; a file over 1 MiB), and the git helper (`git -C <repo> -c core.fsmonitor=false --no-pager`, `--no-ext-diff --no-textconv`, `GIT_*` removed from the environment). {C7}
- [ ] T044 [P] [US7] Write integration tests in `tests/tools/session_snapshot/integration/test_snapshot_run.py` in a temporary git repository with fake plan and memory folders (`--claude-dir`), a notes file, a fixed `--now`, and a fake `HOME` holding a fake `aoc-data/` and glab folder with token-like text: the written layout equals the table of `docs/session-handoff.md` (`RESTORE.md`, `expiring.md`, `git/`, `plan/`, `memory/`, `decisions.md`, `todo.md`, `gitlab.md`, `LATEST`), modes 0700 and 0600, `LATEST` names the new folder; a planted token-like string in a file to be copied stops the run with a non-zero status, names the file and the pattern, and leaves no `<timestamp>` folder and no `.partial` folder; a token-like string in the notes file stops the run the same way (the notes are scanned before any copy and the whole folder is scanned again); a `uv.lock` diff among the staged changes does not stop the run; an existing `<timestamp>` folder is not overwritten and a stale `.partial` folder is refused; a symlinked untracked file is not followed; an out-root inside the repository is not copied into the next snapshot; the fake data and glab folders are neither read nor copied (nothing token-like in the output); an unreadable input stops the run naming the file; the repository is unchanged (`git status` equal before and after); the tests call `main()` in-process (so coverage counts it), and one test runs the script as a subprocess for the exit status. {C7}
- [ ] T045 [P] [US7] Write `tests/repository/unit/test_tooling_settings.py`: `pyproject.toml` has `tools` in Ruff `src`, in pytest `pythonpath` (as `"."`), in coverage `source`, in the pytest `addopts` (`--cov=src --cov=tools`: `--cov=src` alone overrides the coverage `source`, so `tools/` would not be measured), in Pyrefly `project-includes` and `search-path`, and `tools/**` in the build's `source-exclude`; `tools/__init__.py` exists and `tools.__file__` lies inside the repository root, so a stray installed `tools` package cannot shadow it; `pyproject.toml` has no `tools/**` entry in `per-file-ignores` (FR-004: the ignore list does not grow); the framework imports nothing from `tools` (extend `tests/aoc_framework/package/unit/test_boundary_scanner.py` and `scanning.py` rule B1 with `tools` and add a planted `import tools.x` case); `tests/repository/integration/test_build_contents.py` shows no `tools` in the wheel or the sdist. {C7}
- [ ] T046 [US7] Run T043 to T045 first and record why they fail; then create `tools/session_snapshot.py` per `contracts/snapshot-script.md` and research R-09 (standard library only; typed; documented; functions called by keyword; `mkdir` the `<timestamp>.partial` folder and fail if it exists, remove it on any exception, scan the notes before any copy and the whole folder before the rename, rename, replace `LATEST` atomically; copy only regular non-symlink files of at most 1 MiB, outputs created with `os.open(..., 0o600)`; calls only `git`, through one `_git()` helper with a single justified `# noqa: S603, S607` line and a scrubbed environment; output with `sys.stdout.write` so no `T201` is needed; no path to `aoc-data/`, the glab configuration, `.env*` or transcripts), create an `tools/__init__.py` (module docstring only, which avoids `INP001`) and the mirror folder `tests/tools/` as needed, and update `pyproject.toml` (Ruff `src`, pytest `pythonpath = ["src", "."]` so the module is `tools.session_snapshot` as rule B1 expects, coverage `source`, the pytest `addopts` from `--cov=src` to `--cov=src --cov=tools`, Pyrefly, `source-exclude`) and rule B1. {C7}
- [ ] T047 [US7] Run the script for real into a scratch `--out-root` (not under `local/session-state`) with a real notes file written to the scratchpad; the three-pattern `grep -rEl` of `docs/session-handoff.md` over the output prints nothing; the folder equals the document's layout; then run the mutation cases (a token-like string planted in a copy of a plan file stops the run; a planted `import tools` in a copy of a framework module fails B1) and record the counts. {C7}
- [ ] T048 [US7] Gates (coverage at least 90% over `src` and `tools`; the coverage report must list `tools/session_snapshot.py`); confirm the pre-commit scope (FR-015): stage a throwaway file under `tools/`, run `pre-commit run --files <it>` and see ruff check, ruff format and pyrefly pick it up, then unstage and delete it; then present the C7 commit message for approval (saying that `.pre-commit-config.yaml` and `.gitlab-ci.yml` needed no change) and commit {C7}

### Documents {C8}

- [ ] T049 [P] [US7] Write text tests in `tests/repository/unit/test_documents.py`: `docs/session-handoff.md` names `tools/session_snapshot.py`, says how to run it (`uv run python tools/session_snapshot.py`), which three files the assistant supplies through `--notes`, and that the secret scan is done by the script; `CLAUDE.md` names the `tools/` folder in its layout and the script in the shutdown bullet. Run them and record that they fail. {C8}
- [ ] T050 [P] [US7] Edit `docs/session-handoff.md`: name the script, its place and how to run it; the steps at shutdown say the assistant writes the notes file and runs the script instead of writing the folder by hand; the manual scan command stays as the check with the third pattern changed to `(?<!sha256:)[0-9a-fA-F]{64,}` (lock-file hashes are not tokens) and says the script runs it; the layout and the expiring table stay. {C8}
- [ ] T051 [P] [US7] Edit `CLAUDE.md` (Layout: `tools/` and `tests/tools/`; Tooling: Ruff, Pyrefly and coverage include `tools`; the shutdown bullet points to the script) and `README.md` (one line on `tools/`). {C8}
- [ ] T052 [US7] Whole-tree `uvx ruff@0.17.4 format --check .` and `ruff check .`, gates, then present the C8 commit message for approval and commit. **MR F checkpoint**: push `006-005-snapshot-tool`, check the pipeline; the owner runs `/gl-mr` and merges; then `/gl-sync` and `/gl-branch --feature 6 close-out` {C8}

**Checkpoint**: the shutdown snapshot is a tested script.

---

## Phase 8: Polish (no commit)

- [ ] T053 Run a fresh `uv sync --locked`, then the full gates: `uv run pytest` (coverage at least 90% over `src` and `tools`; record the number), `uvx ruff@0.17.4 format --check .`, `ruff check .`, `pyrefly check`; the token-like scans of feature 005's quickstart over the working tree print nothing.
- [ ] T054 Run `uv build` and inspect the wheel and the sdist: version 0.3.0, `aoc_framework` only, no `tools`; run the call-site guard, the signature guard and the annotation guard once more together; the optional owner checks of the quickstart (a real `repair_settings(dry_run=True)` on the real data folder, a real shutdown with the script) are offered, not required, and any result is recorded only from the owner's report.

---

## Phase 9: Close-out {C9}

- [ ] T055 Close-out on the branch `006-006-close-out` (created by the owner's `/gl-branch --feature 6 close-out`): `specs/006-publishable-foundations/spec.md` Status to Implemented; `local/to-do.md` (TODO-017, 022, 023, 031, 032, the plan-first principle and the snapshot script to Done; new follow-ups: publication is feature 007, the runner 008, progress 009; Run 6 of feature 005 still deferred); the memory notes (feature 006 done, the keyword rule, the call-site guard, `repair_settings`, the snapshot script); delete the scratch files and the two `/tmp/to-do.backup*.md` files when the owner says so; refresh the shutdown snapshot with the script; present the C9 commit message for approval and commit; the owner runs `/gl-mr` and merges {C9}
- [ ] T056 Plan feature 007 (publication: the history audit and the remote), when the owner asks.

---

## Requirement coverage

| Requirement | Tasks |
|-------------|-------|
| FR-001 (no keyword-only parameter, data classes included) | T022, T026, T027 |
| FR-002 (documented, pinned, tested order) | T023, T024, T027 |
| FR-003 (call-site guard, clarified rules C1 to C3; C3 a documented name heuristic) | T017 to T021 incl. T019a, T030 |
| FR-004 (Ruff relaxation, one folder, one reason) | T025, T028 |
| FR-005 (constitution rule; earlier contracts marked superseded) | constitution 3.0.0 (`df7dd14`); T001, T005 |
| FR-006 (annotations at run time, justified exceptions, guard) | T031 to T034 |
| FR-007 to FR-010 (repair, report, safety, never automatic) | T035 to T040 |
| FR-011 (error wording) | T012 to T015 |
| FR-012 (flaky test) | T009 to T011 |
| FR-013 (Principle IX named in the documents) | constitution 3.0.0; T001 to T003 |
| FR-013a (tooling rule in the constitution) | constitution 3.0.0 (done); T045, T046 enforce it |
| FR-014 (snapshot script) | T043 to T052 |
| FR-015 (rules that stay; `tools` in the settings) | every gate task; T045, T046, T053 |
| FR-016 (boundary guards stay green) | T034, T040, T045, T053 |
| FR-017 (unchanged layouts and rules; version bump) | T029, T030, T053, T054 |
| SC-001 | T022 to T024 |
| SC-002 | T017 to T021 incl. T019a, T030 |
| SC-003 | T031 to T034 |
| SC-004 | T035 to T040 |
| SC-005 | T012 to T015 |
| SC-006 | T009 to T011 |
| SC-007 | T001 to T003 |
| SC-008 | T043 to T048 |
| SC-009 | T048, T053 |

---

## Dependencies & Execution Order

- **Merge requests**: A0 first; B after A0 is merged; C after B; D after C; E after D; F after E; G last. C3 (the guard) precedes C4 (the sweep) so that the sweep is checked from its first line; every later slice follows the final rule from its first commit.
- **Within a slice**: tests first (red), code, gates, commit.

```text
T001..T006 (MR A0) -> T007..T008 -> T009..T011, T012..T016 (MR B) -> T017..T021 incl. T019a -> T022..T030 (MR C) -> T031..T034 (MR D) -> T035..T042 (MR E) -> T043..T052 (MR F) -> T053..T054 -> T055 (MR G) -> T056
```

### Parallel opportunities

- T003, T004, T005 (different documents); T012, T013, T014; T022 and T025 (T023 and T024 follow each other because T024 uses the fixtures of T023); T035 to T039; T043 to T045; T049 to T051.

## Implementation Strategy

1. **MVP**: MR A0 and MR B (documents, a stable suite, honest error messages) then MR C (positional calls with the guard): after it the interface is final.
2. Then annotations (D), the repair (E), the snapshot tool (F), the close-out (G).
3. Each slice is planned and approved before it starts; each commit message and each push is approved on its own; every mutation run happens inside the slice that adds the guard.

## Notes

- 57 tasks (T001 to T056 plus T019a), 10 commit slices in seven merge requests; every task names exact paths; tests precede code in every slice.
- The call-site guard (C3) is red on the real tree on arrival (60 positional calls to framework names today) and is committed together with the fixes (T019a); C1 and C2 are strict, C3 is a documented name heuristic (an excluded name also exempts same-named framework methods).
- The sweep (C4) is the riskiest step and is mechanical: the existing keyword-calling suite, the signature guard and the pin tables are the safety net; review the merge request with `git diff -w`.
- The repair (C6) and the snapshot script (C7) are the only new behaviour; both are covered by unit, integration and (repair) BDD tests, and neither touches `aoc-data/` in tests.
- No acceptance run is written for this feature (the owner's Run 6 of feature 005 stays deferred); the quickstart lists optional owner checks.
