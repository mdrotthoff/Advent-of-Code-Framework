---

description: "Task list for feature 003 - site interaction"
---

# Tasks: Site Interaction

**Input**: Design documents from `/specs/003-site-interaction/`

**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/ (python-api.md, config-format.md), quickstart.md

**Tests**: REQUIRED. Constitution Principle VIII overrides the template's "tests optional" default: every implementation task is preceded by its test tasks.

**Organization**: Tasks are grouped by user story (US1 to US4), after a setup phase and a foundational phase (errors, identity, settings) that the stories share. Each task carries a commit-slice tag `{Cnn}` naming the planned commit it belongs to.

## Format: `[ID] [P?] [Story] Description {Cnn}`

- **[P]**: Can run in parallel (different files, no dependency on an incomplete task)
- **[Story]**: US1 to US4 (user-story phases only)
- **{Cnn}**: the commit that contains the task (see "Commit slices")

## Working rules (apply to every task)

- **Tests first**: write the test task(s), run them and see them fail (red), then write the code (green). A commit contains one slice's tests **and** code together, because pre-commit runs pytest. Tick a task's checkbox in the commit that finishes it.
- **Test layout**: `tests/framework/site/<module>/{unit,integration,bdd}/`; edits to existing tests stay in their current folders. Each test carries the mark matching its folder (`@pytest.mark.unit`, `@pytest.mark.integration`, `@pytest.mark.bdd`); BDD uses pytest-bdd with `bdd/features/*.feature` and a `# Covers:` comment per scenario.
- **No network, no real waiting**: pytest-socket allows loopback only; requests go to the `FakeAdvent` loopback site (extended in T001). The gate, the clock and every wait use injected fakes (`FakeClock`, `FakeSleeper`, T002); `time-machine` fixes "now" for the opening moment and the recorded timestamps. No test calls `time.sleep` for real.
- **Isolation**: every test uses its own `tmp_path`; an autouse fixture (T002) resets the settings cache, restores aocd's client header and limiter, and removes any `config.json` it created; tests are safe under pytest-xdist and random order. Do not mutate shared parsed pages (aocd caches soups by page text).
- **Code rules (Principle VI)**: Ruff `select = ["ALL"]`, Pyrefly clean, full annotations, Google docstrings on every module, class and function, keyword-only parameters, DRY (reuse `exclusive_lock`, `write_private_atomic`, `ensure_private_dir`, the redaction module). No token, cookie, session value, or submitted answer in any log, message, error, or test output.
- **Source tree**: `src/framework/site/` (`errors.py`, `identity.py`, `gate.py`, `policy.py`, `settings.py`, `unlock.py`, `submission.py`, `__init__.py`); edits to `src/framework/users/{_aocd,store,models}.py` and `src/framework/cache/puzzle.py`. aocd is reached only through the gateway.
- **Constraints quoted from the design (use verbatim in code and tests)**: identification `"<project name>/<project version> (<contact email>)"`, empty contact gives `"<name>/<version>"`; defaults `request_gap = 2.0`, `default_wait_limit = 120.0`, `contact_email = "drotthoff@gmail.com"`; a number is valid when it is a JSON number (not a bool), finite, and `>= 0`; a contact is valid when empty or `local@domain` with no space, parenthesis, quote, comma, or control character; `config.json` keys `request_gap`, `default_wait_limit`, `contact_email`; account field `wait_limit`; result kinds `CORRECT`, `WRONG_TOO_HIGH`, `WRONG_TOO_LOW`, `WRONG`, `ALREADY_SOLVED`, `KNOWN_RIGHT`, `KNOWN_WRONG`, `NOT_OPEN`, `UNRECOGNISED`; the last day is day 25 up to 2024 and day 12 from 2025; the too-soon wait text is `You have (?:(\d+)m )?(\d+)s left to wait`; the wait adds one second of margin.
- Every commit message and the merge request are presented for approval before they run (Principle VII). No branch is deleted. Nothing is pushed before the MR step.

## Commit slices

| Tag | Commit |
|-----|--------|
| C1 | `test(site): add the fake-site submission replies and clock fixtures` |
| C2 | `feat(site): add the site errors and the request identity` |
| C3 | `feat(site): read the settings from config.json and the account record` |
| C4 | `feat(site): add the settings operations and reload` |
| C5 | `feat(site): identify and space every request` (gate, policy, gateway install; US1) |
| C6 | `feat(site): never request a puzzle that has not opened` (unlock; US4) |
| C7 | `feat(site): classify submission replies and decide from memory` (pure parts; US2) |
| C8 | `feat(site): submit an answer and return a typed result` (flow, final day, guard names; US2) |
| C9 | `feat(site): wait out too-soon replies within the limit` (US3) |
| C10 | `test(site): add BDD scenarios` |
| C11 | `docs: document the site interaction and add its acceptance cases` |
| C12 | `docs: record the site interaction acceptance results` (owner-run, after the owner reports) |

