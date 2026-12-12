# Research: The Testing Standard

Decisions that shape the design. Each has the decision, the reason and the alternatives rejected. Facts were read from the repository on 2026-12-12.

## R-01: The standard is one root document, referenced, not copied

- **Decision**: `PYTEST.md` at the repository root holds every testing rule that is not a constitutional principle. `CLAUDE.md` names it and keeps only runtime guidance (commands, what it does not say); constitution 3.4.0 Principle VIII points to it and keeps the rules that need a constitution (no network, test-first, parallel and random, the 90% gate, the exemption of `src/aoc` and `src/utils`).
- **Reason**: today the rules are in three places (constitution VIII, `CLAUDE.md` Testing, `local` notes) and drift; one document with references is DRY.
- **Rejected**: keep the rules in `CLAUDE.md` (it is meant to be short); put the whole standard in the constitution (every wording change would be an amendment with a version bump).

## R-02: Ratchet, not a big bang

- **Decision**: every rule that the existing tests do not meet arrives with a guard and a legacy list that only shrinks, or with a Ruff per-package ignore that is deleted one package at a time. The legacy lists are one TOML file per rule under `tests/infrastructure/`, one entry per path with a reason and the branch that removes it. The guard fails for an unlisted violation, for a listed file that already complies, and (for the style list) for a path that no longer exists.
- **Reason**: the retrofit touches about 1,535 tests; each merge request must leave the whole suite green and stay reviewable (owner decision: one merge request per package).
- **Rejected**: one branch for everything (unreviewable); a baseline of failing tests with xfail (hides failures, breaks the coverage gate); per-test legacy entries (about 1,535 lines that change with every rename).

## R-03: Annotations and docstrings are ratcheted by Ruff itself

- **Decision**: replace the blanket `"tests/**"` ignores of `ANN`, `D102` and `D103` by one ignore per package (`tests/aoc_framework/users/**`, `…/cache/**`, `…/site/**`, `…/_about/**`, `…/private_files/**`, `…/package/**`, `tests/tools/**`, `tests/repository/**`, `tests/infra/**`). A retrofit branch deletes the lines of its package. New folders (`tests/support`, `tests/bdd`) get no ignore, so they are strict from the start.
- **Reason**: Ruff already implements these rules with `select = ["ALL"]`; a custom scanner would duplicate it and could disagree with it.
- **Rejected**: a custom annotation scanner; `# noqa` comments per test (about 560 comments to remove later).

## R-04: Only what Ruff cannot check gets a custom guard

- **Decision**: the style guard checks, for every `test_*` function (and `async def`) of the in-scope trees, that it has a docstring and the labels `# Arrange`, `# Act` (or `# Act / Assert`) and `# Assert`, in that order. It uses `ast` for the functions and docstrings and `tokenize` for the comments, because the syntax tree drops comments. BDD step functions are not test functions and are only checked by Ruff (spec clarification).
- **Reason**: labels are comments; Ruff has no rule for them. The docstring check is repeated in the guard so that the legacy list covers both rules at once and the message names the test.
- **Rejected**: a regular expression over the text (breaks on strings and nested functions).

## R-05: Marks and the root rule

- **Decision**: `tests/conftest.py` is extended, not replaced: the set of kind marks gains `infrastructure`; the stacking marks `slow`, `debug`, `flaky` are allowed beside exactly one kind mark; the options `--run-debug` and `--run-all` are added by `pytest_addoption`, and `debug` tests are skipped in `pytest_collection_modifyitems` unless one is given. During the transition `bdd` is accepted under both the old module `bdd/` folders and `tests/bdd/`; the branch that moves the files removes the old allowance. Existing functions `expected_test_type` and `marker_rule_violation` stay and keep their tests in `tests/infra/unit/test_marker_rules.py`.
- **Reason**: the rule and its tests exist and work; a small extension keeps the diff reviewable.
- **Rejected**: an `xfail` strategy for tests in the wrong place; a plugin package (a new tool for 60 lines).

## R-06: Coverage scope and the removal of the example tests are one change

