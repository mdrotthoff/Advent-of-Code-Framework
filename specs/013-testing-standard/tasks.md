---

description: "Task list for feature 013 - the testing standard"
---

# Tasks: The Testing Standard

**Input**: Design documents from `/specs/013-testing-standard/`

**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/ (test-layout.md, marker-rules.md, test-style-rules.md, behavior-files.md), quickstart.md

**Tests**: REQUIRED. Constitution Principle VIII overrides the template's "tests optional" default: every change to a file that a test can read is preceded by its test task, and the test is run and seen to fail (red) before the file changes (green). The retrofit tasks (US4) and the behavior files (US5) are "red" through the guard and the Ruff line that the branch removes.

**Organization**: one phase per user story, ordered by dependency (the plan's branch table); a phase has one or more branches, each ending with a commit slice and a merge-request checkpoint, as in features 007 and 012. This file covers the **whole feature**, phases A to F of the plan. The tasks of later branches are written in full now and refined when each branch is planned.

## Format: `[ID] [P?] [Story] Description {Bnnn}`

- **[P]**: can run in parallel (different files, no dependency on an incomplete task)
- **[Story]**: US1 to US6 (the user stories of the spec)
- **{Bnnn}**: the branch whose commit contains the task; a task without a tag changes no tracked file (an owner step or a check)
- **(owner)**: only the owner can do it; the assistant records its result only from the owner's report

## Working rules (apply to every task)

- **Plan first**: each branch is planned (plan mode, approval) before any file is edited; each commit message and each merge request is approved separately (Principle IX). Branches only through `/gl-branch --feature 13`; none is deleted; `main` is never committed to.
- **Tests first**: write the test task(s), run them, see them fail, then change the files. A commit holds a slice's tests and files together, because pre-commit runs pytest. Ticks in this file ride in the next commit.
- **Guard-only runs**: the coverage gate fails any partial run on its own, so a run of only some tests passes `--no-cov` (for example `uv run pytest --no-cov -n 0 -p no:randomly tests/infra/unit/test_marker_rules.py`).
- **The audit gate**: before every commit, `ruff format --check .` on the whole tree, `ruff check .`, `pyrefly check` (and the pinned `uvx ruff@0.17.6 check .`, `uvx ruff@0.17.6 format --check .` and `uvx pyrefly@1.5.2 check --python-interpreter-path .venv/bin/python` exactly as in `.gitlab-ci.yml`), `uv run pytest`, and `uv run python -m tools.history_audit --staged --message FILE` (status 0; FILE holds the proposed commit message, written to `local/`).
- **Mutation proof**: every moved or new guard is proved once by a deliberate violation that must fail it (not committed); the commit message records the result.
- **Counts**: every count names its unit. Before and after each move or retrofit branch, record the **collected items** (`uv run pytest --collect-only -q | tail -1`; 2,742 today, BDD 227) and compare them; function definitions (1,528 in scope) are used only for sizing. They must match (new guards excepted).
- **No weakening**: each retrofit branch compares, for every test of its package, `ast.dump` of the function with docstring, annotations and labelled comments removed, before and after (script kept in git-ignored `local/`); the identical result and the number of tests compared are quoted in the merge request; the allowed differences (renames mapped, the one recorded fixture rename of B006, `noqa` and `pyrefly: ignore` comments with a reason, repeated label cycles) and any body change that a type fix needs are listed there (FR-032).
- **Owner-run skills**: `/gl-branch`, `/gl-mr` and `/gl-sync` are user-invoked only; at each such step the assistant asks the owner to run the skill (with the text prepared and approved) and continues from the owner's report.
- **No package change**: no file under `src/aoc_framework` changes; no version bump; `src/aoc` and `src/utils` stay.
- **Single authority**: names, rules and the BDD mapping are defined in `data-model.md` and the four contracts; this file points at them. No assertion, expected value or scenario text is edited by the retrofit (proved mechanically, FR-032).
- **Mirror**: only at close-out (spec clarification), after the owner's full-history audit exits 0 (a checkpoint audit runs once after B007); a recorded exception to the "after each merge" rule of `docs/working-agreements.md` section 7.

## Branches and merge requests

| MR | Branch | Tag | Contents |
|----|--------|-----|----------|
| M0 | `013-000-testing-standard` | B000 | Specification, clarification, design and this task list (docs only) |
| M1 | `013-001-adopt-standard` | B001 | `PYTEST.md`, constitution 4.0.0 with its transitional clause, `CLAUDE.md` reference, guards on the documents |
| M2 | `013-002-remove-example-tests` | B002 | Remove the four `aoc` and `utils` tests; coverage scope |
| M3 | `013-003-markers` | B003 | Marks, `--run-debug` / `--run-all`, extended root rule |
| M4 | `013-004-test-style-guard` | B004 | Style guard, `legacy_style.toml`, per-package Ruff ignores |
| M5 | `013-005-infrastructure-tree` | B005 | `tests/repository` + `tests/infra` to flat `tests/infrastructure/` |
| M6 | `013-006-shared-support` | B006 | `tests/support/`: fixtures, autouse isolation, steps out of the parent conftests |
| M7 | `013-007-bdd-move` | B007 | 35 BDD files to `tests/bdd/<NNN-slug>/`; per-spec conftests; boundary guard; audit entry |
| M8 | `013-008-retrofit-small-packages` | B008 | `_about`, `private_files`, `package` (58 tests) |
| M9 | `013-009-retrofit-cache` | B009 | `cache` (215) |
| M10 | `013-010-retrofit-site` | B010 | `site` (217) |
| M11 | `013-011-retrofit-users-a` | B011 | `users`: store, registry, store_core, legacy, book, _aocd (184) |
| M12 | `013-012-retrofit-users-b` | B012 | `users`: paths, plain_browser, acquire, browser (179) |
| M13 | `013-013-retrofit-users-c` | B013 | `users`: accounts, errors, models, registration, manual, redaction, public_api, naming (191) |
| M14 | `013-014-retrofit-tools` | B014 | `tests/tools` (303) |
| M15 | `013-015-retrofit-infrastructure` | B015 | the 181 guard tests |
| M16 | `013-016-retrofit-bdd` | B016 | BDD step functions |
| M17 | `013-017-behavior-guard` | B017 | Behavior-file guard and `legacy_behavior.toml` |
| M18 | `013-018-behavior-users` | B018 | Behavior files, `users` (11 foundation modules: _aocd, __init__, browser, errors, legacy, manual, models, naming, paths, redaction, registration) |
| M19 | `013-019-behavior-users-stores` | B019 | Behavior files, `users`: accounts, book, store_core, store, registry, acquire, plain_browser |
| M20 | `013-020-behavior-cache-site-core` | B020 | Behavior files, `cache`, `site`, `private_files`, `_about`, `__init__` |
| M21 | `013-021-behavior-tools` | B021 | Behavior files, `tools/` |
| M22 | `013-022-close-out` | B022 | Strict guards, transitional clause (4.0.1) and notes deleted, Implemented |
| M23 | `013-023-record-close-out` | B023 | After the owner's final audit and the mirror push: ticks and the record of the owner-only steps |

The tag `Bnnn` of a task is the number of its branch (`B003` is the third branch after `000`). Branch numbers are the intended order; `/gl-branch` assigns the real ones.


## Phase 1: Setup, this branch (B000)

- [x] T001 Create the branch `013-000-testing-standard` from up-to-date `main` with `/gl-branch --develop --feature 13` (local only).
- [x] T002 `/speckit-specify`: `spec.md`, `checklists/requirements.md` (commit `58e4fd7`).
- [x] T003 `/speckit-clarify`, two passes: six answers recorded (commit `80a9225`).
- [x] T004 `/speckit-plan`: `plan.md`, `research.md`, `data-model.md`, `contracts/`, `quickstart.md` (commit `525b7e7`).
- [x] T005 `/speckit-tasks`: this file. {B000}
- [x] T006 `/speckit-analyze` (read-only), then an independent review by three fresh reviewers; the findings are fixed in the documents (spec Clarifications session of the review). Check that every FR-001 to FR-032 has a task and that names agree across the documents. {B000}
- [x] T007 Run the audit gate, present the commit `docs: add tasks for feature 013 and apply the independent review` for approval, commit. {B000}
- [x] T008 (owner) Run `/gl-mr` for merge request M0 (approved text); merge; run `/gl-sync`.

## Phase 2: User Story 1, one document says how to test (P1)

**Goal**: `PYTEST.md` at the root, referenced by `CLAUDE.md` and constitution 4.0.0 (with its transitional clause). **Independent test**: the root document exists and is complete, the guard tests require the references and the version, the rest of the suite is unchanged. Branch `013-001-adopt-standard` (MR M1).


### Tests first (B001)

- [x] T009 [P] [US1] Extend `tests/repository/unit/test_constitution.py`: the minimum version becomes 4.0.0 (`MINIMUM_VERSION`, `good_text`, the message text); text checks that Principle VIII points to `PYTEST.md`, states the exemption of `src/aoc` and `src/utils`, names the naming convention `test_<callable>_<condition>_<expected>` and the coverage scope `src/aoc_framework` and `tools/`, names the `infrastructure` mark in the async rule, records the Arrange/Act/Assert exception beside Principle VI, and carries the transitional clause (exempting every row still open in the Transition status table until feature 013 closes); the existing check that no Sync Impact Report comment is left in the file stays; that Principle I names `tests/aoc_framework`, `tests/bdd` and `tests/support` (FR-003, FR-004); run it and see it fail. Record the collected-item count at the start of the feature (2,742: `uv run pytest --collect-only -q | tail -1`) in the merge request, for the reconciliation at B022 (SC-007). {B001}
- [x] T010 [P] [US1] Add `tests/repository/unit/test_testing_standard.py`: `PYTEST.md` is tracked at the root; `CLAUDE.md` names it; `CLAUDE.md` contains none of the strings `@pytest.mark.unit`, `@pytest.mark.integration` or `@pytest.mark.bdd` (it does not repeat the rules; the ban on `tests/repository` is added by B005, which removes the last mentions); the Arrange/Act/Assert exception sentence is in `CLAUDE.md`; while `PYTEST.md` has a Transition status table every row names a branch and a state, and no table remains once it has no rows (FR-001, FR-002, FR-004, FR-005, FR-006); see it fail. {B001}
- [x] T011 [US1] Update `tests/repository/unit/test_documents.py`: `DOCUMENTS` gains `PYTEST.md` so the stale-text checks read it, the phrases it pins in `CLAUDE.md` stay valid, and an added existence assertion makes the case fail while `PYTEST.md` is missing (FR-001); see it fail. {B001}
- [x] T012 [US1] Extend `tests/repository/integration/test_build_contents.py`: `FORBIDDEN_IN_SDIST` gains `PYTEST.md` and `behavior/` (a built distribution must not hold them); show it red by a local, uncommitted mutation (a temporary `PYTEST.md` line in the build's source-include list must be caught), then keep the tuple as a preventive guard (FR-001, FR-024). {B001}

### Implementation (B001)

- [x] T013 [US1] Create `PYTEST.md` from the local draft `local/PYTEST-local.md`: remove the draft status box; keep sections 1 to 11; replace Appendix A by a Transition status table (rule, enforced by branch, state) with one row per rule of the spec; replace Appendix C by a pointer to `specs/013-testing-standard/contracts/test-layout.md`; keep Appendix B out (it describes another project); replace every real name in the examples (the draft names the owner) by invented ones, so the document needs no audit entry. Every example stays as verified. (FR-001, FR-005, FR-018) {B001}
- [x] T014 [US1] Amend the constitution to 4.0.0 (MAJOR, because Principle VIII is redefined) with `/speckit-constitution`; the Sync Impact Report goes into the commit text, not the file: Principle VIII points to `PYTEST.md` for layout, marks, style, BDD and behavior files; keeps the no-network, test-first, parallel and random, async, time and 90% rules; changes the naming convention to `test_<callable>_<condition>_<expected>`; changes the coverage wording to `src/aoc_framework` and `tools/`; replaces the `tests/infra` and `tests/repository` exemptions and the `bdd/features/` wording; states that `src/aoc` and `src/utils` have no tests and no coverage requirement; records the labelled Arrange/Act/Assert comments as structural labels beside Principle VI; adds the **transitional clause** (every row still open in the Transition status table is exempt until feature 013 closes: legacy lists, per-package Ruff lines, the old folders `tests/infra`, `tests/repository`, `tests/aoc`, `tests/utils` and the module `bdd/` folders, the old coverage option, and `tests/bdd`, `tests/support`, `tests/infrastructure` until they exist; deleted by B022 as 4.0.1); Principle I names `tests/aoc_framework`, `tests/bdd` and `tests/support`; sets Last Amended to the commit date. (FR-003, FR-006) {B001}
- [x] T015 [US1] Edit `CLAUDE.md`: name `PYTEST.md` as the testing standard; shrink Layout and Testing to a pointer plus what the standard does not say (commands, no-network, multi-user fixtures); fix the line that still says tests of `aoc_framework` live in other places and the coverage wording; add the Arrange/Act/Assert exception to the comment rule. Fix README lines 17 and 55 that name the old test layout, and the `CLAUDE.md` line that names the fixtures of `tests/aoc_framework/users/conftest.py` (B006 updates it again to `tests/support`). (FR-002, FR-006) {B001}
- [x] T016 [US1] Edit `.claude/skills/extract-python-behavior/SKILL.md` line 184: the naming `test_<callable>_<case>_<expected>` becomes `test_<callable>_<condition>_<expected>` (wording only, tracked file); note in `PYTEST.md` that it changes only by an approved merge request. (FR-001, FR-022) {B001}
- [x] T017 [US1] Write the standing rule of FR-026 into `PYTEST.md` section 8 (when a module changes, run the `extract-python-behavior` skill after the code is complete and review the diff of its behavior file) and add a text check for it to `tests/repository/unit/test_testing_standard.py`. (FR-026) {B001}
- [x] T018 [P] [US1] Add `PYTEST.md` to `docs/README.md` and the README documents list; check `docs/working-agreements.md` for text that the new rules contradict (`docs/user-acceptance-testing.md` is historical and stays). (FR-001) {B001}
- [x] T019 [US1] Run the audit gate (the staged audit must show no finding for `PYTEST.md`); present the commit `docs: adopt the testing standard (PYTEST.md, constitution 4.0.0)`; commit. (Owner) run `/gl-mr` for MR M1; merge; `/gl-sync`. {B001}

## Phase 3: User Story 2, the suite refuses what the standard forbids (P2)

**Goal**: guards for the marks, the style and the coverage scope, and the example tests gone. **Independent test**: a deliberately wrong test (wrong place, missing mark, no docstring) fails the right guard; the 90% gate holds. Branches `013-002`, `013-003`, `013-004` (MR M2, M3, M4); 002 and 003 depend on 001, 004 on 002 and 003.


### Branch 013-002-remove-example-tests (B002)

- [x] T020 [US2] Edit `tests/repository/unit/test_tooling_settings.py` first (it pins the old scope): the expected addopts become `--cov=src/aoc_framework --cov=tools` and the expected coverage source `["src/aoc_framework", "tools"]`; run it and see it fail (FR-010). {B002}
- [x] T021 [US2] Add `tests/infra/unit/test_coverage_scope.py`: `tests/aoc`, `tests/utils` and `tests/src` do not exist, and `tests/aoc_framework` and `tests/tools` keep their `unit/` and `integration/` folders (FR-011, FR-019); see it fail. {B002}
- [x] T022 [US2] `git rm` the four files `tests/aoc/y2025/day_01/unit/test_day_01.py`, `tests/aoc/y2025/day_01/integration/test_day_01_integration.py`, `tests/utils/parsing/unit/test_parsing.py`, `tests/utils/parsing/integration/test_parsing_integration.py` (FR-011); narrow the coverage options in `pyproject.toml` (FR-010). {B002}
- [x] T023 [US2] Clean what named them: the `INP001` comment in `pyproject.toml`; the `CLAUDE.md` lines that cite `tests/aoc`, `tests/utils` and the `tests/utils/parsing/…` example; check `tests/repository/integration/test_build_contents.py`, `tests/aoc_framework/package/unit/test_test_tree_boundary.py`, `test_boundary_scanner.py` and `tests/tools/history_audit/**` for reads of the removed trees (they mention the names as strings); fix any that read them. {B002}
- [x] T024 [US2] Run the audit gate (coverage at least 90% over the narrowed scope); present the commit `test: remove the example tests and narrow coverage to the framework`; commit. (Owner) run `/gl-mr` for MR M2; merge; `/gl-sync`. {B002}

### Branch 013-003-markers (B003)

- [x] T025 [US2] Extend `tests/infra/unit/test_marker_rules.py`: `infrastructure` is a kind mark allowed only under `tests/infrastructure/`; `slow`, `debug`, `flaky` stack beside exactly one kind mark and are not counted as one; `bdd` is accepted under both the old module `bdd/` folders and `tests/bdd/` (transitional); every message names the folder and the mark found (FR-007, FR-008); see it fail. {B003}
- [x] T026 [US2] Add tests for the options in `tests/infra/unit/test_debug_option.py`, calling the plugin hook functions directly (no `pytester`): without an option a `debug` test is skipped with the reason "use --run-debug"; `--run-debug` and `--run-all` run it (FR-009); see it fail. {B003}
- [x] T027 [US2] Implement in `tests/conftest.py`: `TEST_TYPES` gains `infrastructure`, `STACKING_MARKS`, `pytest_addoption` for `--run-debug` and `--run-all`, the skip in `pytest_collection_modifyitems`; keep `expected_test_type` and `marker_rule_violation` signatures (keyword calls); update the docstrings of `tests/conftest.py` that name the old rules. (FR-007, FR-008, FR-009) {B003}
- [x] T028 [US2] Register `infrastructure`, `slow`, `debug`, `flaky` in `pyproject.toml` and update the `bdd` description (`--strict-markers` stays). (FR-007) {B003}
- [x] T029 [US2] Update the Transition status table of `PYTEST.md` (rows for the marks and the options removed) and `CLAUDE.md` if it names marks; run the audit gate; present the commit `feat(tests): add the infrastructure, slow, debug and flaky marks`; commit. (Owner) run `/gl-mr` for MR M3; merge; `/gl-sync`. {B003}

### Branch 013-004-test-style-guard (B004)

- [x] T030 [US2] Add `tests/infra/unit/test_test_style.py` with the guard's own tests on made-up source text: compliant test; no docstring; no `# Arrange`; no `# Act`; no `# Assert`; labels out of order; `# Act / Assert` accepted; no `# Arrange` accepted only when `# Act` is the first comment; nested function not counted; BDD step (in an old module `bdd/` folder or in `tests/bdd`) with a docstring accepted and without one reported (no labels required); async test counted; a listed file that complies fails; an unlisted violation fails; a listed path that does not exist fails; an entry count different from the recorded `maximum` fails; a new file under `tests/` that violates fails without a list entry (FR-012); see it fail. {B004}
- [x] T031 [US2] Implement the guard as a test module that scans `tests/aoc_framework` (the module `bdd/` folders included, until B007 moves them), `tests/tools`, `tests/bdd`, `tests/infra` and `tests/repository` (later `tests/infrastructure`); decorated steps are checked in every BDD test file; uses `ast` for functions and docstrings and `tokenize` for comments, standard library only; one failure line per problem naming file, function and rule (FR-012). {B004}
- [x] T032 [US2] Generate `tests/infra/legacy_style.toml` (it lives under `tests/infra/` until B005 moves it): `maximum` equal to the entry count, then one entry per currently non-compliant test file with `path`, `reason`, `branch` (the retrofit branch of its package; the 35 BDD test files, whose steps lack docstrings, are listed with `B016`); the generating script stays in `local/` (not committed); the guard passes with the list. (FR-012) {B004}
- [x] T033 [US2] In `pyproject.toml` replace the blanket `"tests/**"` ignores of `ANN`, `D101`, `D102`, `D103` by one line per package: `tests/aoc_framework/users/{store,registry,store_core,legacy,book,_aocd}/**` (users-a), `tests/aoc_framework/users/{paths,plain_browser,acquire,browser}/**` (users-b), `tests/aoc_framework/users/{accounts,errors,models,registration,manual,redaction,public_api,naming}/**` and `tests/aoc_framework/users/conftest.py` (users-c), `…/cache/**`, `…/site/**`, `…/_about/**`, `…/private_files/**`, `…/package/**`, `tests/aoc_framework/conftest.py` (retrofit owner B006), `tests/tools/**`, `tests/repository/**`, `tests/infra/**`, and any helper folder that `ruff check .` flags and the package lines do not already cover. Residual rule: the lines are complete when `ruff check .` gives exactly the result it gives today. `tests/support/**` gets none; `tests/bdd/**` is added in B007. (FR-013) {B004}
- [x] T034 [US2] Mutation proof: remove a docstring and a label from a scratch compliant file and see the guard name them; remove a listed file's violation and see the "remove the entry" failure; add an entry and see the `maximum` failure. Run the audit gate; present the commit `feat(tests): add the style guard and its legacy list`; commit. (Owner) run `/gl-mr` for MR M4; merge; `/gl-sync`. {B004}

## Phase 4: User Story 3, scenarios are found by spec (P3)

**Goal**: the flat `tests/infrastructure/`, `tests/support/` and `tests/bdd/<NNN-slug>/`. **Independent test**: the BDD collected count (227) is unchanged, 35 feature files sit under `tests/bdd/`, no `bdd/` folder remains under `tests/aoc_framework`, and a forbidden import in a moved BDD file or in `tests/support` is still reported. Branches `013-005`, `013-006`, `013-007` (MR M5, M6, M7), in that order.


### Branch 013-005-infrastructure-tree (B005)

- [x] T035 [US3] Add tests for the folder merge: `tests/repository` and `tests/infra` no longer exist, `tests/infrastructure` is flat (no sub-folder with tests), and every `legacy_style.toml` path exists (stale paths fail) (FR-014); the mark cases of B003 already cover `infrastructure`; see them fail. {B005}
- [x] T036 [US3] `git mv` the files of `tests/repository/` (18 tests, `callsites.py`, `ci_reader.py`, `excluded_names.py`, `conftest.py`) and `tests/infra/` (4 tests) into a flat `tests/infrastructure/` (no names overlap); one `conftest.py` keeping `repository_root`, `built` and the CI reader; `legacy_style.toml` moves there too and its entry paths are rewritten to the new places (FR-014). {B005}
- [x] T037 [US3] Replace the kind marks by `@pytest.mark.infrastructure` on every definition (181 today, 279 collected items, plus the guards added by B001 to B004; re-count at the start of the branch); fix every depth-dependent path (`parents[N]`, `UNIT_DIR`, `PACKAGE_DIR`, scan roots in `test_call_sites.py`, references in `tests/aoc_framework/package/conftest.py`) and the `pyproject.toml` comments and `CLAUDE.md` layout lines that name the old folders; update the Ruff per-package lines for the new path. (FR-014) {B005}
- [x] T038 [US3] **Add** an entry `tests/infrastructure/test_project_file.py` to `tools/history_audit.toml` and keep the existing `tests/repository/unit/test_project_file.py` entry (history still holds that path and the audit runs with `--no-renames`); run the staged audit and the probe-path checks of `test_audit_data_file.py` and see no other finding (FR-018). {B005}
- [x] T039 [US3] Counts: the collected infrastructure items at the start of the branch (279 plus the guards added by B001 to B004) are equal before and after; mutation proofs once each for the marker rule, the call-site guard and the no-token-text guard (a deliberate violation must fail after the move). Update `CLAUDE.md` pointers (no mention of `tests/repository` or `tests/infra` remains) and add that string to the ban in `test_testing_standard.py`; update the Transition table; run the audit gate; present the commit `refactor(tests): merge the repository and infra guards into tests/infrastructure`; commit. (Owner) run `/gl-mr` for MR M5; merge; `/gl-sync`. {B005}

### Branch 013-006-shared-support (B006)

- [x] T040 [US3] Inventory by tool (script in `local/`, not committed; `tests/support` is unscanned by the boundary scanner until B007, so B006 adds only code moved unchanged, and registering the autouse fixtures for all of `tests/bdd` widens `isolated_places` beyond `plain_browser`, which is intended: stricter isolation) every fixture, fake driver, double, autouse isolation fixture (`aocd_state`, `quiet_policy`, `site_state`, `isolated_places`) and BDD step that the 35 BDD files use directly or through a parent conftest (`tests/aoc_framework/conftest.py`, `users/conftest.py`, `cache/puzzle/bdd/conftest.py`, `site/submission/bdd/conftest.py`, the module conftests); today 29 of the 35 files use parent fixtures and 32 depend on some conftest. Record the list in the merge request. {B006}
- [x] T041 [US3] Add `tests/infrastructure/test_support_registration.py` (tests first): every fixture module in `tests/support/` defines `__all__` and no step module in `tests/support/steps/` does; no BDD step module imports from a conftest; no fixture name is defined twice within one conftest chain or across `tests/support/`; no two step modules registered in one conftest define the same step text (FR-015); see it fail on a made-up tree. {B006}
- [x] T042 [US3] First rename the second `fake_clock` (`users/plain_browser/conftest.py`, a different class) to `monotonic_clock` and merge the identical copies of `people`, `users`, `results` of `site/conftest.py` and `cache/puzzle/bdd/conftest.py` once; this is the one recorded body change of the feature (named in the AST proof). Then move the shared definitions to `tests/support/<module>.py` (with `__all__`), the autouse isolation fixtures to `tests/support/isolation.py`, and the shared steps (including those of the two BDD conftests) to `tests/support/steps/<module>.py` (no `__all__`; registered by star import with `# noqa: F403` in the folder conftests later); the old conftests re-export the fixtures with `from tests.support.<module> import *  # noqa: F403` (never a plain import: F401/F811, and `ruff --fix` in pre-commit would delete it); a guard case runs `ruff check --no-fix` on the conftests; add the `Scene` module for BDD (example in `PYTEST.md`). Document and annotate every moved definition (Google docstring, full annotations) so `tests/support/**` is strict from creation; behavior unchanged. Delete the Ruff line for `tests/aoc_framework/conftest.py` once it is annotated; add the permanent `per-file-ignores` line `tests/support/steps/**` for `ARG001`, `PLR0913`, `PLR0917` (the moved steps keep those entries); update the `CLAUDE.md` line that names the fixtures of `users/conftest.py`; run the staged audit and add owner-reviewed private-term entries for any term that moved with the fixtures. (FR-015, FR-018) {B006}
- [x] T043 [US3] Run the full suite: same collected count, same result; run the audit gate; present the commit `refactor(tests): move shared fixtures and steps to tests/support`; commit. (Owner) run `/gl-mr` for MR M6; merge; `/gl-sync`. {B006}

### Branch 013-007-bdd-move (B007)

- [x] T044 [US3] Extend the marker-rule tests: `bdd` is accepted only under `tests/bdd/` (remove the transitional allowance) (FR-008); add a guard test that no `bdd` folder exists under `tests/aoc_framework` (FR-016); extend `tests/aoc_framework/package/unit/test_boundary_scanner.py` and `test_test_tree_boundary.py` and `test_real_tree_boundary.py` so that the scanner covers `tests/aoc_framework`, `tests/bdd` and `tests/support` with keys relative to `tests/`, accepts every `*.py` under `tests/support`, and that `TEST_EXCEPTIONS` names no stale path (FR-017); add a guard that the autouse fixtures registered for `tests/bdd` include the old BDD scope's set (FR-015); see them fail. {B007}
- [x] T045 [US3] Write the one-off move script in `local/` from the mapping in `contracts/test-layout.md`: for each of the 35 files, `git mv …/bdd/features/<topic>.feature` and its test file to `tests/bdd/<NNN-slug>/<topic>.feature` and `test_<topic>_bdd.py`; fix `scenarios()` paths and `parents[N]`; keep every `# Covers:` comment and all step text (FR-016). Run it (the untracked leftover `tests/aoc_framework/users/browser/bdd` is removed too, FR-016), rewrite the `legacy_style.toml` entries of the moved files to their new `tests/bdd/…` paths (they exist since B004, with `branch = B016`), then remove the 29 emptied tracked `bdd/` folders. {B007}
- [x] T046 [US3] Add `tests/bdd/conftest.py` (registers the shared fixtures and the autouse isolation fixtures from `tests/support/`; defines nothing) and one `conftest.py` per spec folder that registers the shared steps it needs by star import from `tests/support/steps/`; replace the Ruff ignores `tests/**/bdd/**` by `tests/bdd/**` keeping `ARG001`, `PLR0913`, `PLR0917` and adding the **transitional** `ANN`, `D101`, `D102`, `D103` (deleted by B016). (FR-015, FR-016) {B007}
- [x] T047 [US3] Boundary scanner: change the roots of `scanning.py` to `tests/aoc_framework`, `tests/bdd`, `tests/support`, key base `tests/`; prefix the 14 `TEST_EXCEPTIONS` keys of `allowlists.py` with `aoc_framework/` (a reviewed edit of the one allow-list); update `RECORDED_TEST_FILES`, `PACKAGE_FOLDERS` assertions and the docstrings of `scanning.py`, `allowlists.py` and `tests/aoc_framework/package/conftest.py`; change the `package` skip of `scanning.py` from `parts[0]` to `parts[:2] == ('aoc_framework', 'package')` (the keys become relative to `tests/`), with its test written first; update the `pyproject.toml` comments that name the old BDD paths. (FR-017) {B007}
- [x] T048 [US3] History audit: add owner-reviewed private-term path entries for `tests/bdd/004-account-identity/**` to `tools/history_audit.toml` (four feature files with private terms land there, 33 hits); run the staged audit and add conditional entries if the BDD files that go to 001 and 005 show terms; see no other finding. (FR-018) {B007}
- [x] T049 [US3] Counts: 35 feature files and the same `pytest --collect-only -m bdd -q` collected count (227) before and after; mutation proofs: put `import aoc` in a moved BDD file and in a `tests/support` module and see rule T1 fail each; rename a moved step and see a step-not-found failure; remove one autouse registration and see the guard fail. Update `CLAUDE.md` and the Transition table; run the audit gate; present the commit `refactor(tests): move the BDD files to tests/bdd by specification`; commit. (Owner) run `/gl-mr` for MR M7; merge; `/gl-sync`. {B007}
- [x] T050 [US3] (owner) Checkpoint: run `uv run python -m tools.history_audit` on the merged `main` (status 0) before B008 starts, because B007 moves the most paths; report the result.

## Phase 5: User Story 4, every test meets the style (P4)

**Goal**: docstring, labels and annotations on every in-scope test, one merge request per package. **Independent test**: after a branch, its legacy entries and Ruff line are gone, the guard and Ruff pass for the package, the collected count and coverage are unchanged and the no-weakening proof is identical. Branches `013-008` to `013-016` (MR M8 to M16). B009 to B014 are independent of each other after B008; B015 needs B007; B016 needs B007.

**Method per branch** (the tasks below repeat it; type fixes that Pyrefly asks for are made with a reasoned `# pyrefly: ignore[...]` comment where a body change would be needed, and the gate also runs the pinned tools): (a) delete the package's Ruff line and its `legacy_style.toml` entries (and lower `maximum`) and see Ruff and the guard fail (red); (b) edit until green: Google docstring on each test, helper and fixture, the labels, full annotations (`-> None`, typed parameters; `Any` only with a reason), names reviewed against `test_<callable>_<condition>_<expected>` and changed only where unclear (FR-020, FR-022); (c) no assertion, expected value or scenario text changes, proved by the AST comparison (FR-032); (d) collected counts equal; (e) the audit gate, the commit and the merge request.


### Branch 013-008-retrofit-small-packages (B008)

- [x] T051 [US4] Delete the Ruff per-file line for `tests/aoc_framework/_about/**`, `…/private_files/**`, `…/package/**` and the `legacy_style.toml` entries of the package (lower `maximum`); run `ruff check .` and the style guard and see them fail (red). (FR-013, FR-021) {B008}
- [x] T052 [US4] Retrofit `tests/aoc_framework/_about`, `private_files`, `package` (58 test functions; 110 function definitions with helpers and fixtures): docstring on every test, helper and fixture; the labels `# Arrange`, `# Act` (or `# Act / Assert`), `# Assert`; full annotations; names reviewed (FR-020, FR-022). Record any rename in the merge request. {B008}
- [x] T053 [US4] No-weakening proof (FR-032): run the AST comparison script from `local/` over every test of the package (docstring, annotations and labelled comments removed; before = `main`; a renamed test is compared under its mapped name, the rename list being recorded in the merge request) and quote the identical result and the number of tests compared in the merge request; add the new tests-of-the-guard cases only where this branch adds them. {B008}
- [x] T054 [US4] Counts before and after (collected items of the package, total suite, coverage) are equal. Run the audit gate; present the commit; commit. (Owner) run `/gl-mr` for the merge request; merge; `/gl-sync`. {B008}

### Branch 013-009-retrofit-cache (B009)

- [x] T055 [US4] Delete the Ruff per-file line for `tests/aoc_framework/cache/**` and the `legacy_style.toml` entries of the package (lower `maximum`); run `ruff check .` and the style guard and see them fail (red). (FR-013, FR-021) {B009}
- [x] T056 [US4] Retrofit `tests/aoc_framework/cache` (215 test functions; 296 definitions): docstring on every test, helper and fixture; the labels `# Arrange`, `# Act` (or `# Act / Assert`), `# Assert`; full annotations; names reviewed (FR-020, FR-022). Record any rename in the merge request. {B009}
- [x] T057 [US4] No-weakening proof (FR-032): run the AST comparison script from `local/` over every test of the package (docstring, annotations and labelled comments removed; before = `main`; a renamed test is compared under its mapped name, the rename list being recorded in the merge request) and quote the identical result and the number of tests compared in the merge request; add the new tests-of-the-guard cases only where this branch adds them. {B009}
- [x] T058 [US4] Counts before and after (collected items of the package, total suite, coverage) are equal. Run the audit gate; present the commit; commit. (Owner) run `/gl-mr` for the merge request; merge; `/gl-sync`. {B009}

### Branch 013-010-retrofit-site (B010)

- [x] T059 [US4] Delete the Ruff per-file line for `tests/aoc_framework/site/**` and the `legacy_style.toml` entries of the package (lower `maximum`); run `ruff check .` and the style guard and see them fail (red). (FR-013, FR-021) {B010}
- [x] T060 [US4] Retrofit `tests/aoc_framework/site` (217 test functions; 294 definitions): docstring on every test, helper and fixture; the labels `# Arrange`, `# Act` (or `# Act / Assert`), `# Assert`; full annotations; names reviewed (FR-020, FR-022). Record any rename in the merge request. {B010}
- [x] T061 [US4] No-weakening proof (FR-032): run the AST comparison script from `local/` over every test of the package (docstring, annotations and labelled comments removed; before = `main`; a renamed test is compared under its mapped name, the rename list being recorded in the merge request) and quote the identical result and the number of tests compared in the merge request; add the new tests-of-the-guard cases only where this branch adds them. {B010}
- [x] T062 [US4] Counts before and after (collected items of the package, total suite, coverage) are equal. Run the audit gate; present the commit; commit. (Owner) run `/gl-mr` for the merge request; merge; `/gl-sync`. {B010}

### Branch 013-011-retrofit-users-a (B011)

- [x] T063 [US4] Delete the Ruff per-file line for the `users-a` line (created by B004) and the `legacy_style.toml` entries of the package (lower `maximum`); run `ruff check .` and the style guard and see them fail (red). (FR-013, FR-021) {B011}
- [x] T064 [US4] Retrofit `tests/aoc_framework/users/{store,registry,store_core,legacy,book,_aocd}` (184 test functions; 224 definitions): docstring on every test, helper and fixture; the labels `# Arrange`, `# Act` (or `# Act / Assert`), `# Assert`; full annotations; names reviewed (FR-020, FR-022). Record any rename in the merge request. {B011}
- [x] T065 [US4] No-weakening proof (FR-032): run the AST comparison script from `local/` over every test of the package (docstring, annotations and labelled comments removed; before = `main`; a renamed test is compared under its mapped name, the rename list being recorded in the merge request) and quote the identical result and the number of tests compared in the merge request; add the new tests-of-the-guard cases only where this branch adds them. {B011}
- [x] T066 [US4] Counts before and after (collected items of the package, total suite, coverage) are equal. Run the audit gate; present the commit; commit. (Owner) run `/gl-mr` for the merge request; merge; `/gl-sync`. {B011}

### Branch 013-012-retrofit-users-b (B012)

- [x] T067 [US4] Delete the Ruff per-file line for the `users-b` line and the `legacy_style.toml` entries of the package (lower `maximum`); run `ruff check .` and the style guard and see them fail (red). (FR-013, FR-021) {B012}
- [x] T068 [US4] Retrofit `tests/aoc_framework/users/{paths,plain_browser,acquire,browser}` (179 test functions; 229 definitions): docstring on every test, helper and fixture; the labels `# Arrange`, `# Act` (or `# Act / Assert`), `# Assert`; full annotations; names reviewed (FR-020, FR-022). Record any rename in the merge request. {B012}
- [x] T069 [US4] No-weakening proof (FR-032): run the AST comparison script from `local/` over every test of the package (docstring, annotations and labelled comments removed; before = `main`; a renamed test is compared under its mapped name, the rename list being recorded in the merge request) and quote the identical result and the number of tests compared in the merge request; add the new tests-of-the-guard cases only where this branch adds them. {B012}
- [x] T070 [US4] Counts before and after (collected items of the package, total suite, coverage) are equal. Run the audit gate; present the commit; commit. (Owner) run `/gl-mr` for the merge request; merge; `/gl-sync`. {B012}

### Branch 013-013-retrofit-users-c (B013)

- [x] T071 [US4] Delete the Ruff per-file line for the `users-c` line and the `legacy_style.toml` entries of the package (lower `maximum`); run `ruff check .` and the style guard and see them fail (red). (FR-013, FR-021) {B013}
- [x] T072 [US4] Retrofit `tests/aoc_framework/users/{accounts,errors,models,registration,manual,redaction,public_api,naming}` + `users/conftest.py` (191 test functions; 282 definitions): docstring on every test, helper and fixture; the labels `# Arrange`, `# Act` (or `# Act / Assert`), `# Assert`; full annotations; names reviewed (FR-020, FR-022). Record any rename in the merge request. {B013}
- [x] T073 [US4] No-weakening proof (FR-032): run the AST comparison script from `local/` over every test of the package (docstring, annotations and labelled comments removed; before = `main`; a renamed test is compared under its mapped name, the rename list being recorded in the merge request) and quote the identical result and the number of tests compared in the merge request; add the new tests-of-the-guard cases only where this branch adds them. {B013}
- [x] T074 [US4] Counts before and after (collected items of the package, total suite, coverage) are equal. Run the audit gate; present the commit; commit. (Owner) run `/gl-mr` for the merge request; merge; `/gl-sync`. {B013}

### Branch 013-014-retrofit-tools (B014)

- [x] T075 [US4] Delete the Ruff per-file line for `tests/tools/**` and the `legacy_style.toml` entries of the package (lower `maximum`); run `ruff check .` and the style guard and see them fail (red). (FR-013, FR-021) {B014}
- [x] T076 [US4] Retrofit `tests/tools` (303 test functions; 393 definitions): docstring on every test, helper and fixture; the labels `# Arrange`, `# Act` (or `# Act / Assert`), `# Assert`; full annotations; names reviewed (FR-020, FR-022). Record any rename in the merge request. {B014}
- [x] T077 [US4] No-weakening proof (FR-032): run the AST comparison script from `local/` over every test of the package (docstring, annotations and labelled comments removed; before = `main`; a renamed test is compared under its mapped name, the rename list being recorded in the merge request) and quote the identical result and the number of tests compared in the merge request; add the new tests-of-the-guard cases only where this branch adds them. {B014}
- [x] T078 [US4] Counts before and after (collected items of the package, total suite, coverage) are equal. Run the audit gate; present the commit; commit. (Owner) run `/gl-mr` for the merge request; merge; `/gl-sync`. {B014}

### Branch 013-015-retrofit-infrastructure (B015)

- [x] T079 [US4] Delete the Ruff per-file line for `tests/infrastructure/**` (formerly `tests/repository/**` and `tests/infra/**`) and the `legacy_style.toml` entries of the package (lower `maximum`); run `ruff check .` and the style guard and see them fail (red). (FR-013, FR-021) {B015}
- [x] T080 [US4] Retrofit `tests/infrastructure` (the non-compliant guard files: 181 test functions at the start, 280 definitions; guards added by B001 to B007 are written compliant and need no retrofit): docstring on every test, helper and fixture; the labels `# Arrange`, `# Act` (or `# Act / Assert`), `# Assert`; full annotations; names reviewed (FR-020, FR-022). Record any rename in the merge request. {B015}
- [x] T081 [US4] No-weakening proof (FR-032): run the AST comparison script from `local/` over every test of the package (docstring, annotations and labelled comments removed; before = `main`; a renamed test is compared under its mapped name, the rename list being recorded in the merge request) and quote the identical result and the number of tests compared in the merge request; add the new tests-of-the-guard cases only where this branch adds them. {B015}
- [x] T082 [US4] Counts before and after (collected items of the package, total suite, coverage) are equal. Run the audit gate; present the commit; commit. (Owner) run `/gl-mr` for the merge request; merge; `/gl-sync`. {B015}

### Branch 013-016-retrofit-bdd (B016)

- [x] T083 [US4] Remove the `legacy_style.toml` entries of the BDD test files and the transitional ruff line (red: the guard and Ruff name every step without a docstring or annotations; the step docstring check itself exists since B004) (FR-012, FR-020). {B016}
- [x] T084 [US4] Delete the transitional `tests/bdd/**` line (`ANN`, `D101`, `D102`, `D103`); the `ARG001`, `PLR0913`, `PLR0917` entries stay and see Ruff fail (red); retrofit `tests/bdd` step functions (docstring and annotations only; no labels): Google docstring and annotations on every step and helper; typed `Scene` use; run-time imports needed by pytest-bdd keep a `TC003`-style `noqa` with its reason; the Gherkin text and the collected count (227) unchanged; step bodies unchanged, so the AST proof compares them without exception. (FR-013, FR-020, FR-021) {B016}
- [x] T085 [US4] No-weakening proof (FR-032): run the AST comparison script from `local/` over every test of the package (docstring, annotations and labelled comments removed; before = `main`; a renamed test is compared under its mapped name, the rename list being recorded in the merge request) and quote the identical result and the number of tests compared in the merge request; add the new tests-of-the-guard cases only where this branch adds them. {B016}
- [x] T086 [US4] Counts before and after (collected items of the package, total suite, coverage) are equal. Run the audit gate; present the commit; commit. (Owner) run `/gl-mr` for the merge request; merge; `/gl-sync`. {B016}
- [x] T087 [US4] After B016: confirm `legacy_style.toml` has no entries and no `ANN`, `D101`, `D102`, `D103` ignore remains for tests, the transitional `tests/bdd/**` line included (the file itself is deleted at close-out). (FR-013, FR-021)

## Phase 6: User Story 5, every in-scope module has behavior files (P5)

**Goal**: 41 reviewed behavior files and a guard. **Independent test**: delete one file and the guard names the module; rename a module and the guard names the orphan; with all files present the guard passes with no legacy list. Branches `013-017` to `013-021` (MR M17 to M21); 018 needs 017, 011, 012, 013; 019 needs 018; 020 needs 017, 008, 009, 010; 021 needs 017, 014 (the behavior tests are written in compliant files).


### Branch 013-017-behavior-guard (B017)

- [x] T088 [US5] Add `tests/infrastructure/test_behavior_files.py`'s own tests (tests first) on a temporary tree: a covered module; a missing file; an orphan file; a table row without a named test; an empty `__init__.py` skipped; a non-empty `__init__.py` required; a listed module that is already covered fails; a listed module that no longer exists fails; a count different from `maximum` fails (FR-024); see them fail. {B017}
- [x] T089 [US5] Implement the guard: list the in-scope modules from the file system (32 + 4 in `src/aoc_framework`, 5 in `tools/`), map each to `behavior/<source path without .py>.md`, fail for a missing file, for an orphan file and for a table row without a named test (FR-024, FR-025); read `tests/infrastructure/legacy_behavior.toml`. {B017}
- [x] T090 [US5] Generate `legacy_behavior.toml` with `maximum = 41` and all 41 modules (`module`, `reason`, `branch`); the guard passes; amend `.claude/skills/extract-python-behavior/SKILL.md` so its tables have a `tests` column that a re-run keeps (a re-run must not delete test names added by hand), with the wording of `contracts/behavior-files.md`. Run the audit gate; present the commit `feat(tests): add the behavior-file guard and its legacy list`; commit. (Owner) run `/gl-mr` for MR M17; merge; `/gl-sync`. {B017}

### Branch 013-018-behavior-users (B018)

- [x] T091 [US5] Remove the 11 foundation `users` modules (`_aocd`, `__init__`, `browser`, `errors`, `legacy`, `manual`, `models`, `naming`, `paths`, `redaction`, `registration`; part 1, the other 7 are B019) from `legacy_behavior.toml` (lower `maximum`); run the guard and see it name each missing file (red). (FR-024) {B018}
- [x] T092 [US5] Run the `extract-python-behavior` skill on those 11 `users` modules; it writes only under `behavior/` and deletes nothing; no source file changes. If the staged audit finds private terms under `behavior/**`, add an owner-reviewed path entry for it to `tools/history_audit.toml`. (FR-018, FR-023) {B018}
- [x] T093 [US5] (owner) Review every table; keep each `NEEDS REVIEW` note until the owner decides it; a code defect found is raised with `/gl-issue`, not fixed here. (FR-023, FR-025) {B018}
- [x] T094 [US5] For each row without a test, write the test first in a file that already meets the style; the red step is a local, uncommitted mutation of the module that the test must catch (recorded in the merge request); name the tests in the row's Tests column (the guard checks it). A test that fails on correct behavior marks a defect row: strict `xfail` with the `/gl-issue` number, row stays `NEEDS REVIEW`, no code is fixed. (FR-025, FR-030) {B018}
- [x] T095 [US5] Run the audit gate; present the commit; commit. (Owner) run `/gl-mr` for the merge request; merge; `/gl-sync`. {B018}

### Branch 013-019-behavior-users-stores (B019)

- [x] T096 [US5] Remove the 7 stores `users` modules (`accounts`, `book`, `store_core`, `store`, `registry`, `acquire`, `plain_browser`) from `legacy_behavior.toml` (lower `maximum` from 30 to 23); run the guard and see it name each missing file (red). (FR-024) {B019}
- [x] T097 [US5] Run the `extract-python-behavior` skill on those 7 modules; it writes only under `behavior/` and deletes nothing; no source file changes. If the staged audit finds private terms under `behavior/**`, add an owner-reviewed path entry for it to `tools/history_audit.toml`. (FR-018, FR-023) {B019}
- [x] T098 [US5] (owner) Review every table; keep each `NEEDS REVIEW` note until the owner decides it; a code defect found is raised with `/gl-issue`, not fixed here. (FR-023, FR-025) {B019}
- [x] T099 [US5] For each row without a test, write the test first in a file that already meets the style; the red step is a local, uncommitted mutation of the module that the test must catch (recorded in the merge request); name the tests in the row's Tests column (the guard checks it). A test that fails on correct behavior marks a defect row: strict `xfail` with the `/gl-issue` number, row stays `NEEDS REVIEW`, no code is fixed. (FR-025, FR-030) {B019}
- [x] T100 [US5] Run the audit gate; present the commit; commit. (Owner) run `/gl-mr` for the merge request; merge; `/gl-sync`. {B019}

### Branch 013-020-behavior-cache-site-core (B020)

- [x] T101 [US5] Remove the `cache`, `site` and `private_files` modules, `_about.py` and the `__init__.py` files of the package, `cache` and `site` from `legacy_behavior.toml` (lower `maximum`); run the guard and see it name each missing file (red). (FR-024) {B020}
- [x] T102 [US5] Run the `extract-python-behavior` skill on the `cache`, `site` and `private_files` modules, `_about.py` and the `__init__.py` files of the package, `cache` and `site`; it writes only under `behavior/` and deletes nothing; no source file changes. If the staged audit finds private terms under `behavior/**`, add an owner-reviewed path entry for it to `tools/history_audit.toml`. (FR-018, FR-023) {B020}
- [x] T103 [US5] (owner) Review every table; keep each `NEEDS REVIEW` note until the owner decides it; a code defect found is raised with `/gl-issue`, not fixed here. (FR-023, FR-025) {B020}
- [x] T104 [US5] For each row without a test, write the test first in a file that already meets the style; the red step is a local, uncommitted mutation of the module that the test must catch (recorded in the merge request); name the tests in the row's Tests column (the guard checks it). A test that fails on correct behavior marks a defect row: strict `xfail` with the `/gl-issue` number, row stays `NEEDS REVIEW`, no code is fixed. (FR-025, FR-030) {B020}
- [x] T105 [US5] Run the audit gate; present the commit; commit. (Owner) run `/gl-mr` for the merge request; merge; `/gl-sync`. {B020}

### Branch 013-021-behavior-tools (B021)

- [x] T106 [US5] Remove the 5 modules of `tools/` from `legacy_behavior.toml` (lower `maximum`); run the guard and see it name each missing file (red). (FR-024) {B021}
- [x] T107 [US5] Run the `extract-python-behavior` skill on the 5 modules of `tools/`; it writes only under `behavior/` and deletes nothing; no source file changes. If the staged audit finds private terms under `behavior/**`, add an owner-reviewed path entry for it to `tools/history_audit.toml`. (FR-018, FR-023) {B021}
- [x] T108 [US5] (owner) Review every table; keep each `NEEDS REVIEW` note until the owner decides it; a code defect found is raised with `/gl-issue`, not fixed here. (FR-023, FR-025) {B021}
- [x] T109 [US5] For each row without a test, write the test first in a file that already meets the style; the red step is a local, uncommitted mutation of the module that the test must catch (recorded in the merge request); name the tests in the row's Tests column (the guard checks it). A test that fails on correct behavior marks a defect row: strict `xfail` with the `/gl-issue` number, row stays `NEEDS REVIEW`, no code is fixed. (FR-025, FR-030) {B021}
- [x] T110 [US5] Run the audit gate; present the commit; commit. (Owner) run `/gl-mr` for the merge request; merge; `/gl-sync`. {B021}
- [x] T111 [US5] After B021: the guard passes with an empty `legacy_behavior.toml`; `ls behavior/src/aoc_framework behavior/tools` shows one file per in-scope module. (FR-023, FR-024)

## Phase 7: User Story 6, the transition is closed (P6)

**Goal**: strict guards, no transition notes, the constitution's transitional clause deleted, status Implemented, one audited mirror push. **Independent test**: no `legacy_*` file and no Transition table remain; each of seven mutations (wrong mark, wrong folder, missing docstring, missing label, missing annotation, missing behavior file, forbidden import in a BDD file) fails the right guard; the audit exits 0. Branches `013-022-close-out` (MR M22) and `013-023-record-close-out` (MR M23, after the mirror push).


### Branch 013-022-close-out (B022)

- [x] T112 [US6] Tests first: the guards fail while `legacy_style.toml`, `legacy_behavior.toml` or the Transition status table exist, and the constitution test fails while the transitional clause is present (FR-005, FR-029); see them fail. {B022}
- [x] T113 [US6] Delete the Transition status table from `PYTEST.md`, both legacy lists and the code that reads them (the guards become strict); delete the transitional clause from the constitution (version 4.0.1, Last Amended set; the Sync Impact Report goes into the commit text, never the file; `test_constitution.py` is updated to the new text and minimum version); confirm no blanket Ruff ignore of `ANN`, `D101`, `D102`, `D103` remains; update `CLAUDE.md`, `docs/README.md` and the README transition notes. (FR-029) {B022}
- [x] T114 [US6] Reconcile the collected-item count with SC-007 (2,742, minus 8, plus the new guards and behavior-row tests; list the additions); set the spec Status to Implemented; tick every task of this file through the close-out audit (the last owner-only steps are ticked by B023); no `CHANGELOG.md` entry, no package version change, no file under `src/aoc_framework` changed (check with `git diff --stat d1567be..HEAD -- src/aoc_framework CHANGELOG.md`, from the feature's base commit). (FR-029, FR-030) {B022}
- [x] T115 [US6] Run the seven mutation proofs one last time (wrong mark, wrong folder, missing docstring, missing label, missing annotation, missing behavior file, forbidden import in a BDD file); each fails the right guard; run the audit gate; present the commit `docs: close out feature 013`; commit. (Owner) run `/gl-mr` for MR M22; merge; `/gl-sync`. {B022}
- [x] T116 [US6] (owner) Run `uv run python -m tools.history_audit` on the merged `main` (status 0) and report the result. Done 2026-12-13 on `main` at the audited HEAD `63713d7d978c` (run by the assistant at the owner's instruction): 304 commits, 0 findings, 101 accepted occurrences, 0 stale entries, status 0.
- [x] T117 [US6] After the owner's report, check the preconditions of `docs/working-agreements.md` section 7 (`git fetch`, `main` equals `origin/main`, the audited HEAD is the pushed HEAD), then present the mirror push of `main` to the `github` remote (no new tag; never forced, nothing deleted); run it only after approval. (FR-031) Done 2026-12-13 after approval: `git push github refs/remotes/origin/main:refs/heads/main` fast-forwarded `2a868f0..63713d7` (52 commits, no tag); `github` `main` equals `origin/main`.

### Branch 013-023-record-close-out (B023)

- [x] T118 [US6] Tick the owner-only steps of this file (the final audit and the mirror push) from the owner's report, record the audited HEAD and the mirror date in the task file and in the specification Status line; no other file changes. This merge commit is not mirrored or fully audited until the next approved mirror push (accepted). Run the audit gate; present the commit `docs: record the close-out of feature 013`; commit. (Owner) run `/gl-mr` for MR M23; merge; `/gl-sync`. (FR-027, FR-029) {B023}

## Requirement coverage

Every functional requirement has at least one task: FR-001 to FR-006 in Phase 2 (branch B001); FR-007 to FR-013 in Phase 3 (B002 to B004); FR-014 to FR-019 in Phase 4 (B005 to B007; FR-018 also in B018 to B021 for `behavior/**`); FR-020 to FR-022 and FR-032 in Phase 5 (B008 to B016, the AST proof in each retrofit branch); FR-023 to FR-026 in Phase 6 (FR-026, the re-run of the skill after a module change, is a standing rule in `PYTEST.md` section 8 and a review item of every later branch); FR-027 (branches, one merge request each) and FR-028 (tests first, separate approvals) in the working rules and in the last task of every branch; FR-029 to FR-031 in Phase 7 (B022, B023).


## Success-criteria coverage

SC-001: B001 (the document guards). SC-002: B004 to B016 and B022 (the retrofit and the strict guards). SC-003: B017 to B021. SC-004: B007. SC-005: the audit gate that closes every branch. SC-006: the mutation proofs of B004, B007 and B022. SC-007: the counts rule and B022 (start 2,742 collected items, minus the 8 removed by B002, plus the new guards and the behavior-row tests). SC-008: the audit gate, the owner's audit and the 'no package change' check of B022.


## Dependencies

B001 first. B002 and B003 after B001 (any order); B004 after B002 and B003. B005 after B004; B006 after B005; B007 after B006. B008 after B004 and B007; B009 to B014 after B008 in any order; B015 after B007; B016 after B007. B017 after B015; B018 after B017, B011, B012, B013; B019 after B018; B020 after B017, B008, B009, B010; B021 after B017, B014. B022 after all; B023 last, after the owner's final audit and the mirror push.


## Parallel opportunities

Within a branch, test tasks on different files are marked [P]. Across branches the owner merges one at a time, so branches are taken in sequence; B009 to B014 and B018 to B021 may be prepared in any order within their dependencies. No branch is stacked on an unmerged branch unless the owner says so (`/gl-mr` warns).


## Implementation strategy

MVP is Phase 2 (User Story 1): the standard is adopted and referenced, the rest of the suite untouched. Then Phase 3 (the guards and the removal), Phase 4 (the restructure), and Phase 5 to 7 incrementally, each merge leaving the suite green. Stop after any merge request without leaving a half-state: every legacy entry is either present and listed or gone.