Task IDs are in dependency order within a phase; commit order is fixed by the tags.

---

## Phase 1: Setup (Shared Test Infrastructure) {C1}

- [x] T001 Extend the fake site in `tests/framework/cache/conftest.py` (`FakeAdvent`): scripted answer replies consumed in order (`script_answers(*replies)`; reply builders `reply_right()`, `reply_wrong(hint=None)` with hint `"high"` or `"low"`, `reply_already_complete()`, `reply_too_soon(minutes=, seconds=)`, `reply_wrong_level()`, `reply_unrecognised()`, `reply_error(status)`, each with the exact site wording quoted in research R-01), a record per request of method, path, arrival time (from an injectable clock) and the `User-Agent` header (`user_agents()`), a stats route reply for a chosen star count (`set_stars(account, *, year, stars)`), and when no script is set the current right/wrong behaviour unchanged; add self-tests in `tests/framework/cache/support/{unit,integration}/` {C1}
- [x] T002 [P] Create `tests/framework/site/conftest.py`: `FakeClock` (a monotonic clock with `advance`), `FakeSleeper` (records each wait and advances the clock; the only way tests wait), an autouse `site_state` fixture that restores aocd's client `User-Agent` header and `_limiter` (resetting the settings cache is added to it by T011, when the settings module exists); helpers to write `config.json` and an account field into a temporary data folder; with its own self-tests in `tests/framework/site/support/unit/` {C1}

**Checkpoint**: the whole suite is green; the fake site can reply with every submission outcome and records time and identification of each request.

---

## Phase 2: Foundational (errors, identity, settings) {C2 to C4}

**Purpose**: the pieces every story uses. Nothing here changes behaviour a user can see yet.

### Errors and identity {C2}

- [x] T003 [P] Write unit tests in `tests/framework/site/errors/unit/test_errors.py`: each error of the contract (`SiteError`, `InvalidSettingError`, `SettingsFileDamagedError`, `PuzzleNotUnlockedError`, `SubmissionTooSoonError`, `SubmissionRejectedError`, `SubmissionRequestError`) derives from `UserError`, keeps its keyword arguments, survives pickling, states cause and fix, and never shows a token or a submitted answer (a value passed in is shortened or omitted); `PuzzleNotUnlockedError` and `SubmissionTooSoonError` expose the remaining time as `remaining` {C2}
- [x] T004 Implement `src/framework/site/errors.py` per `contracts/python-api.md` {C2}
- [x] T005 [P] Write unit tests in `tests/framework/site/identity/unit/test_identity.py` with a temporary `pyproject.toml`: `user_agent(contact_email=)` gives `"<name>/<version> (<contact email>)"`, an empty contact gives `"<name>/<version>"`, name and version come from the project file found at the project root, a missing file or field raises a clear error, the result never contains a web address, a user name, or a token; plus a test that the real project's value is `advent-of-code/0.1.0 (drotthoff@gmail.com)` today; plus fresh-interpreter tests (in `tests/framework/site/package/integration/test_lazy_exports.py`) that `import framework.site` loads no aocd module and that each of `framework.site`, `framework.site.errors`, `framework.site.identity`, `framework.users._aocd` and `framework.users` works as the first import (the policy and gate join the list in C5) {C2}
- [x] T006 Implement `src/framework/site/identity.py` (`user_agent(*, contact_email)`, reading `pyproject.toml` with `tomllib` through `framework.users.paths.find_project_root`, cached per path) and give `src/framework/site/__init__.py` a **lazy export table** (PEP 562 `__getattr__` plus `__all__`, each public name imported from its module on first access) so that importing the package never imports aocd or a module that needs the gateway; later tasks only add names to the table (and `policy.py`/`gate.py` import nothing from `framework.users` or other site modules at import time, see research R-08) {C2}

### Settings: reading, resolution, creation {C3}

