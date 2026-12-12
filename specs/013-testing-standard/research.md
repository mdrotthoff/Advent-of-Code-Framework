# Research: The Testing Standard

Decisions that shape the design. Each has the decision, the reason and the alternatives rejected. Facts were read from the repository on 2026-12-12.

## R-01: The standard is one root document, referenced, not copied

- **Decision**: `PYTEST.md` at the repository root holds every testing rule that is not a constitutional principle. `CLAUDE.md` names it and keeps only runtime guidance (commands, what it does not say); constitution 4.0.0 Principle VIII points to it and keeps the rules that need a constitution (no network, test-first, parallel and random, the 90% gate, the exemption of `src/aoc` and `src/utils`).
- **Reason**: today the rules are in three places (constitution VIII, `CLAUDE.md` Testing, `local` notes) and drift; one document with references is DRY.
- **Rejected**: keep the rules in `CLAUDE.md` (it is meant to be short); put the whole standard in the constitution (every wording change would be an amendment with a version bump).

## R-02: Ratchet, not a big bang

- **Decision**: every rule that the existing tests do not meet arrives with a guard and a legacy list that only shrinks, or with a Ruff per-package ignore that is deleted one package at a time. The legacy lists are one TOML file per rule under `tests/infrastructure/` (until the folder merge, `tests/infra/`), one entry per path with a reason and the branch that removes it, and a recorded `maximum` that must equal the entry count. The guard fails for an unlisted violation, for a listed file that already complies, for a path that no longer exists, and for a count different from the maximum, so adding an entry is a visible, reviewed edit of two lines. Test files created after the guard exists must comply from the start.
- **Reason**: the retrofit touches 1,528 tests; each merge request must leave the whole suite green and stay reviewable (owner decision: one merge request per package).
- **Rejected**: one branch for everything (unreviewable); a baseline of failing tests with xfail (hides failures, breaks the coverage gate); per-test legacy entries (about 1,528 lines that change with every rename).

## R-03: Annotations and docstrings are ratcheted by Ruff itself

- **Decision**: replace the blanket `"tests/**"` ignores of `ANN`, `D101`, `D102` and `D103` by one ignore per package (`tests/aoc_framework/users/{store,…}/**` in three groups, `tests/aoc_framework/users/conftest.py`, `tests/aoc_framework/conftest.py`, `…/cache/**`, `…/site/**`, `…/_about/**`, `…/private_files/**`, `…/package/**`, `tests/tools/**`, `tests/repository/**`, `tests/infra/**`). A retrofit branch deletes the lines of its package. `tests/support` gets no ignore and is strict from creation; `tests/bdd` gets a transitional ignore for the moved files until its retrofit branch.
- **Reason**: Ruff already implements these rules with `select = ["ALL"]`; a custom scanner would duplicate it and could disagree with it.
- **Residual rule**: the per-package lines are complete only when `ruff check .` gives exactly the result it gives today; they include `tests/aoc_framework/conftest.py` (retrofit owner: the shared-support branch, which annotates what it moves) and any helper folder (`tests/aoc_framework/{cache,site}/support/`) that fails. `D101` joins `ANN`, `D102` and `D103`. A transitional `tests/bdd/**` line covers the moved BDD files until their retrofit branch deletes it.
- **Rejected**: a custom annotation scanner; `# noqa` comments per test (about 560 comments to remove later).

## R-04: Only what Ruff cannot check gets a custom guard

- **Decision**: the style guard checks, for every `test_*` function (and `async def`) of the in-scope trees, that it has a docstring and the labels `# Arrange`, `# Act` (or `# Act / Assert`) and `# Assert`, in that order. It uses `ast` for the functions and docstrings and `tokenize` for the comments, because the syntax tree drops comments. BDD step functions (decorated `given`, `when`, `then`) are not test functions: the guard checks their docstring only, Ruff checks their annotations, and no labels are required (spec clarification). `# Arrange` may be omitted only when `# Act` or `# Act / Assert` is the first comment of the body, so the guard can decide it. The 35 BDD test files contain no `def test_` (pytest-bdd generates the tests), so for `tests/bdd` the guard looks at steps.
- **Reason**: labels are comments; Ruff has no rule for them. The docstring check is repeated in the guard so that the legacy list covers both rules at once and the message names the test.
- **Rejected**: a regular expression over the text (breaks on strings and nested functions).

