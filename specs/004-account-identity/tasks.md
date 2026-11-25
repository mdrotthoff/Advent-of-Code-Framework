---

description: "Task list for feature 004 - account identity and sign-in"
---

# Tasks: Account Identity and Sign-In

**Input**: Design documents from `/specs/004-account-identity/`

**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/ (python-api.md, storage-format.md, errors.md), quickstart.md

**Tests**: REQUIRED. Constitution Principle VIII overrides the template's "tests optional" default: every implementation task is preceded by its test tasks.

**Organization**: Tasks are grouped by user story (US1 sign in, US2 align and list, US3 token entry), after a setup phase and a foundational phase (naming, the combined file, migration, store views, registration) that the stories share. Each task carries a commit-slice tag `{Cnn}`.

## Format: `[ID] [P?] [Story] Description {Cnn}`

- **[P]**: Can run in parallel (different files, no dependency on an incomplete task)
- **[Story]**: US1 to US3 (user-story phases only)
- **{Cnn}**: the commit that contains the task (see "Commit slices")

## Working rules (apply to every task)

- **Tests first**: write the test task(s), run them and see them fail (red), then write the code (green). A commit contains one slice's tests **and** code together, because pre-commit runs pytest. Tick a task's checkbox in the commit that finishes it.
- **Test layout**: `tests/framework/users/<module>/{unit,integration,bdd}/`; edits to existing tests stay in their current folders. Each test carries the mark matching its folder (`@pytest.mark.unit`, `@pytest.mark.integration`, `@pytest.mark.bdd`); BDD uses pytest-bdd with `bdd/features/*.feature` and a `# Covers:` comment per scenario.
- **No network, no real browser, no real prompt, no real waiting**: pytest-socket allows loopback only; browsers are the fake drivers and `fake_owner_of` of `tests/framework/users/conftest.py`; the hidden prompt is the injected `fake_prompt`; locks use short test timeouts; no test calls `time.sleep` for real.
- **Isolation**: every test uses its own `tmp_path` data folder (the existing `configured_data_dir` fixture); tests are safe under pytest-xdist and random order. Test data is made up (made-up tokens and accounts), never a real token or puzzle text.
- **Code rules (Principle VI)**: Ruff `select = ["ALL"]`, Pyrefly clean, full annotations, Google docstrings on every module, class and function, keyword-only parameters, DRY (reuse `exclusive_lock`, `write_private_atomic`, `ensure_private_dir`, `validate_name`, `AccountDetails`, `verify_token`, `TOKEN_FILTER`). No token in any log, message, error, repr or test output (at most the last four characters).
- **Source tree**: `src/framework/users/` gains `naming.py`, `registration.py`, `accounts.py`, `manual.py`; changes to `acquire.py`, `registry.py`, `store.py`, `models.py`, `errors.py`, `__init__.py`; and `src/framework/site/settings.py` (reads through the combined file). aocd is reached only through the gateway.
- **Constraints quoted from the design (use verbatim in code and tests)**: file `accounts.json` with `{"format": 1, "accounts": {"<name>": {"token", "provider", "account_name", "account_id", "wait_limit"?}}}`; lock file `.tokens.lock`; derived name `<provider>-<slug>` (providers github, google, twitter, reddit; slug from NFKD folded ASCII, lower case, runs of non `a-z0-9` become one hyphen, ends trimmed; empty or `unknown` becomes `account`), at most 32 characters, no trailing hyphen, suffix `-` plus the last 4 digits of the account id (growing) when a different verified account holds the name or the slug is `account`; registration results `Create`, `ReplaceToken`, `Adopt`, `RecordAccount`, `Refuse`; outcomes `CREATED`, `TOKEN_REPLACED`, `ADOPTED`; new errors `NameNotDerivableError`, `NeedsSignInError`, `NameInUseError`, `NoTokenEnteredError`.
- Every commit message and the merge request are presented for approval before they run (Principle VII). No branch is deleted. Nothing is pushed before the MR step.

