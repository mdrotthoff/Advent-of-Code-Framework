---

description: "Task list for feature 001 - multi-user support"
---

# Tasks: Multi-User Support

**Input**: Design documents from `/specs/001-multi-user-support/`

**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/ (python-api.md, storage-format.md, errors.md), quickstart.md

**Tests**: REQUIRED. Constitution v1.2.0 Principle VIII overrides the template's "tests optional" default: every implementation task is preceded by its test tasks.

**Organization**: Tasks are grouped by user story. Each task carries a commit-slice tag `{Cnn}` naming the planned commit it belongs to.

## Format: `[ID] [P?] [Story] Description {Cnn}`

- **[P]**: Can run in parallel (different files, no dependency on an incomplete task)
- **[Story]**: US1, US2, or US3 (user-story phases only)
- **{Cnn}**: the commit that contains the task (see "Commit slices")

## Working rules (apply to every task)

- **Tests first**: write the test task(s), run them and see them fail (red), then write the code (green). A commit contains one slice's tests **and** code together, because pre-commit runs pytest. The single exception is BDD (`{C13}`): `.feature` files and step modules are authored last, after the code exists, because pre-commit blocks failing tests; unit and integration tests stay red-first.
- **Test layout**: `tests/framework/users/<module>/{unit,integration,bdd}/`; each test carries the mark matching its folder (`@pytest.mark.unit`, `@pytest.mark.integration`, `@pytest.mark.bdd`); `.feature` files live in `bdd/features/` beside their step modules and each scenario cites the spec requirement it covers. No `__init__.py` files in `tests/`.
- **No network**: pytest-socket allows loopback only. Owner lookups use an injected `owner_of`; puzzle fetches use a loopback `pytest-httpserver` with `aocd.models.URL` monkeypatched; the browser is a fake driver. Never use a real token, real puzzle text, or a real browser in automated tests.
- **Isolation**: every test uses its own `tmp_path` and ephemeral loopback ports, and the aocd global-state fixture (T003) restores environment variables, module constants, `User._token2id`, and logger filters, so tests are xdist and random-order safe.
- **Code rules (Principle VI)**: Ruff `select = ["ALL"]`, Pyrefly clean, full type annotations, Google docstrings on every module, class, and function, keyword-only parameters, DRY. No token ever appears in logs, `repr`, errors, output, or any file except `aoc-data/tokens.json`.
- **Source tree**: `src/framework/users/` (`_aocd.py`, `errors.py`, `redaction.py`, `paths.py`, `store.py`, `models.py`, `registry.py`, `acquire.py`, `__init__.py`).
- Every commit message and the merge request are presented for approval before they run (Principle VII). No branch is deleted. Nothing is pushed before the MR step.

## Commit slices

| Tag | Commit |
|-----|--------|
| C5 | `docs: amend constitution to v1.3.0 (approve selenium)` |
| C6 | `build: add selenium dependency` |
| C7 | `feat(users): add errors and token redaction` |
| C8 | `feat(users): configure aocd data directories` (paths, `_aocd` gateway, shared fixtures, spike test) |
| C9 | `feat(users): add the token store` |
| C10a | `feat(users): add user model and account details` (`AccountStore.record_verified`, `models.py`) |
| C10b | `feat(users): add the user registry` (`registry.py`) |
| C11 | `test(users): add multi-user integration tests` |
| C12 | `feat(users): add assisted-login token refresh` |
| C13 | `test(users): add BDD scenarios` |
| C14 | `docs: document multi-user usage` |

Task IDs are in dependency order within a phase; commit order is fixed by the tags (for example T001 is committed with C5, T002 with C6, and T003 with C7, although all three appear in Phase 1).

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Dependency approval, dependency installation, and shared test fixtures.

- [x] T001 Amend `.specify/memory/constitution.md` to v1.3.0 (MINOR, Last Amended 2026-11-07) with `/speckit-constitution`: add `selenium` to the approved dependencies in "Additional Constraints" with the one-line justification "assisted browser login for obtaining Advent of Code tokens; pure Python; declares Python 3.15 support"; change nothing else; present the diff for approval first {C5}
- [x] T002 Run `uv add selenium` to update `pyproject.toml` and `uv.lock`; verify `uv run python -c "import selenium"` works on Python 3.15 and that `ruff check .`, `pyrefly check`, and `uv run pytest` still pass; if it does not resolve on Python 3.15, stop and report instead of lowering the version {C6}
- [x] T003 [P] Create the first shared fixtures in `tests/framework/users/conftest.py` (Google docstrings, keyword-only helpers): `aoc_data_dir` (empty temporary directory under `tmp_path`) and `aocd_state` (autouse; saves and restores `AOCD_DIR`/`AOCD_CONFIG_DIR`, `aocd.models.AOCD_DATA_DIR`/`AOCD_CONFIG_DIR`, `aocd.cookies.AOCD_CONFIG_DIR`, `aocd.runner.AOCD_CONFIG_DIR`, `aocd.models.User._token2id`, and filters on the `aocd` logger tree); `fake_owner_of` and `configured_data_dir` are added by T022 `{C10a}` and `FakeDriver`/`fake_driver_factory` by T034 `{C12}`, in the commits that first use them, so every commit stays green {C7}