## R-05: Marks and the root rule

- **Decision**: `tests/conftest.py` is extended, not replaced: the set of kind marks gains `infrastructure`; the stacking marks `slow`, `debug`, `flaky` are allowed beside exactly one kind mark; the options `--run-debug` and `--run-all` are added by `pytest_addoption`, and `debug` tests are skipped in `pytest_collection_modifyitems` unless one is given. During the transition `bdd` is accepted under both the old module `bdd/` folders and `tests/bdd/`; the branch that moves the files removes the old allowance. Existing functions `expected_test_type` and `marker_rule_violation` stay and keep their tests in `tests/infra/unit/test_marker_rules.py`.
- **Reason**: the rule and its tests exist and work; a small extension keeps the diff reviewable.
- **Rejected**: an `xfail` strategy for tests in the wrong place; a plugin package (a new tool for 60 lines).

## R-06: Coverage scope and the removal of the example tests are one change

- **Decision**: `--cov=src` becomes `--cov=src/aoc_framework --cov=tools` and `[tool.coverage.run] source` becomes `["src/aoc_framework", "tools"]`, in the branch that deletes `tests/aoc` and `tests/utils`; the constitution and `CLAUDE.md` coverage wording is changed earlier, in the standard's branch (B001); B002 changes configuration only. A guard checks both. The two existing tests that pin the old scope, `tests/repository/unit/test_tooling_settings.py` (the `--cov=src --cov=tools` text and the `{"src", "tools"}` source set), are rewritten first (red), and the new guard checks only that `tests/aoc`, `tests/utils` and `tests/src` do not exist; B002 also changes the `pyproject.toml` comment and the stale `CLAUDE.md` lines that cite the removed trees (the coverage wording of the constitution and `CLAUDE.md` is B001's).
- **Reason**: the four test files are the only tests of `src/aoc` and `src/utils`; without the scope change the gate would count untested example code. Coverage today is 100% over `src` and `tools`.
- **Rejected**: keeping the tests until the sources are removed (the owner asked for their removal); leaving the scope as it is (the gate would fail).

## R-07: The folder merge and the BDD move are mechanical, with proofs

- **Decision**: `git mv` only (history is kept), then the smallest edit that restores each path; the collected test count and the BDD scenario count are compared before and after; each moved guard (marker rule, call sites, boundary scanner, no-token text) is mutation-tested once. `tests/repository/conftest.py` and the helper modules (`callsites.py`, `ci_reader.py`, `excluded_names.py`) move with the tests; the flat folder has one conftest because the 22 guards share its fixtures. The one-off script that performs the BDD move stays in `local/` and is not committed.
- **Reason**: a guard that moves can silently scan less; counts and mutations are cheap proofs.
- **Rejected**: copying then deleting (loses history); a committed migration tool (used once).

## R-08: Shared fixtures and steps go to `tests/support/`

