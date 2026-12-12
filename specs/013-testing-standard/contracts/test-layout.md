# Contract: Test Layout

The target tree of `tests/` at close-out, and the placement of every BDD file.

## The tree

```text
tests/
├── conftest.py            root rule: the kind mark must agree with the place; stacking marks; --run-debug / --run-all
├── aoc_framework/         mirrors src/aoc_framework: <package>/<module>/{unit,integration}/   (no bdd/ folders)
├── tools/                 mirrors tools/: <module>/{unit,integration}/
├── bdd/                   the mark `bdd` is allowed only here
│   ├── conftest.py        registers the shared fixtures and autouse isolation fixtures from tests/support/; defines nothing
│   └── <NNN-slug>/        one folder per specification that has scenarios (001 to 006)
│       ├── conftest.py    registers the shared steps (star import from tests/support/steps/) this folder needs
│       ├── <topic>.feature
│       └── test_<topic>_bdd.py
├── support/               fixtures and doubles with __all__; isolation.py (autouse isolation fixtures); steps/ (step modules, no __all__)
└── infrastructure/        flat; mark `infrastructure`; one conftest; legacy_style.toml, legacy_behavior.toml (until close-out)
```

`tests/aoc` and `tests/utils` no longer exist. There is no `tests/src/`.

## Rules

1. A unit or integration test sits in `unit/` or `integration/` below its module folder; the mark matches the folder.
2. A BDD scenario sits in `tests/bdd/<NNN-slug>/`, in the folder of the specification that added its feature file; a feature file and its test file are side by side; `scenarios("<topic>.feature")` names the file without a path.
3. File names are unique within a spec folder (three `error_messages.feature` files land in three different folders).
4. A guard of the repository sits flat in `tests/infrastructure/`; helpers that only guards use sit beside them.
5. Shared fixtures are defined once in `tests/support/<module>.py` (with `__all__`); shared steps once in `tests/support/steps/<module>.py` (without `__all__`, registered by star import); the autouse isolation fixtures are registered for `tests/bdd`; a BDD step module never imports from a conftest. No two step modules registered in one conftest define the same step text.
6. Traceability: the `# Covers:` comment of each scenario is kept as written and is read against the spec of its folder.

## Mapping of the 35 feature files

Derived from the git history (`git log --follow --diff-filter=A` and the merge that added each file). 35 files: 001: 9, 002: 8, 003: 8, 004: 7, 005: 2, 006: 1.

### `tests/bdd/001-multi-user-support/` (9 files, 41 scenarios)

| Today (under `tests/aoc_framework/`) | Target (under the spec folder) | Scenarios | Covers |
|---|---|---|---|
| `users/_aocd/bdd/features/no_ambient_user.feature` | `no_ambient_user.feature`, `test_no_ambient_user_bdd.py` | 3 | FR-002 FR-018 US1-3 |
| `users/acquire/bdd/features/assisted_login.feature` | `assisted_login.feature`, `test_assisted_login_bdd.py` | 12 | FR-010 FR-011 FR-012 FR-013 FR-014 FR-015 FR-016 issue#2 SC-004 US3-1 US3-3 US3-4 US3-4a US3-5 US3-6 US3-7 US3-8 |
| `users/errors/bdd/features/error_messages.feature` | `error_messages.feature`, `test_error_messages_bdd.py` | 2 | FR-007 FR-010 US3-1 US3-2 |
| `users/models/bdd/features/separate_accounts.feature` | `separate_accounts.feature`, `test_separate_accounts_bdd.py` | 2 | FR-001 FR-003 SC-001 US1-1 US1-2 |
| `users/paths/bdd/features/runtime_data.feature` | `runtime_data.feature`, `test_runtime_data_bdd.py` | 3 | FR-005 FR-017 |
| `users/plain_browser/bdd/features/plain_browser_login.feature` | `plain_browser_login.feature`, `test_plain_browser_login_bdd.py` | 4 | edgecase"browsercannotstart" FR-011 FR-014 FR-016 FR-021 US3-10 US3-11 US3-9 |
| `users/redaction/bdd/features/token_secrecy.feature` | `token_secrecy.feature`, `test_token_secrecy_bdd.py` | 3 | FR-007 SC-002 US2-4 |
| `users/registry/bdd/features/manage_users.feature` | `manage_users.feature`, `test_manage_users_bdd.py` | 7 | FR-001 FR-002 FR-008 FR-009 FR-020 US1-3 US1-4 US2-1 US2-1a US2-3 |
| `users/store/bdd/features/token_file_safety.feature` | `token_file_safety.feature`, `test_token_file_safety_bdd.py` | 5 | FR-004 FR-005 FR-006 US2-1 US2-2 US2-5 |