**Checkpoint**: dependency approved and installed; fixtures available.

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: errors, token redaction, aocd configuration, and the token store. No user story can start until this phase is complete.

### Errors and redaction {C7}

- [x] T004 [P] Write unit tests in `tests/framework/users/errors/unit/test_errors.py` (`@pytest.mark.unit`): every error derives from `UserError`; each message in `contracts/errors.md` names the user and the fix where the contract says so; `UnknownUserError` lists known names; a token passed in appears only as `mask_token()` (`...` plus last four characters), never in full; `ExpiredTokenError` and `MissingTokenError` name `refresh_token(name=...)`; `AccountAlreadyRegisteredError` names the existing user; `VerificationUnavailableError` and `BrowserClosedError` say nothing was stored (FR-007, FR-010) {C7}
- [x] T005 [P] Write unit tests in `tests/framework/users/redaction/unit/test_redaction.py` (`@pytest.mark.unit`): `mask_token` returns `...abcd` for long tokens and `...` for tokens of four characters or fewer; the logging filter masks every registered token in `record.getMessage()` and in `record.args`; adding and removing registered tokens takes effect immediately; multiple tokens in one message are all masked (FR-007, SC-002) {C7}
- [x] T006 [P] Write integration tests in `tests/framework/users/redaction/integration/test_redaction_logging.py` (`@pytest.mark.integration`): with the filter attached to the real `aocd` logger tree, a record logged by `aocd.utils` (for example "session <token> is dead") is captured by `caplog` with the token masked, at DEBUG, INFO, and WARNING levels (FR-007, SC-002) {C7}
- [x] T007 [P] Write integration tests in `tests/framework/users/errors/integration/test_errors_masking.py` (`@pytest.mark.integration`): raising and logging each error with a full token in the input produces text (message, `repr`, traceback via `logging.exception`) containing only the masked form once the redaction filter is attached (FR-007, SC-002) {C7}
- [x] T008 Implement `src/framework/users/errors.py` after T009 (it imports `mask_token`): `UserError` base plus `InvalidUserNameError`, `UserExistsError`, `UnknownUserError`, `DuplicateTokenError`, `MissingTokenError`, `ExpiredTokenError`, `AccountNotRecordedError`, `AccountMismatchError`, `DamagedTokenFileError`, `LockTimeoutError`, `NotInteractiveError`, `NoDisplayError`, `LoginTimeoutError`, `BrowserStartError`, `BrowserClosedError`, `VerificationUnavailableError`, `AccountAlreadyRegisteredError` exactly as in `contracts/errors.md`; every message built through `mask_token`; module, class, and method docstrings {C7}
- [x] T009 [P] Implement `src/framework/users/redaction.py`: `mask_token(*, token)` and a `TokenRedactionFilter(logging.Filter)` holding the set of registered tokens with `register(*, token)` and `unregister(*, token)` (masks messages and args), plus a module-level helper to attach it to the `aocd` logger and its existing child loggers; docstrings {C7}

### aocd configuration {C8}

- [x] T010 [P] Write unit tests in `tests/framework/users/paths/unit/test_paths.py` (`@pytest.mark.unit`): `configure_aocd(data_dir=...)` creates the directory with mode 0700 and re-applies 0700 if it exists with looser permissions; sets `AOCD_DIR` and `AOCD_CONFIG_DIR`; default location is the `aoc-data/` folder next to the nearest ancestor containing `pyproject.toml`; is idempotent; patches `aocd.models`, `aocd.cookies`, and `aocd.runner` constants when aocd is already imported; resets `User._token2id` to `None`; attaches the redaction filter once (FR-005, FR-017) {C8}
- [x] T011 [P] Write the spike and integration test in `tests/framework/users/paths/integration/test_configure_aocd.py` (`@pytest.mark.integration`): with the real aocd imported, after `configure_aocd(data_dir=tmp_path)` a `Puzzle(2025, 1, user=User(token))` has `input_data_path` under `tmp_path`, `prose` paths under `tmp_path`, `aocd.cookies.AOCD_CONFIG_DIR` and `aocd.runner.AOCD_CONFIG_DIR` point at `tmp_path`, and nothing is written under `~/.config/aocd` (FR-017, FR-018) {C8}
- [x] T012 [P] Write tests in `tests/framework/users/_aocd/unit/test_gateway.py` (`@pytest.mark.unit`) and `tests/framework/users/_aocd/integration/test_gateway_order.py` (`@pytest.mark.integration`): an AST scan proves no module in `src/framework/users/` other than `_aocd.py` imports `aocd` directly and that the gateway does not export aocd's `default_user`; importing the gateway in a fresh interpreter sets the aocd environment variables before `aocd` is first imported, and the aocd data directory equals the configured project `aoc-data/` (FR-017, FR-018) {C8}
- [x] T013 Implement `src/framework/users/paths.py`: `find_project_root`, `resolve_data_dir`, `ensure_private_dir` (0700, tightens looser directories; reused by the store in T020), `configure_aocd(*, data_dir: Path | None = None, create: bool = True) -> Path`, and a stateless `data_dir() -> Path` per `contracts/python-api.md` and research R-01/R-03/R-10 (create 0700 when `create`, env vars, patch already-imported aocd modules, reset `User._token2id`, attach the redaction filter); docstrings {C8}
- [x] T014 Implement `src/framework/users/_aocd.py` (single justified `E402` exception): call `configure_aocd(create=False)` for the default location (importing the package must not create `aoc-data/`), then import and re-export only `User`, `Puzzle`, `DeadTokenError`, and `get_owner` (as `aocd_get_owner`), then call `attach_to_aocd_loggers()` again to cover loggers created by the import; it must NOT re-export `default_user` or any function that falls back to an ambient user (FR-002, FR-018); module docstring explains the import-order reason {C8}