## Commit slices

| Tag | Commit |
|-----|--------|
| C1 | `test(users): add the account-identity errors and test fixtures` |
| C2 | `feat(users): derive local names from accounts` |
| C3 | `feat(users): add the combined account file` |
| C4 | `feat(users): migrate the legacy files at the first read` |
| C5 | `refactor(users): serve tokens and accounts from the combined file` |
| C6 | `feat(users): decide registrations and change entries in one write` |
| C7 | `feat(users): sign in without typing a name` (US1) |
| C8 | `feat(users): list sign-in needs and align names` (US2) |
| C9 | `refactor(users): take add_user and replace_token off the public interface` (US2) |
| C10 | `feat(users): enter a token by hand` (US3) |
| C11 | `test(users): add per-module integration tests and guard tests` |
| C12 | `docs: document account identity and add its acceptance cases` |
| C13 | `docs: record the account identity acceptance results` (owner-run, after the owner reports) |

Task IDs are in dependency order within a phase; commit order is fixed by the tags.

---

## Phase 1: Setup (errors and shared test fixtures) {C1}

- [x] T001 [P] Write unit tests in `tests/framework/users/errors/unit/test_identity_errors.py`: `NameNotDerivableError(provider=)`, `NeedsSignInError(name=)`, `NameInUseError(name=, holder=)` and `NoTokenEnteredError()` derive from `UserError`, keep their keyword arguments in `details`, name the fix in the message, never contain a token, and survive pickling (`__reduce__`) {C1}
- [x] T002 Implement the four errors in `src/framework/users/errors.py` per `contracts/errors.md` and change the `UserExistsError` message so it no longer points to `replace_token` (it says to sign in with the account instead); update its existing test {C1}
- [x] T003 [P] Add fixtures to `tests/framework/users/conftest.py`: `legacy_files` (writes made-up `tokens.json` and `users.json` into the data folder and returns their paths and byte hashes), `read_accounts` (parses `accounts.json` for assertions), `fake_prompt` (a recorded, scripted replacement for `getpass.getpass`) {C1}

**Checkpoint**: the whole suite is green; the new errors and fixtures exist; nothing behaves differently yet.

---

## Phase 2: Foundational (naming, combined file, migration, views, registration) {C2 to C6}

**Purpose**: the pieces every story uses. Nothing here changes what the owner can do yet, except that the stored file becomes `accounts.json` in C5.

### Naming {C2}

- [x] T004 [P] Write unit tests in `tests/framework/users/naming/unit/test_naming.py`: table cases (`github`/`mdrotthoff` gives `github-mdrotthoff`; `google`/`David Rotthoff` gives `google-david-rotthoff`; accents fold (`José` to `jose`); runs of symbols become one hyphen; ends trimmed; symbols only, empty and `unknown` give `<provider>-account` plus the id suffix; a name over 32 characters is cut without a trailing hyphen; a held name gets `-` plus the last 4 id digits, growing by one digit until free, all digits when fewer than four, whole name still at most 32; an unsupported or `unknown` provider raises `NameNotDerivableError`) and hypothesis properties (always matches `NAME_PATTERN`, at most 32 characters, no trailing hyphen, deterministic, two different ids never give the same name inside one `taken` set) {C2}
- [x] T005 [P] Write integration tests in `tests/framework/users/naming/integration/test_naming_names.py`: every derived name for a list of made-up accounts passes `validate_name` and round-trips through a real `TokenStore` unchanged {C2}
- [x] T006 Implement `src/framework/users/naming.py` (`derive_name(*, details, taken=())`) per research R-04 {C2}

### The combined file {C3}