- **Decision**: `--cov=src` becomes `--cov=src/aoc_framework --cov=tools` and `[tool.coverage.run] source` becomes `["src/aoc_framework", "tools"]`, in the branch that deletes `tests/aoc` and `tests/utils`. A guard checks both.
- **Reason**: the four test files are the only tests of `src/aoc` and `src/utils`; without the scope change the gate would count untested example code. Coverage today is 100% over `src` and `tools`.
- **Rejected**: keeping the tests until the sources are removed (the owner asked for their removal); leaving the scope as it is (the gate would fail).

## R-07: The folder merge and the BDD move are mechanical, with proofs

- **Decision**: `git mv` only (history is kept), then the smallest edit that restores each path; the collected test count and the BDD scenario count are compared before and after; each moved guard (marker rule, call sites, boundary scanner, no-token text) is mutation-tested once. `tests/repository/conftest.py` and the helper modules (`callsites.py`, `ci_reader.py`, `excluded_names.py`) move with the tests; the flat folder has one conftest because the 22 guards share its fixtures. The one-off script that performs the BDD move stays in `local/` and is not committed.
- **Reason**: a guard that moves can silently scan less; counts and mutations are cheap proofs.
- **Rejected**: copying then deleting (loses history); a committed migration tool (used once).

## R-08: Shared fixtures go to `tests/support/`

- **Decision**: fixtures, fake drivers and doubles that more than one test tree uses are defined in `tests/support/<module>.py` and registered in each conftest by import and `__all__`. The old conftests keep their names and import the moved objects; nothing is copied. A BDD step module never imports from a conftest.
- **Reason**: conftest fixtures are visible only below their folder; after the move `tests/bdd/` is outside `tests/aoc_framework/`, and 26 of the 35 BDD test files use fixtures from `tests/aoc_framework/conftest.py` (1,175 lines) and `tests/aoc_framework/users/conftest.py` (467 lines). The examples verified for the draft standard showed that importing from a conftest fails under `--import-mode=importlib`.
- **Rejected**: a root `tests/conftest.py` holding all fixtures (1,600 lines); duplicated BDD fixtures (DRY).

## R-09: The boundary guard must see the BDD tests

- **Decision**: `tests/aoc_framework/package/scanning.py` scans `tests/aoc_framework` only (rules T1 and T2). The BDD-move branch makes its scan roots include `tests/bdd`, and checks the `TEST_EXCEPTIONS` keys in `allowlists.py` for paths under the old BDD folders. Proof: a forbidden import in a BDD file is reported.
- **Reason**: otherwise the move would remove 35 test files from a constitutional guard.
- **Rejected**: leaving the guard as it is (a hole).

## R-10: One audit entry moves

- **Decision**: `tools/history_audit.toml` has an accepted path entry `tests/repository/unit/test_project_file.py`; the folder-merge branch changes it to `tests/infrastructure/test_project_file.py` as a reviewed entry, and the staged audit is run on every commit to see any other finding.
- **Reason**: the audit compares paths; an unchanged entry becomes stale and the new path becomes a finding.
- **Rejected**: leaving it (the audit would exit 1).

## R-11: Behavior files follow the tracked skill

- **Decision**: the writer is `.claude/skills/extract-python-behavior`, which includes `__init__.py`, writes only under `behavior/` and never deletes. The guard maps each in-scope module to `behavior/<source path without .py>.md`: 32 modules and 4 non-empty `__init__.py` of `src/aoc_framework` and 5 of `tools/` (41). Empty `__init__.py` files are skipped. The guard fails for a missing file and for an orphan file; its legacy list names modules not yet covered.
- **Reason**: the skill is already part of the repository; a mirror layout makes both directions checkable from the file system.
- **Rejected**: a hand-written behavior format (drift); checking only orphans (misses uncovered modules).

## R-12: No release, no package change

- **Decision**: feature 013 changes no file under `src/aoc_framework` and does not run `tools/release.py`; the close-out records the feature without a version bump, as the working agreements say for work on documents, tools and tests.
- **Reason**: nothing in the package changes; a bump would publish an identical wheel.
- **Rejected**: a 0.6.0 release for the sake of "each feature is a MINOR release" (the rule has an explicit exception).