- **Decision**: fixtures, fake drivers and doubles that more than one test tree uses are defined in `tests/support/<module>.py`, each with `__all__`, and registered in each conftest by import. Shared BDD steps live in `tests/support/steps/<module>.py` **without `__all__`** and are registered by a star import (`from tests.support.steps.<module> import *  # noqa: F403`) in the conftest of each spec folder that needs them. The autouse isolation fixtures (`aocd_state`, `quiet_policy` in `tests/aoc_framework/conftest.py`, `site_state` in `site/conftest.py`, `isolated_places` in `plain_browser/conftest.py`) are defined in `tests/support/isolation.py` and registered for `tests/bdd`. The two BDD conftests (`cache/puzzle/bdd`, `site/submission/bdd`) become `tests/support/steps/cache_puzzle.py` and `site_submission.py`, registered by the conftests of spec folders 002 and 003. Every moved definition is documented and annotated by the merge request that moves it, so `tests/support/**` is strict from creation. A BDD step module never imports from a conftest.
- **Reason**: conftest fixtures are visible only below their folder; after the move `tests/bdd/` is outside `tests/aoc_framework/`. A scratch project showed that a fixture re-exported from a conftest works under `--import-mode=importlib`, that a step re-exported by name or with `__all__` is **not found** (pytest-bdd registers it as an injected module attribute), and that a star import from a module without `__all__` works. An autouse fixture is never named by a test, so an inventory of "fixtures the BDD files use" misses it; without registration the moved scenarios would lose state isolation (they could read real data or create `config.json`). Today 29 of the 35 BDD files use fixtures of a parent conftest and 32 depend on some conftest; the inventory is built by tool, not from a number. Per-spec-folder conftests keep step names from colliding across specifications.
- **Autouse scope**: registering the four autouse fixtures for all of `tests/bdd` widens `isolated_places` (today only `plain_browser`) to every BDD scenario. This is intended: stricter isolation for every scenario, and one registration to guard.
- **Guards**: modules of fixtures must define `__all__`; modules of steps must not; the registered autouse set of `tests/bdd` must contain the old BDD scope's set; no two step modules registered in one conftest define the same step text; a mutation proof shows a moved step is still found.
- **Rejected**: a root `tests/conftest.py` holding everything (1,600 lines); duplicated BDD fixtures (DRY); registering steps by name.

## R-09: The boundary guard must see the BDD tests and the shared modules

- **Decision**: `tests/aoc_framework/package/scanning.py` scans `tests/aoc_framework` only, keeps its keys relative to that folder, accepts only files named `test_*` or `conftest.py`, and its `_analyze_tests` raises `ValueError` (`relative_to`) for a path outside the base. The BDD-move branch makes the scan roots `tests/aoc_framework`, `tests/bdd` and `tests/support`, accepts every `*.py` under `tests/support`, and computes keys relative to `tests/` (the 14 `TEST_EXCEPTIONS` keys in `allowlists.py` gain the prefix `aoc_framework/`, a reviewed edit of the one allow-list). The guard tests `test_real_tree_boundary.py`, `test_test_tree_boundary.py` and `test_boundary_scanner.py` and the recorded file count (161, 90% threshold) are updated in the same branch. Constitution Principle I's sentence names all three trees (amended in the standard's branch).
- **Reason**: otherwise the move would remove 37 files from a constitutional guard, and the moved fixture modules (`tests/support/*.py` are not named `test_*`) would never be scanned.
- **Proof**: a forbidden import placed in a moved BDD file **and** in a `tests/support` module is reported.
- **Rejected**: leaving the guard as it is (a hole); a second scanner (duplicate rules).

## R-10: Audit entries are added, never replaced