### Token store {C9}

- [x] T015 [P] Write unit tests in `tests/framework/users/store/unit/test_names.py` (`@pytest.mark.unit`): valid names match `^[a-z][a-z0-9_-]{0,31}$` (1 to 32 characters, starts with a lower-case letter, then lower-case letters, digits, hyphen, underscore); empty, 33 characters, upper case (`Alex`), leading digit or hyphen, spaces, and unicode are rejected with `InvalidUserNameError` showing the allowed form; names are never converted (FR-004) {C9}
- [x] T016 [P] Write unit tests in `tests/framework/users/store/unit/test_json_store.py` (`@pytest.mark.unit`): a missing file reads as empty; an existing empty, unreadable, non-object, or non-string-valued file raises `DamagedTokenFileError` and is left byte-for-byte unchanged; writes create the file with mode 0600 in a 0700 directory via a temporary file, `fsync`, and `os.replace`; an existing file or directory with looser permissions (for example 0644) is re-applied to 0600 or 0700 on the next rewrite; a simulated crash before `os.replace` leaves the original intact; the lock is taken on `.tokens.lock` and a second taker raises `LockTimeoutError` after `LockSettings.timeout` (default 5.0 seconds; the clock and sleep are injectable, so the test uses a fake clock and never waits) and changes nothing (FR-005, FR-006, SC-007) {C9}
- [x] T017 [P] Write unit tests in `tests/framework/users/store/unit/test_token_store.py` (`@pytest.mark.unit`): `TokenStore` add, replace, remove, `names`, `token_for`; an empty-string token means "registered without a token" and is exempt from the uniqueness rule; a token already stored under another name raises `DuplicateTokenError` naming the other user; `repr` shows no token; `AccountStore` stores and returns `provider`, `account_name`, `account_id` per name (as an `AccountRecord` typed dict) and never a token, with its own tests in `test_account_store.py`; tokens read or written are registered with the log redaction filter (FR-007); no network access (FR-007, FR-008, FR-009, FR-020) {C9}
- [x] T018 [P] Write property tests in `tests/framework/users/store/unit/test_names_properties.py` (`@pytest.mark.unit`, hypothesis): every name matching the pattern round-trips through add and `names`; every string not matching the pattern is rejected and never touches the filesystem (no file or directory is created) (FR-004) {C9}
- [x] T019 [P] Write integration tests in `tests/framework/users/store/integration/test_store_integration.py` (`@pytest.mark.integration`): several real child processes (started with `subprocess`, because test modules cannot be imported by child processes under `--import-mode=importlib`) adding different users concurrently end with every entry and no lost update; a held lock makes a store write fail with `LockTimeoutError` and no change, in the same process and in a child process; a damaged file stops add, replace, remove, and list and is never rewritten; file and directory modes stay 0600 and 0700 across repeated updates (FR-005, FR-006, SC-007) {C9}
- [x] T020 Implement `src/framework/users/store.py`: `validate_name(*, name)`, a generic `JsonStore` (an `exclusive_lock` using `fcntl.flock`, polled up to `LockSettings.timeout` seconds with injectable clock and sleep; atomic 0600 write; damaged-file refusal; directory 0700; each mutator takes the lock for its whole read-modify-write), `TokenStore` (every token read or written is registered with `TOKEN_FILTER`) (`tokens.json`, flat `{"name": "token"}`, values strings, `""` = no token yet) and `AccountStore` (`users.json`, `{"name": {"provider", "account_name", "account_id"}}`, defined by the `AccountRecord` typed dict so `store.py` never imports `models.py`); `provider` is one of github, google, twitter, reddit, or unknown; `account_name` is non-empty; `account_id` is ASCII digits; docstrings {C9}

**Checkpoint**: errors, redaction, aocd configuration, and the store pass unit and integration tests. User stories can now start.

---

## Phase 3: User Story 1 - Keep several accounts separate (Priority: P1) 🎯 MVP

**Goal**: Several named users; each puzzle request names its user and uses only that user's token and data area; no default or ambient user.

**Independent Test**: Register two users with different tokens, request the same puzzle for each against a loopback server, and confirm separate cached inputs, one token per request, and an error when no user is named.