- [x] T007 [P] Write unit tests in `tests/framework/users/store/unit/test_account_wait_limit.py`: an account record may carry an optional `wait_limit` of any JSON type and still reads (the strict field check keeps rejecting unknown fields and bad provider/name/id); files without the field read exactly as before; `record_verified` keeps an existing `wait_limit` when it replaces the record (same account and an allowed owner change); the field never makes the file "damaged" {C3}
- [x] T008 Implement the `src/framework/users/store.py` changes: `RECORD_FIELDS` plus the optional `wait_limit`, `AccountRecord` with `wait_limit: NotRequired[object]`, `_check_record` accepting it unvalidated, `record_verified` and `set` keeping it {C3}
- [x] T009 [P] Write unit tests in `tests/framework/site/settings/unit/test_settings_read.py`: validity rules for numbers (bool, string, NaN, infinity, negative rejected; 0 accepted) and for the contact (empty accepted; `local@domain`; space, parenthesis, quote, comma, control character, no `@`, two `@` rejected) with hypothesis; resolution layers (account `wait_limit`, else `default_wait_limit`, else 120; gap; contact) including per-value fallback when one key is bad; a missing file creates `config.json` with the three defaults, mode `0600`, sorted keys, trailing newline, in a `0700` folder; an existing valid, empty, damaged, or incomplete file is never created over, changed, or completed (bytes and times identical); an unwritable folder logs a warning naming the file and uses the defaults without failing; every warning names the file, key or account and quotes no content; the cache is filled once and not re-read until reload {C3}
- [x] T010 [P] Write integration tests in `tests/framework/site/settings/integration/test_config_file.py` with real files in `tmp_path`: two threads reading settings at the same moment from a missing file leave one complete valid file and neither fails; a `users.json` with a bad `wait_limit` for one account does not affect another account or `list_users`; settings read from the configured data folder {C3}
- [x] T011 Implement `src/framework/site/settings.py` (reading part; also extend the `site_state` fixture of `tests/framework/site/conftest.py` so it resets the settings cache after each test): `SiteSettings`, `DEFAULT_REQUEST_GAP`, `DEFAULT_WAIT_LIMIT`, `DEFAULT_CONTACT_EMAIL`, validators, `current_settings`, `wait_limit_for(*, name)`, creation under `exclusive_lock` with `write_private_atomic` and exclusive-create semantics {C3}

### Settings: operations and reload {C4}

- [x] T012 [P] Write unit tests in `tests/framework/site/settings/unit/test_settings_set.py`: `set_request_gap`, `set_default_wait_limit`, `set_contact_email` (empty clears), `set_wait_limit`, `clear_wait_limit` validate first (invalid leaves the file bytes unchanged and raises `InvalidSettingError`), keep every other entry and field, write all at once owner-only, apply at once in the running program (cache updated), refuse a damaged `config.json` (`SettingsFileDamagedError`, never overwritten), raise `UnknownUserError` for an unregistered name and `AccountNotRecordedError` for a user with no recorded account; `reload_settings` re-reads both files and applies the fallback rules; without a reload an edited file is not re-read (SC-010, SC-012) {C4}
- [x] T013 [P] Write integration tests in `tests/framework/site/settings/integration/test_set_operations.py` with real stores and two threads setting different values: the final files are complete and valid, no setting is lost, and `record_verified` afterwards keeps the account's `wait_limit` {C4}
- [x] T014 Implement the setters, `reload_settings`, and `AccountStore.set_wait_limit` (under the shared lock) in `src/framework/site/settings.py` and `src/framework/users/store.py`; add them to the lazy export table of `src/framework/site/__init__.py` {C4}

**Checkpoint**: settings can be read, created, changed, and reloaded; identification text can be composed; nothing yet sends or spaces a request.

---

## Phase 3: User Story 1 - Every request is polite: identified and spaced (Priority: P1) 🎯 MVP {C5}

**Goal**: every request for every user carries the identification and is never closer to the previous one than the gap, across users and threads.

**Independent Test**: with the fake site recording each request's time and header, a burst of requests of every kind for two accounts all carry the same identification and are at least the gap apart, with no real time passing.

### Tests for User Story 1 (write first, confirm they fail)

- [x] T015 [P] [US1] Write unit tests in `tests/framework/site/gate/unit/test_gate.py` with `FakeClock` and `FakeSleeper`: the first call never waits; a call earlier than the gap waits exactly the remainder; a call later than the gap does not wait; the gap is read from the provider on every call (a change applies to the next call); gap 0 never waits; alternating callers share one gap; at least 4 threads making at least 20 calls (barrier-released) are spaced by at least the gap in 100% of cases and the sum of waits equals the minimum needed; the wait happens outside the lock (a second thread can reserve its slot while the first waits) {C5}
- [x] T016 [P] [US1] Write unit tests in `tests/framework/site/policy/unit/test_policy.py`: `install(client=)` replaces the client's header mapping by one that sets `User-Agent` to the composed identification whenever the headers are merged for a request (aocd merges them before it calls the limiter), replaces `_limiter` so both `get` and `post` reach the gate and the token-less `get` is identified too, is idempotent, keeps the header equal to the current settings on every request (a contact change or reload shows up on the next request), makes no file access and sets no header at install time, and `framework.site.policy` imports without importing any aocd module (checked in a fresh interpreter) {C5}
- [x] T017 [P] [US1] Write integration tests in `tests/framework/site/policy/integration/test_requests_in_use.py` with the real aocd client against the fake site: every kind of request (page, input, answer post, statistics, owner lookup) for two accounts carries the same `User-Agent` equal to the identification (SC-001); a burst of at least 20 alternating requests from at least 4 threads is spaced by at least the gap (SC-002); the first request is not delayed; changing the gap or the contact through the settings operations affects the next request; no token appears in the header {C5}