- [x] T007 [P] Write unit tests in `tests/framework/users/accounts/unit/test_accounts_file.py`: a valid file reads into entries; a missing file with no legacy files reads as empty and creates nothing; empty, unreadable, non-JSON, non-object, missing or wrong `format`, entry with a non-string field, non-digit id, unsupported provider, partial account fields (only some of the three), duplicate account ids, duplicate non-empty tokens, or a bad name each raise `DamagedTokenFileError` naming `accounts.json` and never its contents, leaving the file untouched; unknown entry keys are kept on rewrite; every token read is registered with `TOKEN_FILTER`; `repr` shows the path, never content {C3}
- [x] T008 [P] Write integration tests in `tests/framework/users/accounts/integration/test_accounts_file_io.py` with real files: the file is created 0600 in a 0700 folder; the write goes through a temporary file and an atomic replace (a failure injected after the temporary write leaves the old file byte-for-byte and no temporary file behind); the lock file is `.tokens.lock` {C3}
- [x] T009 Implement `src/framework/users/accounts.py` (`Entry`, `AccountsFile` with `read`, validation, `write`, `locked`; reuse `exclusive_lock`, `write_private_atomic`, `ensure_private_dir`) per `contracts/storage-format.md` {C3}

### Migration at the first read {C4}

- [x] T010 [P] Write unit tests in `tests/framework/users/accounts/unit/test_migration.py`: both legacy files become one combined file (names from `tokens.json`; account records and `wait_limit` attached by name; an account record with no token entry is not carried; an empty token is carried as an entry that needs sign-in); only one legacy file present works; no legacy file creates nothing; an existing `accounts.json` makes the legacy files ignored; a damaged legacy file raises `DamagedTokenFileError` and creates nothing; a read-back mismatch falls back to the legacy view without creating the file {C4}
- [x] T011 [P] Write integration tests in `tests/framework/users/accounts/integration/test_migration_io.py` with real files: the legacy files are byte-for-byte unchanged and not renamed or deleted (compare hashes before and after); the created file is 0600; a held lock (short test timeout) makes the read serve the legacy data and create nothing, and the next read after the lock is free creates it; a read-only folder falls back with one warning that names the file and shows no value; two threads reading for the first time (with `fast_thread_switching`) leave one complete valid file and neither fails; a second read changes nothing {C4}
- [x] T012 [P] Write BDD scenarios in `tests/framework/users/accounts/bdd/features/migration.feature` and `tests/framework/users/accounts/bdd/test_migration.py` for acceptance scenarios 9 and 10 of User Story 2 (the combined file is created from the two old files with the old files unchanged and kept; a damaged old file creates nothing; a held lock makes the read use the old files and retry at the next read) {C4}
- [x] T013 Implement the migration in `src/framework/users/accounts.py` per research R-03 (lock, re-check, build, atomic write, read back and compare, fallback) {C4}

### Stores become views over the combined file {C5}

- [x] T014 Adapt the existing tests that write or read the legacy files directly (find them with `grep -rln "tokens.json\|users.json" tests`, about 16 files, for example `tests/framework/users/store/**`, `tests/framework/users/registry/integration/test_token_file_failures.py`, `tests/framework/site/settings/**`, `tests/framework/cache/**/conftest.py`): they use `legacy_files`/`read_accounts` or `accounts.json`; damaged-file cases damage `accounts.json`; the intent of every test is unchanged {C5}
- [x] T015 [P] Write unit tests in `tests/framework/users/store/unit/test_store_views.py` against `accounts.json`: `TokenStore.names/token_for/add/replace/check_available/remove` and `AccountStore.get/set/record_verified/set_wait_limit/name_for_account/remove` behave as before (an entry without an account is a token-only entry; `wait_limit` survives a token replacement and an account re-record; removing an entry removes token and account together) {C5}
- [x] T016 [P] Write integration tests in `tests/framework/site/settings/integration/test_settings_migration.py` with real legacy files: the first `current_settings()` (the settings reader of feature 003) creates `accounts.json`, returns the same account wait limits as before, leaves the legacy files byte-for-byte unchanged, and a damaged legacy file gives the existing warning and the defaults {C5}
- [x] T017 Implement the views in `src/framework/users/store.py` (`TokenStore` and `AccountStore` over `AccountsFile`; the legacy file names stay as constants for the migration only), switch `registry.py`, `acquire.py`, `models.py` and `src/framework/site/settings.py` (the wait limits are read through the combined view; the damaged-file warning names `accounts.json`); the whole existing suite passes against the combined file {C5}