### Tests for User Story 1 (write first, confirm they fail) {C10a} {C10b} {C11}

- [x] T021 [P] [US1] Write unit tests in `tests/framework/users/models/unit/test_account_details.py` (`@pytest.mark.unit`): `AccountDetails.parse` splits aocd's `"<provider>.<account name>.<account id>"` on the first dot for the provider and the last dot for the id (names with dots stay intact); unsupported providers, empty names, and names containing `/`, `\`, or NUL become `"unknown"`; a non-numeric id becomes `0`; `"unknown.unknown.0"` and malformed strings mark the account as not determinable; `account_id` must be digits (FR-020) {C10a}
- [x] T022 [P] [US1] Write unit tests in `tests/framework/users/models/unit/test_aoc_user.py` (`@pytest.mark.unit`): `repr(AocUser)` shows only the name; `puzzle(year=..., day=...)` returns an aocd `Puzzle` built from `User(token=...)` and primes `User._token2id` with the account id (so the cache folder is `<aoc-data>/<account id>/`) so aocd makes no `get_owner` call and writes no `token2id.json`; it records the account through the `owner_of` lookup carried by the `AocUser` (set by `get_user(*, name, owner_of=...)`) when none is recorded; `data_dir` is `<aoc-data>/<account id>/` and raises `AccountNotRecordedError` before any verification; aocd's `default_user` is never called (the test spies on `aocd.models.default_user` directly, since the gateway does not export it) and `AOC_SESSION` set in the environment is ignored; also extend `tests/framework/users/conftest.py` with the `fake_owner_of` fixture (returns configured `"<provider>.<name>.<id>"` strings or raises aocd `DeadTokenError`, records calls), committed here (FR-002, FR-003, FR-018) {C10a}
- [x] T023 [P] [US1] Write unit tests in `tests/framework/users/registry/unit/test_get_user.py` (`@pytest.mark.unit`): `get_user(name=...)` requires a name: `None` or empty raises `UnknownUserError` listing the known names (a local file read, no network), an invalid-form name raises `InvalidUserNameError` before any file access, and an unknown valid name raises `UnknownUserError` listing the known names; a registered name without a token raises `MissingTokenError` naming `refresh_token(name=...)`; `guard_dead_token(user=...)` maps aocd `DeadTokenError` to `ExpiredTokenError` naming the user, `...abcd`, and the refresh step (FR-002, FR-004, FR-010) {C10b}

### Implementation for User Story 1

- [x] T024 [US1] Implement `src/framework/users/models.py`: frozen `AccountDetails` (`provider`, `account_name`, `account_id`; `parse(*, owner)`), `AocUser` (name, private token, lazy account, `puzzle(*, year, day)` with memo priming and `owner_of` injection, `data_dir`, masked `repr`); aocd names only via `framework.users._aocd` {C10a}
- [x] T025 [US1] Implement `get_user(*, name, owner_of=aocd_get_owner)` (the lookup is stored on the returned `AocUser`) and `guard_dead_token(*, user)` in `src/framework/users/registry.py` (shared `_load_user` helper reused by later registry functions, DRY; `UserSummary` dataclass defined here) {C10b}

### Integration tests for User Story 1 {C11}

- [x] T026 [P] [US1] Write integration tests in `tests/framework/users/models/integration/test_two_users.py` (`@pytest.mark.integration`): real `TokenStore`, `AccountStore`, and `configure_aocd(data_dir=tmp_path)` plus a loopback `pytest-httpserver` (with `aocd.models.URL` monkeypatched to its URL): two users request the same puzzle and get separate cached inputs under `tmp_path/<id>/`; each request's `Cookie: session=` header carries only that user's token; an expired token (non-200 response) raises `ExpiredTokenError`; no `token2id.json` is written; no cross-user file appears; no browser driver factory is ever called when a token is expired (US3-8) (FR-001, FR-003, SC-001) {C11}
- [x] T027 [P] [US1] Write integration tests in `tests/framework/users/registry/integration/test_no_default_user.py` (`@pytest.mark.integration`): with `AOC_SESSION` set and an `aoc-data/token` file present, calls that omit or misname the user fail with the documented errors and make no network access (pytest-socket would fail the test) and read no cached data; assert aocd's `default_user` was never called and `selenium` was never imported (FR-002, SC-003) {C11}

**Checkpoint**: User Story 1 works on its own (MVP = Phases 1, 2, and 3).

---

## Phase 4: User Story 2 - Manage users and their tokens safely (Priority: P2)

**Goal**: Add, list, replace, and remove users; tokens stored privately; account details shown when listing; nothing leaks.

**Independent Test**: In a temporary data folder add, list, replace, and remove users and inspect the files and all captured output: tokens appear only in `tokens.json` (mode 0600), listing shows account details or "not yet verified", and removing one user leaves the other untouched.

### Tests for User Story 2 (write first, confirm they fail) {C10b}