- [x] T018 [P] [US1] Add a suite-wide autouse fixture in `tests/framework/conftest.py` that replaces the installed policy's limiter by a no-wait gate (injected fake sleeper, gap 0, settings cache pointed at the test's own data folder, no `config.json` creation) for every test that does not ask for the real policy, restoring the client afterwards; site tests request the real policy explicitly through `tests/framework/site/conftest.py` (T002); add self-tests proving that a feature-001 style test using `loopback_advent` makes several real-client requests with no real wait and creates no `config.json`, and run the whole existing suite to show it passes unchanged (SC-009) {C5}

### Implementation for User Story 1

- [x] T019 [US1] Implement `src/framework/site/gate.py` (`RequestGate`) per research R-03 {C5}
- [x] T020 [US1] Implement `src/framework/site/policy.py` (`install`, the limiter callable that refreshes the header from the current settings and then calls the gate) per research R-02; add `RequestGate` to the lazy export table {C5}
- [x] T021 [US1] Extend the gateway `src/framework/users/_aocd.py`: import and export `http`, `AOC_TZ`, `NON_ANSWER`, `coerce`, and `get_soup` (aocd's `_get_soup`), and call `framework.site.policy.install(client=http)` after the aocd imports; update `tests/framework/users/_aocd/unit/test_gateway.py` (exports now the nine of feature 002 plus these five; importers still only the gateway) and `integration/test_gateway_order.py` (importing `framework.site.policy` first still configures aocd before aocd loads, and installing never creates a file) {C5}
- [x] T022 [P] [US1] Write guard tests in `tests/framework/site/policy/unit/test_aocd_guard.py`: the installed `advent-of-code-data` equals the verified `2.2.0` with a message saying to re-verify research R-01, R-02 and R-05 on an upgrade; `aocd.utils.http` exposes `pool_manager.headers`, `_limiter`, `get`, `post`; a spy proves both `get` and `post` call `_limiter` (so the replacement takes effect); `aocd.models.http` is the same object as `aocd.utils.http` {C5}

**Checkpoint**: every request is identified and spaced; US1 is demonstrable on its own (the fake site shows it).

---

## Phase 4: User Story 4 - A puzzle that is not open yet is never requested (Priority: P2) {C6}

**Goal**: before a puzzle's opening moment no request for it reaches the site and the caller learns the remaining time.

**Independent Test**: with the clock before and after a puzzle's opening, input, page and submission requests make 0 requests before the opening and work normally after it.

### Tests for User Story 4

- [x] T023 [P] [US4] Write unit tests in `tests/framework/site/unlock/unit/test_unlock.py` with time-machine: `opening_moment` is midnight America/New_York of the December day (including a year where daylight saving applies), `time_until_unlock` is the exact remainder and zero once open, the exact opening instant counts as open, `require_unlocked` raises `PuzzleNotUnlockedError` naming year, day and remaining time, an invalid year or day raises `InvalidPuzzleDateError` first, `now` is injectable {C6}
- [x] T024 [P] [US4] Write integration tests in `tests/framework/cache/puzzle/integration/test_unlock_guard.py` with the fake site: for a locked puzzle `input_data` (not cached), `title`, `examples`, `easter_eggs`, `answer_a` and `refresh_initial_page` make 0 requests and raise the error naming the remaining time; a cached input and a cached page still work offline while locked; after the opening moment the same calls make requests; `time_until_unlock()` and `is_unlocked()` agree; an owner clock error is not corrected (the site's reply stays authoritative) {C6}

### Implementation for User Story 4

- [x] T025 [US4] Implement `src/framework/site/unlock.py` per research R-06 and add it to the lazy export table {C6}
- [x] T026 [US4] In `src/framework/cache/puzzle.py` add `time_until_unlock()` and `is_unlocked()`, override `input_data` (call `require_unlocked` only when the input file is absent, then aocd's function) and guard `_request_puzzle_page` and `refresh_initial_page` before any request; update `tests/framework/cache/puzzle/unit/test_aocd_guard.py` (the redefined-method detection must also see non-callable descriptors such as the `cached_property` `input_data`, and the redefined set and signatures now include it) {C6}

**Checkpoint**: locked puzzles cost no requests; US1 and US4 both hold.

---

## Phase 5: User Story 2 - Submit an answer and get a clear result (Priority: P1) {C7, C8}

**Goal**: `submit_answer` returns a typed result, never prints, never opens a browser, never logs the answer, uses the local memory, and handles the last day.

**Independent Test**: with the fake site giving each reply in turn, submit answers and check the result kind, hint, memory contents, number of requests, no browser, and no token or answer in any log.

### Tests for User Story 2, pure parts {C7}

- [x] T027 [P] [US2] Write unit tests in `tests/framework/site/submission/unit/test_submission_pure.py` (with hypothesis for text parsing): `normalise_part` accepts `a`, `b`, `A`, `B`, `1`, `2` and refuses anything else; non-answers (`""`, `"None"`, `None`) and a part-two value equal to the part-one answer raise `SubmissionRejectedError`; `classify_reply` maps each wording of research R-01 to exactly one `SubmitKind` (right, too high, too low, wrong without hint, too soon, anything else `UNRECOGNISED`; the single "right level / already complete" wording is resolved from local knowledge: for part `a` it is `ALREADY_SOLVED`, for part `b` it is `ALREADY_SOLVED` when the part-one answer is known and `NOT_OPEN` otherwise), a wait of `1m 30s`, `45s` and `0s` parses to seconds; `decide_from_memory` implements the rules (earlier right answer and a different value is `KNOWN_WRONG`; too high bound; too low bound; non-numeric value after a hint; identical earlier value gives `KNOWN_RIGHT` or `KNOWN_WRONG` with `previous`; records starting `You gave an answer too recently` or `You don't seem to be solving the right level` are skipped; an answer file that exists decides without a request); `SubmitResult` is frozen and carries the fields of the data model {C7}
- [x] T028 [US2] Implement the pure parts of `src/framework/site/submission.py` (`SubmitKind`, `SubmitResult`, `normalise_part`, `classify_reply`, `parse_wait`, `decide_from_memory`) {C7}

### Tests for User Story 2, the flow {C8}

- [x] T029 [P] [US2] Write unit tests in `tests/framework/cache/puzzle/unit/test_submit_answer.py` with the post mocked: each outcome gives the right kind and message; judged replies (correct, wrong with or without hint, already solved) are recorded once in `post.json` and too-soon, not-open and unrecognised are not; a correct answer writes `answer_<part>_path` through the atomic private writer (mode `0600`) and never through aocd's `_save_correct_answer`; `webbrowser.open` is never called; nothing is printed (`capsys`); with `caplog` at DEBUG and a token and answer known to the test, no record, printed text, result or exception message contains either; an HTTP error status or a connection failure raises `SubmissionRequestError` and records nothing and leaves no temporary file; a dead token raises aocd's `DeadTokenError` unchanged; a memory decision makes 0 posts; the unlock guard runs before any post; the part argument and value are normalised {C8}
- [x] T030 [P] [US2] Write integration tests in `tests/framework/cache/puzzle/integration/test_submit_flow.py` with the fake site: every reply type maps to exactly one result or error (SC-004); resubmitting a judged value makes 0 requests (SC-005); the full scenario scan finds 0 tokens and 0 occurrences of the answer in logs, messages and errors (SC-007); statistics and other changing pages stay uncached and the only file written besides the memory and the answer file is none (FR-017); the last day (2024 day 25 and 2025 day 12): a correct part one with one star missing submits `"done"` for part two and the result carries `second_star`, with more stars missing nothing more is posted and `stars_missing` is reported, and the statistics request goes through the gate; concurrent submissions leave `post.json` complete {C8}

### Implementation for User Story 2 {C8}

- [x] T031 [US2] Implement the flow as methods of `CachedPuzzle` (`submit_answer(*, part, value, sleep=None)`, in `src/framework/cache/puzzle.py`, using the pure helpers of `src/framework/site/submission.py`) per research R-05 (steps 1 to 5 and 7; the wait step is added in C9): unlock guard, memory decisions, `http.post` through the gate, classification, recording of judged replies with aocd's `_save_submit_result`, the answer file, the final-day star check through `user.get_stats`, no browser, no printing, no logging of the value {C8}
- [x] T032 [US2] Change `AocUser.puzzle` in `src/framework/users/models.py` to pass the user's name to `CachedPuzzle` (new keyword-only parameter `name`, default `None`); the signature of `puzzle(*, year, day)` is unchanged; add a unit test in `tests/framework/users/models/unit/test_aoc_user.py` for it {C8}
- [x] T033 [P] [US2] Extend the guard tests in `tests/framework/site/policy/unit/test_aocd_guard.py`: `Puzzle.submit_url`, `submit_results`, `_save_submit_result`, `_is_final_day`, `unlock_time`, `User.get_stats`, `NON_ANSWER`, `coerce`, `AOC_TZ`, `_get_soup` still exist with the shapes used, and `_submit` is never called by `submit_answer` (spy) {C8}

**Checkpoint**: submission works end to end with a typed result; waiting is added next.

---

## Phase 6: User Story 3 - A too-soon reply is waited out, within a limit (Priority: P2) {C9}

**Goal**: a "too soon" reply is waited out through the injectable sleeper while the call's total wait stays within the account's limit; beyond it the call fails at once with the remaining wait.

**Independent Test**: with the fake site replying "too soon" then accepting and a fake sleeper, exactly the wait is requested once, one message says so, and the second attempt is accepted; with a wait beyond the limit nothing waits and the error carries the remaining wait.

### Tests for User Story 3

- [x] T034 [P] [US3] Write unit tests in `tests/framework/cache/puzzle/unit/test_submit_wait.py` with `FakeSleeper`: a wait within the limit is slept once (wait plus one second of margin) after one INFO log line naming the puzzle, part and seconds (no value) and the post is repeated; repeated too-soon replies stop with `SubmissionTooSoonError` when the total would exceed the limit, without sleeping again; a wait beyond the limit raises at once with `remaining` and `limit` and no sleep; a limit of 0 raises on the first too-soon reply; the limit is the account's own, else `default_wait_limit`, else 120, resolved through the settings layers for the user's name (and the default when `name` is `None`); too-soon replies are never recorded in `post.json`; `sleep` defaults to `time.sleep` and is replaced by the argument {C9}
- [x] T035 [P] [US3] Write integration tests in `tests/framework/cache/puzzle/integration/test_submit_too_soon.py` with the fake site and settings files: "too soon, 90 s left" then right ends `CORRECT` after exactly one sleep of the wait (SC-006); a wait of 300 s with the default limit raises after 0 seconds of waiting; an account with `wait_limit` 400 waits it out; changing the account limit through `set_wait_limit` applies to the next call; two accounts with different limits behave independently {C9}

### Implementation for User Story 3

- [x] T036 [US3] Add the wait-and-repeat step to the submission flow (`plan_wait` in `src/framework/site/submission.py`, the loop in `CachedPuzzle._judge`) per research R-05 step 6, with `SubmissionTooSoonError` carrying the remaining wait and the limit {C9}

**Checkpoint**: all four stories work; repeated tries are safe and convenient.

---

## Phase 7: Acceptance and Polish

### Per-module integration tests (Principle VIII) {C10}

- [x] T037 [P] Write integration tests in `tests/framework/site/errors/integration/test_errors_raised.py`: each error of the contract is raised by its real code path (invalid setting through a setter, damaged `config.json` through a setter, locked puzzle through the guard, too soon through the flow, rejected value, failed request) with the message and attributes the unit tests pin {C10}
- [x] T038 [P] Write integration tests in `tests/framework/site/identity/integration/test_identity_real_project.py`: the real project file gives `advent-of-code/0.1.0 (drotthoff@gmail.com)` and the same value reaches the `User-Agent` of a request through the real aocd client and the fake site {C10}
- [x] T039 [P] Write integration tests in `tests/framework/site/gate/integration/test_gate_with_client.py`: the gate installed on the real aocd client spaces real `get` and `post` calls of two users against the fake site with the fake clock and sleeper {C10}
- [x] T040 [P] Write integration tests in `tests/framework/site/unlock/integration/test_unlock_with_puzzle.py`: `require_unlocked` and `time_until_unlock` for a real `CachedPuzzle` around its opening moment with time-machine {C10}
- [x] T041 [P] Write integration tests in `tests/framework/site/submission/integration/test_replies_from_site.py`: every reply body of the fake site (right, too high, too low, wrong, already complete, too soon, wrong level, unrecognised) is classified from the real HTTP response text and the memory rules apply to a real `post.json` {C10}

### BDD scenarios {C10}

- [ ] T042 [P] Write the Gherkin feature `tests/framework/site/gate/bdd/features/polite_requests.feature` and steps `test_polite_requests.py` covering US1 scenarios 1 to 5 and 10 (FR-001 to FR-003, SC-001, SC-002), each scenario with a `# Covers:` comment {C10}
- [ ] T043 [P] Write `tests/framework/site/settings/bdd/features/settings.feature` and `test_settings.py` covering the settings scenarios of US1 (6 to 9) and US3 (5 to 7) and FR-004, FR-012, FR-023 to FR-025 (layers, creation, never overwritten, reload, operations, damaged file, unknown account) {C10}
- [ ] T044 [P] Write `tests/framework/site/unlock/bdd/features/locked_puzzles.feature` and `test_locked_puzzles.py` covering US4 scenarios 1 to 5 (FR-005, FR-006, SC-003) {C10}
- [ ] T045 [P] Write `tests/framework/site/submission/bdd/features/submit_answer.feature` and `test_submit_answer.py` covering US2 scenarios 1 to 10 (FR-007 to FR-010, FR-013 to FR-016, FR-022) {C10}
- [ ] T046 [P] Write `tests/framework/site/submission/bdd/features/too_soon.feature` and `test_too_soon.py` covering US3 scenarios 1 to 8 (FR-011, FR-012, SC-006) {C10}
- [ ] T047 [P] Write `tests/framework/site/errors/bdd/features/error_messages.feature` and `test_error_messages.py` covering the error-message scenarios (cause and fix, no token, no answer; FR-021) {C10}
- [ ] T048 [P] Write `tests/framework/site/identity/bdd/features/request_identity.feature` and `test_request_identity.py` covering the identification scenarios (name, version and contact, empty contact, no URL, user name or token; FR-001, SC-001) {C10}
- [ ] T049 [P] Write `tests/framework/site/policy/bdd/features/installed_policy.feature` and `test_installed_policy.py` covering the installed policy (every request kind identified and spaced, the header follows a contact or gap change, installing twice changes nothing; FR-001 to FR-003) {C10}

### Verification (no commit of its own)

- [ ] T050 Run the negative mutation checks of research R-09, **each alone** with an explicit restore and a `cmp` of the source afterwards, and confirm each makes at least one test fail (and say whether a BDD test fails): User-Agent changed, extended with anything but the contact, or missing the contact; gate removed; gap read once instead of per call; spacing lost under threads (no lock); first request delayed; sleeping beyond the limit; wait not capped; too-soon recorded in the memory; browser opened; answer printed or logged; non-answer accepted; invalid setting accepted; setter dropping other entries; `record_verified` dropping `wait_limit`; existing `config.json` overwritten or completed; unwritable folder raising; unlock guard skipped; final-day star check skipped; `_submit` called instead of the own flow {C10}
- [ ] T051 Final gates: `ruff check .`, `ruff format --check .`, `pyrefly check`, `uv run pytest` with coverage at 100% for `framework.site` and the changed modules (gate 90%), seeds 1 to 3, serial `-n 0`, each mark on its own; the feature's tests add under 5 seconds of wall-clock time (SC-008); the suite of features 001 and 002 passes unchanged (SC-009); no leftover files outside `tmp_path`; the quickstart's offline section passes {C10}

### Documentation {C11}

- [ ] T052 [P] Update `README.md` (the identification, the request gap, `config.json` and its keys with an example, the per-account `wait_limit`, `submit_answer` with the result kinds, the unlock guard, the settings operations and reload, that the owner's public address is the default contact, the known residual about aocd logging answers it reads from a page) and the layout line in `CLAUDE.md` (`aoc-data/` also holds `config.json`) {C11}
- [ ] T053 [P] Add Run 4 cases to `docs/user-acceptance-testing.md` (not run): identification of a real request (the owner prints `aocd.utils.http.pool_manager.headers['User-Agent']` after one real request and sees `advent-of-code/0.1.0 (drotthoff@gmail.com)`; no traffic capture), spacing of real requests by timestamps, a locked puzzle makes no request, a known answer is not sent again and no browser opens, an optional deliberate wrong answer then a second try within a minute (waits and succeeds), a limit lowered with `set_wait_limit` gives the error, `config.json` created with mode 600 and three defaults, a damaged `config.json` is left alone with a warning, no token or answer in the DEBUG log (counts only), and a leftover and permissions check using `"$HOME"` style commands {C11}

### Owner acceptance and merge

- [ ] T054 The owner runs the Run 4 cases of T053 and `quickstart.md` section 3 with real accounts and reports; the results are recorded in `docs/user-acceptance-testing.md` only from those reports, never marked Pass by the assistant {C12}
- [ ] T055 After the owner approves, run `/gl-mr` (owner), check `/gl-ci status`, merge in the GitLab UI, run `/gl-sync`; then move TODO-002 to Done in `local/to-do.md` {C12}

---

## Requirement coverage

| Requirement | Tasks |
|-------------|-------|
| FR-001 | T005, T006, T016, T017, T020, T042, T038, T048, T049 |
| FR-002 | T016, T017, T020, T021, T022, T042, T049 |
| FR-003 | T015, T017, T019, T042, T039, T049 |
| FR-004 | T009, T010, T011, T012, T014, T015, T043 |
| FR-005 | T023, T024, T025, T026, T044, T040 |
| FR-006 | T023, T024, T026, T029, T031, T044, T040 |
| FR-007 | T029, T030, T031, T045 |
| FR-008 | T027, T028, T030, T045, T041 |
| FR-009 | T027, T029, T030, T031, T045 |
| FR-010 | T029, T030, T031, T034, T045 |
| FR-011 | T034, T035, T036, T046 |
| FR-012 | T007, T008, T009, T011, T012, T014, T034, T043 |
| FR-013 | T029, T030, T031, T045 |
| FR-014 | T027, T029, T030, T031 |
| FR-015 | T029, T030, T031 |
| FR-016 | T027, T029, T031 |
| FR-017 | T030 |
| FR-018 | T021, T026, T032, T051 |
| FR-019 | T021, T022, T026, T033 |
| FR-020 | T002, T015, T018, T034, T051 (all tests) |
| FR-021 | T003, T004, T037, T047 |
| FR-022 | T029, T030, T031, T045 |
| FR-023 | T009, T012, T013, T014, T043 |
| FR-024 | T009, T010, T011, T043 |
| FR-025 | T008, T012, T013, T014, T043 |

| Success criterion | Tasks |
|-------------------|-------|
| SC-001 | T017, T042, T048 |
| SC-002 | T015, T017, T042 |
| SC-003 | T024, T044 |
| SC-004 | T027, T030, T045 |
| SC-005 | T030, T045 |
| SC-006 | T034, T035, T046 |
| SC-007 | T029, T030, T045 |
| SC-008 | T051 |
| SC-009 | T018, T051 |
| SC-010 | T012, T013, T043 |
| SC-011 | T009, T010, T043 |
| SC-012 | T012, T013, T043 |

## Edge-case coverage

| Edge case (spec) | Tasks |
|------------------|-------|
| Error status or connection failure on a submission | T029, T030 |
| Dead token during a submission | T029, T030 |
| Part not open | T027, T030 |
| Non-answer value; part two equal to part one | T027, T029 |
| Wrong owner clock (site stays authoritative) | T024 |
| Two programs writing at once | T010, T013, T030 |
| Wait limit zero; gap zero | T015, T034 |
| Unusable wait limit in `users.json` | T007, T009, T010 |
| Missing, empty, damaged or unusable `config.json` | T009, T010 |
| Setting changed while the file is damaged, or for an account with no record | T012 |

---

## Dependencies & Execution Order

- **Phase 1 (Setup)**: T001 and T002 first (fixtures for everything else).
- **Phase 2 (Foundational)**: T003/T004 (errors) and T005/T006 (identity) are independent of each other; T007/T008 (store) before T009 to T011 (settings read), which need the errors; T012 to T014 (operations) need T011. Blocks every story.
- **Phase 3 (US1)** needs Phase 2 (identity and settings) and fixtures; it delivers the MVP. T018 (the suite-wide fixture) must be in the same commit as the gateway install of T021, so that no existing test ever runs with a real gap.
- **Phase 4 (US4)** needs Phase 2 and the gateway of T021 (for `AOC_TZ`); independent of US1's gate.
- **Phase 5 (US2)** needs Phase 2, T021 (gateway exports), and T025 (the guard); T027/T028 pure parts first, then T029 to T033.
- **Phase 6 (US3)** needs US2's flow and the settings layers.
- **Phase 7**: the per-module integration tests (T037 to T041) and the BDD files (T042 to T049) after all implementation; T050 and T051 after them; docs T052/T053 after the API is final; T054 and T055 are the owner's.

```text
T001,T002 -> T003..T006 -> T007,T008 -> T009..T011 -> T012..T014
T014 -> T015..T022 (US1) -> T023..T026 (US4) -> T027..T033 (US2) -> T034..T036 (US3)
T036 -> T037..T041 (integration) -> T042..T049 (BDD) -> T050 -> T051 -> T052,T053 -> T054 -> T055
```

### Parallel opportunities

- T003, T005, T007 (three independent test files, after T001/T002); their implementations follow in order.
- T009 and T010; T012 and T013; T015, T016, T017 and T022; T023 and T024; T027; T029 and T030; T034 and T035.
- The five per-module integration tests (T037 to T041), the eight BDD files (T042 to T049), and the two documentation tasks (T052, T053).

## Implementation Strategy

### MVP first (User Story 1)

1. Phase 1 and Phase 2 (fixtures, errors, identity, settings).
2. Phase 3: identification and spacing for every request. Stop and validate with the fake site.
3. Then US4 (small, no new data), US2 (submission), US3 (waiting).

### Incremental delivery

Each commit slice leaves the suite green with 100% coverage on the changed modules; the gateway edit (C5) is the only change that touches code every other feature imports, so it carries its own order and guard tests.

### Notes

- [P] tasks = different files, no dependencies.
- The mutation list of T050 mirrors research R-09; every item must be caught.
- Nothing here adds a dependency, a command-line tool, or a cached item.