### Registration decisions and one-write operations {C6}

- [x] T018 [P] Write unit tests in `tests/framework/users/registration/unit/test_plan_registration.py` (pure, table-driven): new account gives `Create(derived name)`; account registered with the same token or an empty token gives `ReplaceToken(existing name)`; account registered and the token held by a different name gives `Refuse(DuplicateTokenError)`; account not registered and a never-verified entry holds the token gives `Adopt(old, derived)` (or `RecordAccount` when the names are equal); a verified entry holds the token gives `Refuse(DuplicateTokenError)`; the derived name used by a different never-verified entry gives `Refuse(NameInUseError)` (no suffix, FR-005a); a different verified account holding the derived name gives the suffixed name; an unusable provider gives `Refuse(NameNotDerivableError)`; an empty token is never held (two token-less entries do not conflict, and an empty token never matches a verified token) {C6}
- [x] T019 [P] Write unit and integration tests in `tests/framework/users/book/unit/test_account_book.py` and `tests/framework/users/book/integration/test_account_book_io.py`: `register` applies each plan result with exactly one write (a spy counts writes); `rename` moves the whole entry including `wait_limit`, the old name is gone; `remove_entry` removes token and account together; a write that fails leaves the file bytes unchanged; a lock timeout changes nothing and raises `LockTimeoutError`; two threads registering different accounts both end present; the same account registered twice leaves one entry {C6}
- [x] T020 [P] Write integration tests in `tests/framework/users/registration/integration/test_plan_applied.py` with real files: each result kind (`Create`, `ReplaceToken`, `Adopt`, `RecordAccount`, `Refuse`) produced by `plan_registration` over entries read from a real combined file and applied through `AccountBook`, giving the expected file or a byte-for-byte unchanged one {C6}
- [x] T021 Implement `src/framework/users/registration.py` (`plan_registration`, the plan result types, `Registration`, `Outcome`, `AlignResult`) and, in `src/framework/users/book.py` (not `accounts.py`, to avoid a circular import), `AccountBook` per research R-05; `NameInUseError` takes only `name` {C6}

**Checkpoint**: names can be derived, the combined file is read, migrated and written atomically, the existing suite passes against it, and a registration is decided and applied in one write. No new public function exists yet.

---

## Phase 3: User Story 1 - Register an account by signing in (Priority: P1) 🎯 MVP {C7}

**Goal**: sign in without typing a name; the account is created only after verification, under its derived name; signing in again with a known account replaces its token.

**Independent Test**: with the fake driver and `fake_owner_of`, sign in as accounts at each provider and see each created under its derived name with details recorded and no unverified entry; sign in again with the same account and see one entry with a replaced token.

### Tests for User Story 1 (write first, confirm they fail)