### `tests/bdd/002-page-caching/` (8 files, 43 scenarios)

| Today (under `tests/aoc_framework/`) | Target (under the spec folder) | Scenarios | Covers |
|---|---|---|---|
| `cache/errors/bdd/features/error_messages.feature` | `error_messages.feature`, `test_error_messages_bdd.py` | 6 | FR-004 FR-010 FR-016 FR-017 FR-018 US1-7 |
| `cache/examples/bdd/features/shared_items.feature` | `shared_items.feature`, `test_shared_items_bdd.py` | 6 | FR-004 FR-005 FR-006 FR-007 FR-016 SC-003 SC-004 SC-005 US3-1 US3-2 US3-3 US3-4 US3-5 US3-7 |
| `cache/layout/bdd/features/layout_by_year.feature` | `layout_by_year.feature`, `test_layout_by_year_bdd.py` | 5 | FR-001 FR-002 FR-017 US1-1 US1-2 US1-3 US1-7 |
| `cache/pages/bdd/features/page_cleaning.feature` | `page_cleaning.feature`, `test_page_cleaning_bdd.py` | 5 | FR-004 FR-021 SC-008 US3-3 US3-6 US3-8 |
| `cache/puzzle/bdd/features/account_isolation.feature` | `account_isolation.feature`, `test_account_isolation_bdd.py` | 4 | FR-008 SC-002 US2-1 US2-2 US2-3 US2-4 |
| `cache/puzzle/bdd/features/cleanup_and_refresh.feature` | `cleanup_and_refresh.feature`, `test_cleanup_and_refresh_bdd.py` | 5 | FR-009 FR-010 FR-019 FR-021 US4-1 US4-2 US4-3 US4-4 |
| `cache/puzzle/bdd/features/puzzle_layout.feature` | `puzzle_layout.feature`, `test_puzzle_layout_bdd.py` | 7 | FR-001 FR-002 FR-012 FR-013 FR-014 FR-017 US1-1 US1-2 US1-3 US1-4 US1-5 US1-6 US1-7 |
| `private_files/bdd/features/private_writes.feature` | `private_writes.feature`, `test_private_writes_bdd.py` | 5 | feature001FR-006 FR-015 (cross-reference to 001 FR-006 kept) |

### `tests/bdd/003-site-interaction/` (8 files, 62 scenarios)

| Today (under `tests/aoc_framework/`) | Target (under the spec folder) | Scenarios | Covers |
|---|---|---|---|
| `site/errors/bdd/features/error_messages.feature` | `error_messages.feature`, `test_error_messages_bdd.py` | 1 | FR-021 |
| `site/gate/bdd/features/polite_requests.feature` | `polite_requests.feature`, `test_polite_requests_bdd.py` | 7 | FR-001 FR-003 SC-001 SC-002 US1-1 US1-10 US1-2 US1-3 US1-4 US1-5 |
| `site/identity/bdd/features/request_identity.feature` | `request_identity.feature`, `test_request_identity_bdd.py` | 6 | FR-001 FR-013 SC-001 |
| `site/policy/bdd/features/installed_policy.feature` | `installed_policy.feature`, `test_installed_policy_bdd.py` | 5 | FR-001 FR-002 FR-003 FR-023 |
| `site/settings/bdd/features/settings.feature` | `settings.feature`, `test_settings_bdd.py` | 13 | FR-004 FR-012 FR-023 FR-024 FR-025 US1-6 US1-7 US1-8 US1-9 US3-6 US3-7 |
| `site/submission/bdd/features/submit_answer.feature` | `submit_answer.feature`, `test_submit_answer_bdd.py` | 15 | Edgecase(requestfailure) FR-007 FR-008 FR-009 FR-010 FR-013 FR-014 FR-015 FR-016 FR-022 SC-007 US2-1 US2-10 US2-2 US2-3 US2-4 US2-5 US2-6 US2-7 US2-8 US2-9 |
| `site/submission/bdd/features/too_soon.feature` | `too_soon.feature`, `test_too_soon_bdd.py` | 10 | FR-010 FR-011 FR-012 FR-025 SC-006 US3-1 US3-2 US3-3 US3-4 US3-5 US3-6 US3-7 US3-8 |
| `site/unlock/bdd/features/locked_puzzles.feature` | `locked_puzzles.feature`, `test_locked_puzzles_bdd.py` | 5 | FR-005 FR-006 SC-003 US4-1 US4-2 US4-3 US4-4 US4-5 |