- **Decision**: `tools/history_audit.toml` keeps its accepted path entry `tests/repository/unit/test_project_file.py` (history still holds that path, and the audit runs with `--no-renames`, so a moved file counts as new lines at the new path) and gains `tests/infrastructure/test_project_file.py` in the folder-merge branch. The BDD-move branch adds an owner-reviewed private-term entry for `tests/bdd/004-account-identity/**`, where four feature files with private terms (33 hits) land; the behavior branches add `behavior/**` only if the staged audit finds terms. `PYTEST.md` uses invented names in its examples (the draft contains the owner's name), so it needs no entry. The staged audit runs on every commit and the probe-path checks of `test_audit_data_file.py` must still pass.
- **Reason**: the audit compares paths; an entry replaced instead of added leaves old-path findings unaccepted; an unchanged entry does not become stale because the old path stays matched.
- **Rejected**: replacing the entry (the audit would exit 1); leaving the BDD files without an entry (exit 1).

## R-11: Behavior files follow the tracked skill

- **Decision**: the writer is `.claude/skills/extract-python-behavior`, which includes `__init__.py`, writes only under `behavior/` and never deletes. The guard maps each in-scope module to `behavior/<source path without .py>.md`: 32 modules and 4 non-empty `__init__.py` of `src/aoc_framework` and 5 of `tools/` (41). Empty `__init__.py` files are skipped. The guard fails for a missing file and for an orphan file; its legacy list names modules not yet covered.
- **Reason**: the skill is already part of the repository; a mirror layout makes both directions checkable from the file system.
- **Rejected**: a hand-written behavior format (drift); checking only orphans (misses uncovered modules).

## R-12: No release, no package change

- **Decision**: feature 013 changes no file under `src/aoc_framework` and does not run `tools/release.py`; the close-out records the feature without a version bump, as the working agreements say for work on documents, tools and tests.
- **Reason**: nothing in the package changes; a bump would publish an identical wheel.
- **Rejected**: a 0.6.0 release for the sake of "each feature is a MINOR release" (the rule has an explicit exception).

## R-13: A mechanical proof that the retrofit changes no assertion

- **Decision**: each retrofit branch compares, for every test of its package, `ast.dump` of the function with docstring, annotations and labelled comments removed (comments are not in the tree), before and after, using a script kept in `local/`; the result (all identical, counts of tests compared) is quoted in the merge request (spec FR-032).
- **Reason**: an equal collected count and 100% coverage cannot see a changed expected value or a dropped `assert`; reading about 1,500 changed tests cannot be the only check.
- **Allowed differences**: a renamed test (compared under its mapped name), the one recorded fixture rename of the shared-support branch, `noqa` and `pyrefly: ignore` comments (not in the tree), repeated label cycles in one test; a body change that a type fix needs (`cast`, an `assert x is not None`) is listed in the merge request and reviewed. The comparison covers helpers and fixtures too.
- **Rejected**: counts and review only; a committed comparison tool (used for one feature; the guards already stay).

## R-14: The constitution carries a transitional clause (version 4.0.0)

- **Decision**: constitution 4.0.0 (MAJOR: Principle VIII's naming, coverage scope and layout are redefined) states the target and, until feature 013 closes, exempts every row still open in the Transition status table (legacy lists, per-package Ruff lines, old folders and coverage option, new trees until they exist); the close-out branch deletes the clause (4.0.1). The Sync Impact Report is in the commit text, never in the file (`test_constitution.py` fails on such a comment). The Arrange/Act/Assert exception sits beside Principle VI; the async rule names `infrastructure`. The amendment also changes the naming convention to `test_<callable>_<condition>_<expected>`, the coverage wording to `src/aoc_framework` and `tools/`, and Principle I's boundary sentence.
- **Reason**: Governance asks every merge request reviewer to verify compliance with the constitution; for 20 merge requests the target is not yet true, and the Transition table in `PYTEST.md` is not part of the constitution.
- **Rejected**: stating the target only (20 formally non-compliant merge requests).

## R-15: The red step of a behavior test, and defect rows

- **Decision**: a test written for existing behavior cannot fail on correct code, so the red step is a local, uncommitted mutation of the module that the test must catch (recorded in the merge request). A test that fails on correct behavior marks a defect: it becomes a strict `xfail` with the `/gl-issue` number, the row stays `NEEDS REVIEW`, and no code is fixed (spec FR-025, FR-030). Each row of a behavior file names its tests in a Tests column, which the guard checks.
- **Reason**: tests first still applies, package code may not change in this feature, and a red pipeline blocks the merge.
- **Rejected**: leaving defect rows untested (the defect would be invisible); fixing code inside a documentation feature.

## R-16: The gate uses the pinned tools

- **Decision**: besides the global Ruff and Pyrefly, the audit gate runs the versions pinned in `.gitlab-ci.yml` (`ruff@0.17.6`, `pyrefly@1.5.2`) through `uvx`, because the residual rule ("`ruff check .` gives today's result") is judged by the pipeline.
- **Reason**: a result that is green locally and red in the pipeline blocks the merge.