- [x] T022 [P] [US1] Write BDD scenarios in `tests/framework/users/acquire/bdd/features/sign_in.feature` and `tests/framework/users/acquire/bdd/test_sign_in.py` for acceptance scenarios 1 to 9 of User Story 1: new GitHub account, Google display name, same account again under its legacy name, collision suffix, unsupported provider stores nothing, window closed or timeout stores nothing and the profile is cleaned, token held by a different verified entry refused, adoption of a never-verified entry that holds the token (7a), no terminal or no display opens nothing, no browser in any other operation {C7}
- [x] T023 [P] [US1] Write unit tests in `tests/framework/users/acquire/unit/test_sign_in.py` (and adapt `test_login_flow.py`, `test_preconditions.py`, `test_account_rule.py`): the shared `collect_session` keeps the preconditions, wait, timeout, closed-window and cleanup behaviour of the current flow; `sign_in` returns a `Registration` with the outcome, derives the name, registers the token with `TOKEN_FILTER` before verification, checks the terminal and display before any browser, stores nothing on every refusal, and shows no token in the result, `repr`, exception text or logs (`caplog`, `capsys`); `refresh_token` of a never-verified entry records the account under its existing name with no rename {C7}
- [x] T024 [P] [US1] Write integration tests in `tests/framework/users/acquire/integration/test_sign_in_integration.py` with real stores, a fake driver and `fake_owner_of`: accounts at two providers, the same account again, a name collision with a different verified account, an adopted entry, and `refresh_token` of an existing account storing token and account in one write {C7}

### Implementation for User Story 1

- [x] T025 [US1] Implement in `src/framework/users/acquire.py`: extract `collect_session` from the current `refresh_token` body (preconditions, opening line, wait for the cookie, close), add `sign_in(*, login_timeout, poll_interval, driver_factory, sleep, owner_of)` that verifies, calls `plan_registration` and applies it with `AccountBook.register`, and make `refresh_token` finish with one `AccountBook` write; behaviour of `refresh_token` unchanged {C7}
- [x] T026 [US1] Export `sign_in`, `Registration`, `Outcome`, `derive_name`, `NameNotDerivableError`, `NeedsSignInError`, `NameInUseError`, `NoTokenEnteredError` from `src/framework/users/__init__.py` and update the public-API test's expected names {C7}

**Checkpoint**: US1 is demonstrable on its own (the MVP): sign-in creates accounts under derived names.

---

## Phase 4: User Story 2 - Keep names matching their accounts (Priority: P2) {C8, C9}

**Goal**: listing shows which entries need sign-in or no longer match; an explicit request renames one entry; the two legacy-creating functions leave the public interface.

**Independent Test**: with entries `uat-a` (verified GitHub) and `uat-b` (verified Reddit), list shows both as not matching; align each; the new names work, the old are unknown, wait limits and cached data are unchanged.

### Tests for User Story 2 (write first, confirm they fail) {C8}

- [x] T027 [P] [US2] Write BDD scenarios in `tests/framework/users/registry/bdd/features/align_names.feature` and `tests/framework/users/registry/bdd/test_align_names.py` for acceptance scenarios 1 to 8 of User Story 2 (mismatch shown, align renames, already matches, provider rename leaves the name, name held by another verified account gets the suffix, never-verified entry needs sign-in and can be removed, unknown name lists known names, lock timeout changes nothing) {C8}
- [x] T028 [P] [US2] Write unit tests in `tests/framework/users/registry/unit/test_list_and_align.py`: `UserSummary.needs_sign_in` and `matches_account` for each entry kind; `align_user_name` outcomes (`changed=True`, `changed=False`, `UnknownUserError`, `NeedsSignInError`, `NameInUseError`) and that nothing is written on a refusal {C8}
- [x] T029 [P] [US2] Write integration tests in `tests/framework/users/registry/integration/test_align_in_use.py` with real stores: align moves the whole entry in one write, carries `wait_limit`, leaves a made-up cached folder under the account id byte-for-byte unchanged, survives two threads aligning different entries, and a held lock gives `LockTimeoutError` and no change {C8}

### Implementation for User Story 2 {C8}

- [x] T030 [US2] Implement `list_users` fields and `align_user_name` in `src/framework/users/registry.py` (uses `derive_name`, `AccountBook.rename`); export `align_user_name` and `AlignResult` {C8}

### Public interface {C9}