### `tests/bdd/004-account-identity/` (7 files, 50 scenarios)

| Today (under `tests/aoc_framework/`) | Target (under the spec folder) | Scenarios | Covers |
|---|---|---|---|
| `users/accounts/bdd/features/migration.feature` | `migration.feature`, `test_migration_bdd.py` | 3 | FR-026 US2-10 US2-9 |
| `users/acquire/bdd/features/sign_in.feature` | `sign_in.feature`, `test_sign_in_bdd.py` | 12 | FR-003 FR-005 FR-006 FR-009 FR-010 FR-011 FR-015 US1-1 US1-2 US1-3 US1-4 US1-5 US1-6 US1-7 US1-7a US1-8 US1-9 |
| `users/book/bdd/features/one_write.feature` | `one_write.feature`, `test_one_write_bdd.py` | 5 | edgecase:aninterruptedwrite FR-016 FR-018 FR-020 |
| `users/manual/bdd/features/enter_token.feature` | `enter_token.feature`, `test_enter_token_bdd.py` | 7 | FR-013 FR-014 FR-015 US3-1 US3-2 US3-3 US3-4 US3-5 US3-6 |
| `users/naming/bdd/features/derived_names.feature` | `derived_names.feature`, `test_derived_names_bdd.py` | 8 | edgecase:anameofsymbolsonly FR-002 FR-003 FR-004 FR-005 FR-006 US1-1 US1-2 US1-4 US1-5 |
| `users/registration/bdd/features/registration_decisions.feature` | `registration_decisions.feature`, `test_registration_decisions_bdd.py` | 7 | FR-005a FR-009 FR-010 FR-011 FR-011(anemptytokenisneverheld) US1-1 US1-3 US1-7 US1-7a |
| `users/registry/bdd/features/align_names.feature` | `align_names.feature`, `test_align_names_bdd.py` | 8 | FR-005 FR-007 FR-017 FR-018 FR-019 FR-020 FR-021 US2-1 US2-2 US2-3 US2-4 US2-5 US2-6 US2-7 US2-8 |

### `tests/bdd/005-installable-framework/` (2 files, 8 scenarios)

| Today (under `tests/aoc_framework/`) | Target (under the spec folder) | Scenarios | Covers |
|---|---|---|---|
| `_about/bdd/features/about.feature` | `about.feature`, `test_about_bdd.py` | 2 | FR-012 FR-014 FR-015 |
| `users/paths/bdd/features/data_folder_choice.feature` | `data_folder_choice.feature`, `test_data_folder_choice_bdd.py` | 6 | FR-018 FR-019 |

### `tests/bdd/006-publishable-foundations/` (1 files, 7 scenarios)

| Today (under `tests/aoc_framework/`) | Target (under the spec folder) | Scenarios | Covers |
|---|---|---|---|
| `site/repair/bdd/features/repair.feature` | `repair.feature`, `test_repair_bdd.py` | 7 | FR-007 FR-008 FR-009 FR-010 US3-1 US3-2 US3-3 US3-4 US3-5 US3-6 US3-7 |

## Checks

- `find tests -name '*.feature' | wc -l` is 35 before and after the move, and `pytest --collect-only -m bdd -q` lists the same scenarios.
- No `bdd/` folder remains below `tests/aoc_framework`.
- The boundary guard reports a forbidden import placed in a moved BDD file.