- [x] T028 [P] [US2] Write unit tests in `tests/framework/users/registry/unit/test_add_replace.py` (`@pytest.mark.unit`): `add_user(name=..., token=None)` registers a name (empty-string token) without any network access; adding an existing name raises `UserExistsError`; an invalid name raises `InvalidUserNameError` and writes nothing; a duplicate token raises `DuplicateTokenError` naming the other user; `replace_token` requires an existing name and a non-empty token, keeps recorded account details, and makes no network access (FR-004, FR-008, FR-009) {C10b}
- [x] T029 [P] [US2] Write unit tests in `tests/framework/users/registry/unit/test_remove_list_check.py` (`@pytest.mark.unit`): `remove_user` deletes only that user's token and account entries and leaves every other entry byte-for-byte unchanged; `purge_data=False` keeps the user's `aoc-data/<account id>/` folder and `purge_data=True` deletes only that folder; `list_users()` returns name-sorted `UserSummary` objects with recorded provider, account name, and account id or `None` ("not yet verified"), never a token; `check_token` makes one `owner_of` call, records the account on first success, updates the recorded name for the same account id after a rename, treats `"unknown"` parts as `"unknown"`, and raises `ExpiredTokenError` on a dead token and `VerificationUnavailableError` (nothing recorded) when `owner_of` raises a network error; verifying an account id already recorded for a different local name raises `AccountAlreadyRegisteredError` naming that user and changes nothing (FR-008, FR-020, SC-006, SC-009) {C10b}

### Implementation for User Story 2

- [x] T030 [US2] Implement `add_user`, `replace_token`, `remove_user`, `list_users`, and `check_token` in `src/framework/users/registry.py` reusing `TokenStore`, `AccountStore`, and the shared helpers from T025 (no duplicated validation or locking); keyword-only parameters; docstrings {C10b}

### Integration tests for User Story 2 {C11}

- [x] T031 [P] [US2] Write integration tests in `tests/framework/users/registry/integration/test_user_lifecycle.py` (`@pytest.mark.integration`): add two users, list, replace one token, remove one, and inspect the real files: `tokens.json` mode 0600 in a 0700 folder; the other user's token and account entry unchanged; no full token appears in captured stdout, stderr, `caplog`, exception text, `repr`, or any file other than `tokens.json`; no file under the repository working tree is created (FR-005, FR-007, FR-017, SC-002, SC-006, SC-009) {C11}
- [x] T032 [P] [US2] Write integration tests in `tests/framework/users/registry/integration/test_token_file_failures.py` (`@pytest.mark.integration`): a damaged `tokens.json` or `users.json` stops every registry operation with `DamagedTokenFileError` and the file is not modified; a lock held by another process makes a registry write fail with `LockTimeoutError` (short injected timeout) and change nothing (FR-006) {C11}

**Checkpoint**: User Stories 1 and 2 both work independently.

---

## Phase 5: User Story 3 - Recover from a missing or expired token with an assisted login (Priority: P3)

**Goal**: An explicit, interactive refresh opens a real browser, the owner signs in, and the verified token is stored for the right user.

**Independent Test**: With a fake driver and fake owner lookup, run a refresh for an expired user and confirm the new token is verified and stored for that user only and the browser is closed; repeat for timeout, a different account, no terminal, and no display.

### Tests for User Story 3 (write first, confirm they fail) {C12}