- [x] T031 [P] [US2] Update `tests/framework/users/public_api/unit/test_public_api.py`: `framework.users` exports the new names and no longer exports `add_user` or `replace_token`; `framework.users.registry` still defines them (internal, for tests and the stores); every public function takes keyword-only parameters (source inspection, since annotations are lazy) {C9}
- [x] T032 [US2] Remove `add_user` and `replace_token` from `src/framework/users/__init__.py` and `__all__` and mark them internal in their `registry.py` docstrings (no test file needed an import change: they already import both from `framework.users.registry`); all existing tests pass unchanged {C9}

**Checkpoint**: US1 and US2 work; the public interface matches FR-008.

---

## Phase 5: User Story 3 - Enter a token by hand (Priority: P3) {C10}

**Goal**: on a machine with no display or no Firefox, paste a token into a hidden prompt; it is verified, then registered exactly as a sign-in.

**Independent Test**: with `fake_prompt` and `fake_owner_of`, enter a live token and see the account created under its derived name; enter dead, foreign or empty tokens and see nothing stored and no token anywhere.

### Tests for User Story 3 (write first, confirm they fail)

- [x] T033 [P] [US3] Write BDD scenarios in `tests/framework/users/manual/bdd/features/enter_token.feature` and `tests/framework/users/manual/bdd/test_enter_token.py` for acceptance scenarios 1 to 6 of User Story 3 {C10}
- [x] T034 [P] [US3] Write unit tests in `tests/framework/users/manual/unit/test_enter_token.py`: the terminal check happens before the prompt is called; whitespace and a trailing newline are stripped; an empty or whitespace-only value raises `NoTokenEnteredError` and stores nothing; the token is registered with `TOKEN_FILTER` before verification; dead and unverifiable tokens store nothing; `Registration` outcomes `CREATED`, `TOKEN_REPLACED`, `ADOPTED`; the token never appears in the result, `repr`, exceptions, logs or captured output, and no parameter, argument list or environment value carries it {C10}
- [x] T035 [P] [US3] Write integration tests in `tests/framework/users/manual/integration/test_enter_token_integration.py` with real stores and `fake_owner_of`: create, replace, adopt, refused duplicate {C10}

### Implementation for User Story 3

- [x] T036 [US3] Implement `src/framework/users/manual.py` (`enter_token(*, prompt=getpass.getpass, owner_of=aocd_get_owner)`) using the shared registration path; export it from `__init__.py` and extend the public-API test {C10}

**Checkpoint**: all three stories work independently.

---

## Phase 6: Acceptance and Polish

### Per-module tests and guards (Principle VIII) {C11}

- [x] T037 [P] Check that each new module (`naming`, `registration`, `accounts`, `manual`) has `unit/`, `integration/` and `bdd/` tests (BDD for the framework modules where scenarios exist) (this is a check only, the tests were written in their own slices) and that coverage stays at or above 90% (it was 100% before); result: `naming`, `registration` and `book` gained BDD features (derived names, registration decisions, one atomic write), `accounts` and `manual` already had them, and `legacy` and `store_core` intentionally have none of their own (their behaviour is feature 001's file validation, covered by the `store/bdd` scenarios) {C11}
- [x] T038 [P] Write guard tests in `tests/framework/users/accounts/unit/test_single_file_owner.py`: no module other than `accounts.py` (and the legacy constants in `store.py`) opens `accounts.json`, `tokens.json` or `users.json`; nothing in `src/` writes either legacy file; `framework.users` has no `default_user` or ambient-user path {C11}

### Verification (no commit of its own)

- [x] T039 Run the whole suite and the gates: `uv run pytest`, `ruff check .`, `ruff format --check .`, `pyrefly check`; fix anything that fails in the slice that caused it
- [x] T040 Run mutation checks with a driver script in the session scratchpad that applies one mutant at a time, always restores the files and compares bytes: naming (no cut, no suffix growth, `account` rule removed, no ASCII fold), registration (each `Refuse` removed, adopt branch removed, FR-005a name-in-use check removed), migration (no re-check, legacy file modified, orphan carried, file created when the lock timed out), file (non-atomic replace, mode left open), rename (old name left behind, `wait_limit` dropped), hidden prompt (token logged); every mutant must be caught; mutants that could reach a browser, a real sleep or the real prompt run with recorders and no-ops

### Documentation {C12}

- [x] T041 [P] Update `README.md` "Multi-user support": accounts not people, derived names, `sign_in`, `enter_token`, `align_user_name`, `list_users` fields, the combined file, the automatic migration and the backup, PowerShell 7 examples {C12}
- [x] T042 [P] Add the "Superseded by feature 004" notes (history kept) to `specs/001-multi-user-support/spec.md` (the add-name-first rule, add/replace never contact the site, "users" meaning people) and `specs/001-multi-user-support/contracts/storage-format.md` (two files replaced by `accounts.json`) {C12}
- [x] T043 [P] Add a note to `specs/003-site-interaction/contracts/config-format.md` that the account's `wait_limit` now lives in `accounts.json`; leave the signed-off Run 4 steps of UAT-44 and UAT-45 in `docs/user-acceptance-testing.md` as history and add under them the note "valid before feature 004 (they edit `users.json`, which is ignored once `accounts.json` exists)"; the equivalent steps for `accounts.json` become Run 5 cases (T045) {C12}
- [x] T044 [P] Update the Multi-user lines of `CLAUDE.md` (sign in or enter a token creates the account; names derived; `add_user` and `replace_token` internal) {C12}
- [x] T045 Add Run 5 acceptance cases to `docs/user-acceptance-testing.md` (UAT-48 to UAT-58), Bash commands (the owner's choice for this run), results left empty: migration at the first read (hashes of the legacy files unchanged, modes, entries present); align `uat-a` and `uat-b`; sign-in with GitHub, with Reddit and with Google (derived names); the same account again replaces the token; closing the window early stores nothing, the temporary profile is removed and nothing is left running (the intent of UAT-22 and UAT-23); token entry through the hidden prompt; list marks needs sign-in and mismatch; the wait-limit settings still work after the migration (UAT-44 and UAT-45 intent); no token anywhere (the intent of UAT-25 and UAT-26) {C12}

### Owner acceptance and merge {C13}

- [x] T046 Owner runs the Run 5 cases and reports the outcomes (the assistant never marks Pass)
- [x] T047 Record the Run 5 results and run-table row from the owner's reports only; mark the Run 2 rows UAT-22 to UAT-26 "Superseded by Run 5" from the owner's stated decision (never Pass); the Run 2 and Run 5 sign-offs are the owner's {C13}
- [x] T048 `/gl-mr` (owner-invoked) after the title, description and target are approved; the owner merges in GitLab; `/gl-sync` afterwards
- [x] T049 Close-out docs: specs Status to Implemented, `local/to-do.md` (TODO-018, TODO-026, TODO-006 to Done), the memory and handoff notes {C13}

---

## Requirement coverage

| Requirement | Tasks |
|-------------|-------|
| FR-001 | T041, T042, T044 |
| FR-002 | T004, T005, T006 |
| FR-003 | T004, T006 |
| FR-004 | T004, T005, T006 |
| FR-005 | T004, T018, T021 |
| FR-005a | T018, T021, T022 |
| FR-006 | T004, T006, T018, T022 |
| FR-007 | T027, T028, T030 |
| FR-008 | T031, T032, T022 |
| FR-009 | T022, T023, T024, T025 |
| FR-010 | T018, T020, T022, T024 |
| FR-011 | T018, T019, T020, T021, T022 |
| FR-012 | T023, T025 |
| FR-013 | T033, T034, T035, T036 |
| FR-014 | T033, T034, T036 |
| FR-015 | T022, T023, T033, T034 |
| FR-016 | T007, T008, T009, T019, T021 |
| FR-017 | T027, T028, T030 |
| FR-018 | T019, T028, T029, T030 |
| FR-019 | T027, T028, T030 |
| FR-020 | T019, T029 |
| FR-021 | T010, T028, T030 |
| FR-022 | T014, T038 |
| FR-023 | T008, T011, T038 |
| FR-024 | T003 and every test task |
| FR-025 | T042 |
| FR-026 | T010, T011, T012, T013, T016 |

| Success criterion | Tasks |
|-------------------|-------|
| SC-001 | T004, T005, T022, T024 |
| SC-002 | T019, T023 |
| SC-003 | T004, T005 |
| SC-004 | T022, T024 |
| SC-005 | T029 |
| SC-006 | T023, T034, T040 |
| SC-007 | T046 |
| SC-008 | T010, T011, T012, T016 |
| SC-009 | T039 |

## Edge-case coverage

| Edge case (spec) | Tasks |
|------------------|-------|
| Symbols-only, non-Latin or empty account name; `unknown` account name | T004 |
| Provider unknown or unsupported | T004, T018, T022 |
| Very long account name; suffix cut; suffix collision | T004 |
| Same account name at two providers | T004 |
| Legacy name keeps working until aligned | T014, T022, T027 |
| Entry with no verified account | T010, T028, T030 |
| Damaged or missing combined or legacy file | T007, T010, T011 |
| Interrupted rename or creation | T008, T019 |
| Token held by a never-verified entry (adopt; conflict) | T018, T022, T024 |
| Derived name used by a never-verified entry | T018, T028 |
| Empty or whitespace token; pasted whitespace | T034 |
| Site unreachable or token dead while verifying | T023, T034 |
| Empty token on a legacy entry (never held) | T018 |
| Account record with no token entry (not carried) | T010, T011 |
| Settings read triggers the migration | T016 |
| Refresh of a never-verified entry | T023 |

---

## Dependencies & Execution Order

- **Phase 1 (Setup)**: T001 to T003 first (errors and fixtures for everything else).
- **Phase 2 (Foundational)**: naming (T004 to T006) and the combined file (T007 to T009) are independent of each other; migration (T010 to T013) needs the file; the views (T014 to T017) need the migration; registration (T018 to T021) needs naming and the views. Blocks every story.
- **Phase 3 (US1)** needs Phase 2; it delivers the MVP. **Phase 4 (US2)** needs `AccountBook.rename`, `derive_name` and the exports of C7 (T026). **Phase 5 (US3)** needs the shared registration path of C7.
- **Phase 6**: guards and per-module tests (T037, T038) after all implementation; verification T039 and T040 after them; docs after the API is final; T046 to T049 are the owner's steps and the close-out.

```text
T001..T003 -> T004..T006 , T007..T009 -> T010..T013 -> T014..T017 -> T018..T021
T021 -> T022..T026 (US1) -> T027..T030 -> T031..T032 (US2) -> T033..T036 (US3)
T036 -> T037, T038 -> T039 -> T040 -> T041..T045 -> T046 -> T047 -> T048 -> T049
```

### Parallel opportunities

- T004 and T005, and T007 and T008 (separate test files, after T001 to T003); their implementations follow in order.
- T010 and T011; T015 with T014 only after the migration exists.
- T022, T023, T024 (three test files), T027 to T029, T033 to T035.
- T041 to T044 (four documents).

## Implementation Strategy

1. **MVP**: C1 to C7 (setup, foundations, sign-in). After C7 the owner can already create accounts under derived names; stop and verify there if desired.
2. **Then** C8 and C9 (align and the public interface; this migrates `uat-a` and `uat-b`), then C10 (token entry), C11 to C12 (guards, documents), then the owner's acceptance (C13).
3. Each slice is planned and approved before it starts; each commit message is approved before it runs; mutation checks (T040) run before the documentation slice.

## Notes

- 49 tasks, 13 commit slices; every task lists exact file paths; tests precede code in every slice.
- The 22 test files that use `add_user` and the 11 that use `replace_token` change by one import line each (T032); the files naming the legacy file names change in T014.