- [x] T033 [P] [US3] Write unit tests in `tests/framework/users/acquire/unit/test_preconditions.py` (`@pytest.mark.unit`): without an interactive terminal `refresh_token` raises `NotInteractiveError`; without `DISPLAY` and `WAYLAND_DISPLAY` it raises `NoDisplayError`; an unknown user raises `UnknownUserError`; in all three cases the driver factory is never called and nothing is stored (FR-012, FR-010) {C12}
- [x] T034 [P] [US3] Write unit tests in `tests/framework/users/acquire/unit/test_login_flow.py` (`@pytest.mark.unit`): with the fake driver the login page `https://adventofcode.com/auth/login` is opened; the `session` cookie appearing after N polls (fake `sleep` counts, `poll_interval` honoured) ends the wait; `get_cookie("session")` is the only cookie access (the fake raises on `get_cookies`); `login_timeout` (default 300.0) expiring raises `LoginTimeoutError` and stores nothing; `driver.quit()` is called on success, timeout, mismatch, expired token, and an unexpected exception; a browser closed by the owner before signing in (the fake's `get_cookie` raising a closed-session error) ends the refresh promptly with `BrowserClosedError`, stores nothing, and still quits; the token never appears in stdout, stderr, logs, or exception text; also extend `tests/framework/users/conftest.py` with `FakeDriver`/`fake_driver_factory` (records `get(url)` and `quit()`, returns the `session` cookie after N polls, can simulate a closed browser, and raises `AssertionError` if `get_cookies()` is called), committed here (FR-011, FR-013, FR-014, FR-016, SC-005) {C12}
- [x] T035 [P] [US3] Write unit tests in `tests/framework/users/acquire/unit/test_account_rule.py` (`@pytest.mark.unit`): with no recorded account a verified token is stored and its account recorded; the same account id is stored and recorded details updated after a rename; a different account id raises `AccountMismatchError` naming both accounts (provider and account name, no token) and stores nothing; `allow_owner_change=True` stores and records the new account; a dead token raises `ExpiredTokenError` and stores nothing; an account that cannot be determined (`"unknown.unknown.0"`) is refused for comparison; `owner_of` raising a network error raises `VerificationUnavailableError` and stores nothing; a token whose account id is already recorded for a different local user raises `AccountAlreadyRegisteredError` naming that user and stores nothing (FR-015, SC-004) {C12}
- [x] T036 [P] [US3] Write unit tests in `tests/framework/users/acquire/unit/test_default_driver_factory.py` (`@pytest.mark.unit`): with a fake `selenium` module `default_driver_factory()` starts Firefox with a fresh temporary profile (no profile path passed, not headless) and raises `BrowserStartError` with a clear message when startup fails; an AST scan proves `selenium` is imported only inside `default_driver_factory` in `acquire.py` (FR-011, FR-014) {C12}

### Implementation for User Story 3 {C12}

- [x] T037 [US3] Implement `src/framework/users/acquire.py` (and `TokenStore.check_available`, plus public `registry.token_store`/`account_store` accessors it reuses): `refresh_token(*, name, allow_owner_change=False, login_timeout=300.0, poll_interval=1.0, driver_factory=default_driver_factory, sleep=time.sleep, owner_of=aocd_get_owner) -> AccountDetails` and `default_driver_factory()` per `contracts/python-api.md` and research R-08/R-09 (terminal and display checks, temporary profile, poll `get_cookie("session")`, verify, account rule, store through `TokenStore` and `AccountStore`, `driver.quit()` in `finally`); reuse registry helpers; docstrings {C12}
- [x] T038 [US3] Update `src/framework/users/__init__.py` to re-export the public API (`add_user`, `replace_token`, `remove_user`, `list_users`, `get_user`, `check_token`, `guard_dead_token`, `refresh_token`, `configure_aocd`, `AocUser`, `AccountDetails`, `UserSummary`, and the errors) with an `__all__`, and add `tests/framework/users/public_api/unit/test_public_api.py` (`@pytest.mark.unit`) asserting every public function has keyword-only parameters, `refresh_token` and the registry functions match `contracts/python-api.md`, and no public name accepts an implicit default user (FR-002), plus `tests/framework/users/public_api/integration/test_fresh_import.py` (`@pytest.mark.integration`) importing `framework.users` in a fresh interpreter to prove the aocd environment variables are set before aocd is first imported and every public name resolves; `__init__.py` contains no behaviour of its own, so it has no BDD file (its scenarios are covered by the module BDD tasks) {C12}

### Integration tests for User Story 3 {C12}

- [x] T039 [P] [US3] Write integration tests in `tests/framework/users/acquire/integration/test_refresh_integration.py` (`@pytest.mark.integration`): real `TokenStore`, `AccountStore`, and `configure_aocd(data_dir=tmp_path)` plus a loopback `pytest-httpserver` for the owner lookup and a fake driver: a refreshed token is stored 0600 and then sent in the correct `Cookie` header for that user's puzzle request; other users' tokens and entries are untouched; the first refresh for a tokenless user records the account (FR-011, FR-015, SC-004) {C12}

**Checkpoint**: all three user stories work independently.

---

## Phase 6: Acceptance and Polish

**Purpose**: BDD scenarios for the spec's acceptance scenarios (written last, `{C13}`), documentation (`{C14}`), and final verification. Principle VIII requires every framework module to have BDD tests; each module below carries the spec scenarios it implements.

- [x] T040 [P] Write BDD for errors in `tests/framework/users/errors/bdd/features/error_messages.feature` and `tests/framework/users/errors/bdd/test_error_messages.py` (`@pytest.mark.bdd`, pytest-bdd): missing and expired token errors name the user and the refresh step and show at most the last four characters (US3-1, US3-2, FR-010) {C13}
- [x] T041 [P] Write BDD for redaction in `tests/framework/users/redaction/bdd/features/token_secrecy.feature` and `.../test_token_secrecy.py` (`@pytest.mark.bdd`): a token in a log line, error, or `repr` is shown only masked (US2-4, FR-007, SC-002) {C13}
- [x] T042 [P] Write BDD for paths in `tests/framework/users/paths/bdd/features/runtime_data.feature` and `.../test_runtime_data.py` (`@pytest.mark.bdd`): runtime data lives in the gitignored `aoc-data/` folder created owner-only (FR-005, FR-017) {C13}
- [x] T043 [P] Write BDD for the aocd gateway in `tests/framework/users/_aocd/bdd/features/no_ambient_user.feature` and `.../test_no_ambient_user.py` (`@pytest.mark.bdd`): the upstream default user and `AOC_SESSION` are unreachable through this feature (US1-3, FR-002, FR-018) {C13}
- [x] T044 [P] Write BDD for the token store in `tests/framework/users/store/bdd/features/token_file_safety.feature` and `.../test_token_file_safety.py` (`@pytest.mark.bdd`): created owner-only, atomic updates, damaged file refused, lock timeout, invalid names rejected (US2-1, US2-2, US2-5, FR-004, FR-005, FR-006) {C13}
- [x] T045 [P] Write BDD for the user model in `tests/framework/users/models/bdd/features/separate_accounts.feature` and `.../test_separate_accounts.py` (`@pytest.mark.bdd`): two users fetch the same puzzle and get separate cached inputs, each request carrying only its own token (US1-1, US1-2, FR-001, FR-003) {C13}
- [x] T046 [P] Write BDD for the registry in `tests/framework/users/registry/bdd/features/manage_users.feature` and `.../test_manage_users.py` (`@pytest.mark.bdd`): unknown user rejected with known names, add without contacting Advent of Code, duplicate token refused, listing shows account details or "not yet verified", removing one user leaves the other (US1-3, US1-4, US2-1, US2-1a, US2-3, US2-6, FR-008, FR-009, FR-020) {C13}
- [x] T047 [P] Write BDD for the assisted login in `tests/framework/users/acquire/bdd/features/assisted_login.feature` and `.../test_assisted_login.py` (`@pytest.mark.bdd`, fake driver): success, different-account refusal, account already held by another local user, first-verification recording, timeout, browser closed by the owner, Advent of Code unreachable, no terminal, no display, browser closed in every case, never automatic (US3-3 to US3-8, FR-010 to FR-016) {C13}
- [x] T048 [P] Add a "Multi-user support" usage note to `README.md` (explicit user, tokenless `add_user`, `refresh_token`, no default user, `aoc-data/` layout, link to `specs/001-multi-user-support/quickstart.md`) {C14}
- [x] T049 [P] Add a short "Multi-user" section to `CLAUDE.md` (project code must go through `framework.users`; never use `aocd.data`, `aocd.get_data()` without a session, `AOC_SESSION`, or `aoc-data/token`; never log or print tokens; refresh is explicit and interactive only) {C14}
- [x] T050 Run the final checks and record results: `ruff check .`, `ruff format --check .`, `pyrefly check`, `uv run pytest` (all pass, coverage >= 90% per FR-019/SC-008), `uv run pytest -m unit`, `-m integration`, `-m bdd`, and confirm `git status` shows no `aoc-data/`, token, or `.env` content {C14} Result (C14): ruff check, ruff format --check, and pyrefly clean; 375 tests pass (286 unit, 51 integration, 38 bdd) at 100% branch coverage, also with seeds 1-3 and serially; no `aoc-data/`, token, or `.env` content is tracked.
- [x] T051 Walk through the offline checks in `specs/001-multi-user-support/quickstart.md` section 1 and 2 and tick each scenario against the tests that cover it; update the quickstart only if a command changed {C14}
- [x] T052 After the MR is opened with `/gl-mr`, confirm the GitLab pipeline for `001-000-multi-user-support` is green (`/gl-ci status`); fix any failure in a follow-up commit presented for approval. Result: pipeline 84 (MR !5, commit `9fb198b`) and pipeline 86 (MR !6, commit `2e2e685`) both succeeded (lint and test).
- [x] T053 Owner-run manual check (not automated; own account only; see quickstart section 3): add a user, run `refresh_token` in a terminal with a display, list users, fetch one input, and confirm modes (`aoc-data` 0700, `tokens.json` 0600) and that `git status` shows nothing from `aoc-data/`; repeat with a second account (SC-004). Result (2026-11-08): all 20 cases of `docs/user-acceptance-testing.md` Pass, run by the owner with two real accounts (GitHub and Reddit); the record, including the first failure of UAT-02 (issue #1, fixed in merge request !7) and the account-role swap after Reddit blocked repeated automated sign-ins, is in that document.

---

## Requirement coverage

| Requirement | Tasks |
|-------------|-------|
| FR-001 | T026, T045 |
| FR-002 | T022, T023, T027, T038, T043 |
| FR-003 | T022, T026, T045 |
| FR-004 | T015, T018, T023, T028, T044 |
| FR-005 | T010, T016, T019, T031, T042, T044 |
| FR-006 | T016, T019, T032, T044 |
| FR-007 | T004, T005, T006, T007, T031, T034, T041 |
| FR-008 | T017, T028, T029, T030, T046 |
| FR-009 | T017, T028, T046 |
| FR-010 | T004, T023, T033, T040, T047 |
| FR-011 | T034, T036, T037, T039, T047 |
| FR-012 | T033, T047 |
| FR-013 | T034, T047 |
| FR-014 | T034, T036 |
| FR-015 | T035, T039, T047 |
| FR-016 | T034, T047 |
| FR-017 | T010, T011, T012, T031, T042 |
| FR-018 | T011, T012, T022, T043 |
| FR-019 | T003, T050 (pytest-socket loopback-only is configured project-wide; no task uses the network) |
| FR-020 | T017, T021, T029, T031, T046 |
| SC-001 | T026 |
| SC-002 | T005, T006, T007, T031, T034, T041 |
| SC-003 | T027 |
| SC-004 | T035, T039, T053 |
| SC-005 | T034 |
| SC-006 | T029, T031 |
| SC-007 | T016, T019 |
| SC-008 | T050 |
| SC-009 | T029, T031 |

---

## Edge-case coverage

| Spec edge case | Tasks |
|----------------|-------|
| Token file missing, empty, or malformed | T016, T019, T032 |
| Token file or folder readable by others | T010, T016, T019 |
| Name with upper case or invalid characters | T015, T018, T028 |
| User removed while data exists | T029, T031 |
| Browser closed before sign-in | T034, T047 |
| Login lands on an account held by another local name | T029, T035, T047 |
| Account details missing or `unknown` | T021, T029 |
| Account renamed | T029, T035 |
| Two simultaneous changes (lock) | T016, T019, T032 |
| Token expires between verification and use | T026 |
| Advent of Code unreachable while verifying | T029, T035, T047 |

## Dependencies & Execution Order

### Phase dependencies

- **Phase 1 (Setup)**: T001 and T002 are sequential (T001 approval, then T002); T003 can run any time before C8 tests.
- **Phase 2 (Foundational)**: depends on Phase 1 for fixtures (T003) and the dependency (T002 is needed by Phase 5 only). Blocks all user stories.
- **Phase 3 (US1)**, **Phase 4 (US2)**: start after Phase 2. US2's registry functions share `registry.py` with US1 (T025 before T030) but are independently testable.
- **Phase 5 (US3)**: starts after Phase 2 and T002; uses registry helpers (T025, T030) for the account store and token store calls.
- **Phase 6**: BDD (T040-T047) after all implementation tasks; docs (T048-T049) after the API is final (T038); T050-T053 last.

### Dependency graph

```text
T001 -> T002 ----------------------------------------------> Phase 5 (selenium)
T003 (fixtures) -> all tests that use them
T004..T007 (tests) -> T009 (redaction) -> T008 (errors imports mask_token)
T008,T009 -> T010..T014 (paths, gateway)
T008 -> T015..T020 (store; independent of paths and the gateway)
T014,T020 -> T021..T025 (US1 models, get_user) -> T026,T027
T025 -> T028..T030 (US2 registry) -> T031,T032
T025,T030 -> T033..T039 (US3 acquire, API)
T037,T038 -> T040..T047 (BDD) -> T048,T049 -> T050 -> T051 -> (push, MR) T052 -> T053
```

### Within each story

Test tasks (red) -> implementation (green) -> integration tests, all inside the slice's single commit except where the tags say integration tests ship in `{C11}`.

### Parallel opportunities

- T004, T005, T006, T007 (four test files); T009 then T008 follow in order (T008 imports `mask_token` from T009).
- T010, T011, T012 (three test files); T015 to T019 (five test files).
- T021, T022, T023 (US1 unit tests); T028, T029 (US2 unit tests); T033 to T036 (US3 unit tests).
- T026 and T027 together; T031 and T032 together.
- T040 to T049 (BDD files and docs) are all independent files.

### Parallel example: User Story 1

```text
Task: "Write unit tests for AccountDetails in tests/framework/users/models/unit/test_account_details.py"   (T021)
Task: "Write unit tests for AocUser in tests/framework/users/models/unit/test_aoc_user.py"                 (T022)
Task: "Write unit tests for get_user in tests/framework/users/registry/unit/test_get_user.py"             (T023)
```

### Parallel example: Foundational

```text
Task: "Write unit tests for errors in tests/framework/users/errors/unit/test_errors.py"               (T004)
Task: "Write unit tests for redaction in tests/framework/users/redaction/unit/test_redaction.py"      (T005)
Task: "Write integration test for redaction in tests/framework/users/redaction/integration/..."       (T006)
```

---

## Implementation Strategy

### MVP first (User Story 1 only)

1. Phase 1: T001 to T003 (constitution approval, dependency, fixtures).
2. Phase 2: T004 to T020 (errors, redaction, aocd configuration, store) in the C7 to C9 commits.
3. Phase 3: T021 to T027 (models, `get_user`, isolation proofs) in the C10a, C10b and C11 commits.
4. **Stop and validate**: two users, same puzzle, separate data and tokens, no default user (quickstart section 2, rows 1 to 3). This is a usable multi-user foundation even before token management or refresh exist.

### Incremental delivery

1. Add User Story 2 (T028 to T032): manage users and tokens safely; validate with the lifecycle integration tests.
2. Add User Story 3 (T033 to T039): assisted-login refresh; validate with the fake-driver suite, then the owner-run check (T053).
3. Close with BDD (T040 to T047), docs (T048 to T049), and the final checks (T050 to T052).

### Commit plan

One commit per slice (C5 to C14) as listed above; each is presented for approval, passes pre-commit (ruff, ruff format, pyrefly, pytest with the 90% gate), and is never amended. The MR (T052) is presented for approval before pushing; the owner merges in the web UI; no branch is deleted.

## Notes

- `[P]` tasks touch different files and have no dependency on an incomplete task.
- Commit after each slice; run the whole suite before every commit.
- Avoid: vague tasks, tasks touching the same file in parallel, real tokens, real puzzle data, and any network access in automated tests.
