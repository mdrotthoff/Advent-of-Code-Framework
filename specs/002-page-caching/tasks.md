---

description: "Task list for feature 002 - page caching"
---

# Tasks: Page Caching

**Input**: Design documents from `/specs/002-page-caching/`

**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/ (python-api.md, layout.md), quickstart.md

**Tests**: REQUIRED. Constitution Principle VIII overrides the template's "tests optional" default: every implementation task is preceded by its test tasks.

**Organization**: Tasks are grouped by user story. Each task carries a commit-slice tag `{Cnn}` naming the planned commit it belongs to.

## Format: `[ID] [P?] [Story] Description {Cnn}`

- **[P]**: Can run in parallel (different files, no dependency on an incomplete task)
- **[Story]**: US1 to US4 (user-story phases only)
- **{Cnn}**: the commit that contains the task (see "Commit slices")

## Working rules (apply to every task)

- **Tests first**: write the test task(s), run them and see them fail (red), then write the code (green). A commit contains one slice's tests **and** code together, because pre-commit runs pytest. The BDD scenarios (T027 to T030) are authored last, in their own commit, because they can only pass when all code exists; unit and integration tests stay red-first.
- **Test layout**: `tests/framework/cache/<module>/{unit,integration,bdd}/` and `tests/framework/private_files/unit/`; each test carries the mark matching its folder (`@pytest.mark.unit`, `@pytest.mark.integration`, `@pytest.mark.bdd`); `.feature` files live in `bdd/features/`; pytest-bdd step functions take no type hints for test-only names (pytest-bdd evaluates annotations). Async tests are not expected.
- **No network**: pytest-socket allows loopback only. Puzzle fetches use a loopback `pytest-httpserver` fake site with `aocd.models.URL` monkeypatched (fixtures hoisted in T001, page builders in T002); owner lookups use the injected fake `owner_of`. All page text, inputs, answers, names, and ids in tests are **made up** (never real puzzle text or inputs).
- **Isolation**: every test uses its own `tmp_path` and ephemeral loopback ports, and the shared aocd-state fixture restores environment variables, module constants, `User._token2id`, and logger filters. Tests must pass under xdist and random order (seeds 1 to 3, and serial `-n 0`).
- **Code rules (Principle VI)**: Ruff `select = ["ALL"]`, Pyrefly clean, full type annotations, Google docstrings on every module, class, and function, keyword-only parameters, DRY. No token, cookie, or session value is ever written to a cache file or a path (FR-018); log lines name files, never contents.
- **Source tree**: `src/framework/private_files.py` and `src/framework/cache/` (`errors.py`, `layout.py`, `pages.py`, `examples.py`, `puzzle.py`, `__init__.py`); edits to `src/framework/users/{_aocd,paths,store,models}.py`.
- **Constraints quoted from the design (use verbatim in code and tests)**: year is an `int` (not `bool`) `>= 2015`; day is an `int` from `1 to 25`; account id is digits only (`[0-9]+`); folders mode `0700`, files mode `0600`; example file `"version": 1`, parts `a` and `b` optional, each entry `{"input_data": str, "answer": str | null}`; at most 6 private files per day (150 per year folder).
- Every commit message and the merge request are presented for approval before they run (Principle VII). No branch is deleted. Nothing is pushed before the MR step.

## Commit slices

| Tag | Commit |
|-----|--------|
| C1 | `test(cache): share the aocd and fake-site fixtures` (hoist, page builders, fake site) |
| C2 | `refactor: extract the private atomic file helper` (`framework.private_files`) |
| C3 | `feat(cache): add the cache errors and layout` |
| C4 | `feat(cache): add page cleaning and the gateway exports` |
| C5 | `feat(cache): store each account's puzzle data by year` (`CachedPuzzle` paths, `AocUser.puzzle`) |
| C6 | `feat(cache): keep accounts apart` (`_get_prose` override, guard tests) |
| C7 | `feat(cache): share the initial page and the example data` |
| C8 | `feat(cache): refresh shared items and verify cleanup` |
| C9 | `test(cache): add BDD scenarios` |
| C10 | `docs: document the page cache` (README, CLAUDE.md, acceptance cases) |
| C11 | `docs: record the page cache acceptance results` (owner-run, after the owner reports) |

Task IDs are in dependency order within a phase; commit order is fixed by the tags.

---

## Phase 1: Setup (Shared Test Infrastructure) {C1}

- [x] T001 Move the generic fixtures `aoc_data_dir`, `configured_data_dir`, the autouse `aocd_state` (with its `aocd_loggers` helper), `fake_owner_of`/`OwnerFake`, and `loopback_advent`/`LoopbackAdvent` from `tests/framework/users/conftest.py` to a new `tests/framework/conftest.py`, leaving the users-specific fixtures (errors, fake driver, BDD steps) where they are; every feature-001 test still passes unchanged {C1}
- [x] T002 Create `tests/framework/cache/conftest.py` with made-up data and a fake Advent of Code: page builders for the initial page, the part-one-solved page, and the both-parts-solved page (each with `<title>Day D - Advent of Code Y</title>`, a signed-in header showing a made-up display name and star count, a footer, one or two `<article class="day-desc">` elements containing an example `<pre><code>` block with an `<em>` expected answer, and in solved pages a "Your puzzle answer was <code>X</code>." paragraph); a fake-site fixture on the loopback server that picks the page state and the input by the request's session cookie (two made-up accounts with distinct ids, display names, inputs, and answers), counts requests per URL, and can be told that an account solved a part; a helper that lists every file under `aoc-data` and scans them for given strings (used to prove absence of answers, names, ids, and tokens); and a helper `assert_valid_html(html)` (stdlib `html.parser` based strict check: document type present, exactly one `html`, `head`, `title`, and `body`, balanced and properly nested non-void elements, no stray closing tag) used for every cached page (FR-021) {C1}

**Checkpoint**: the whole suite is green and the fake site serves distinguishable pages per account.

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: the shared helper, the errors, the pure layout, and page cleaning. Blocks all user stories.

### Private-file helper {C2}

- [x] T003 [P] Write unit tests in `tests/framework/private_files/unit/test_private_files.py`: `ensure_private_dir(path=)` creates missing parents and leaves the final folder mode `0700`, tightens an existing looser folder; `write_private_atomic(path=, text=)` writes mode `0600`, replaces an existing file atomically (a failure during the write leaves the old file intact and no temporary file behind), creates the parent owner-only; `fsync_directory` is called after the rename (spy); `PrivatePath(...).write_text(text)` behaves like `write_private_atomic` (mode `0600`, atomic replace, a failure leaves the old file intact and no temporary file) and returns the number of characters like `Path.write_text` {C2}
- [x] T004 Implement `src/framework/private_files.py` (`PRIVATE_DIR_MODE = 0o700`, `PRIVATE_FILE_MODE = 0o600`, `ensure_private_dir`, `fsync_directory`, `write_private_atomic`, and `PrivatePath(Path)` whose `write_text` calls `write_private_atomic`) by moving the logic out of `framework.users.paths` and `framework.users.store.JsonStore.write`; change those two modules to import from it (their existing public names stay importable); all feature-001 tests stay green {C2}

### Errors and layout {C3}

- [x] T005 [P] Write unit tests in `tests/framework/cache/errors/unit/test_errors.py` for `CacheError`, `InvalidPuzzleDateError`, `InvalidAccountIdError`, `CacheDirectoryError`, `PageNotRecognisedError`, and `InitialPageUnavailableError`: each is a `CacheError`, the message states cause and fix, quotes no page text and no token, and each survives a pickle round trip {C3}
- [x] T006 Implement `src/framework/cache/errors.py` per `contracts/python-api.md` (including `CacheDirectoryError`: a cache folder cannot be created; the message names the folder and the fix) {C3}
- [x] T007 [P] Write unit tests in `tests/framework/cache/layout/unit/test_layout.py` (plus a hypothesis property): `CacheLayout(root, account_id)` rejects an account id that is not digits only (`[0-9]+`, including `""`, `"../x"`, `"1/2"`, `" 1"`); `for_puzzle(year=, day=)` rejects a year that is not an `int`, a `bool`, or below 2015, and a day that is not an `int`, a `bool`, or outside 1 to 25, creating nothing; for every valid combination all six private paths and `initial_page_staging` lie directly under `<root>/<account id>/<year>/` with the names in `contracts/layout.md` (`<year>_<DD>_input.txt`, `<year>_<DD>a_answer.txt`, `<year>_<DD>b_answer.txt`, `<year>_<DD>_post.json`, `<year>_<DD>_prose.1.html`, `<year>_<DD>_prose.2.html`, `<year>_<DD>_prose.0.html`); the shared paths lie under `<root>/prose/<year>/` and `<root>/examples/<year>/` (`..._prose.0.html`, `..._examples.json`); the layout performs no I/O {C3}
- [x] T008 Implement `src/framework/cache/layout.py` (`CacheLayout`, `PuzzlePaths`, `shared_initial_page_path`, `shared_examples_path`) using the errors from T006 {C3}

### Page cleaning {C4}

- [x] T009 [P] Write unit tests in `tests/framework/cache/pages/unit/test_pages.py` using the page builders from T002: `clean_initial_page(html=, year=, day=)` keeps only a rebuilt `<title>Day N - Advent of Code YYYY</title>` and the `<article>` elements inside a minimal `<main>` document and removes header, footer, display name, star count, forms, and every paragraph starting "Your puzzle answer was"; `sanitise_solved_page(html=, year=, day=)` keeps both articles and removes the answer paragraphs; the output parses with `aocd.examples.Page.from_raw` and yields the same articles; a page without a readable title (including no `<title>` at all and an empty string), with the title of another puzzle, without any article, or with three articles raises `PageNotRecognisedError` quoting no page text; cleaning is idempotent; the output of both functions passes `assert_valid_html` (FR-021) for the page builders, for pages with unusual nesting, and by hypothesis over generated article text; and edit the existing `tests/framework/users/_aocd/unit/test_gateway.py` (scan `src/framework/cache` as well as `src/framework/users`; the gateway exports exactly `AocdError`, `DeadTokenError`, `Example`, `ExampleParserError`, `Page`, `Puzzle`, `User`, `aocd_get_owner`, and `load_example_parser`) and `integration/test_gateway_order.py` (importing `framework.cache.pages` first still configures aocd before aocd is imported) {C4}
- [x] T010 Implement `src/framework/cache/pages.py` (`clean_initial_page(*, html, year, day)`, `sanitise_solved_page(*, html, year, day)`) on top of `aocd.examples.Page.from_raw`; first extend `src/framework/users/_aocd.py` to import and export `Page` and `Example` (from `aocd.examples`), `AocdError` and `ExampleParserError` (from `aocd.exceptions`), and `load_example_parser` (aocd's `_load_example_parser`) and update its `__all__`; the cache modules import these names only from the gateway (no direct `aocd` or `bs4` import); build the cleaned document by serialising the kept `<article>` tags into a fixed template (`<!DOCTYPE html>`, `<html lang="en-us">`, `<head>` with `<meta charset="utf-8"/>` and `<title>`, `<body><main>`), never by cutting text {C4}

**Checkpoint**: helper, errors, layout, and cleaning are done and green; user-story work can begin.

---

## Phase 3: User Story 1 - Each account's cached puzzle data is organised by year (Priority: P1) 🎯 MVP

**Goal**: everything cached for an account lands in `aoc-data/<account id>/<year>/` with aocd's own file names.

**Independent Test**: with the fake site, fetch inputs for several days in two years for one account and list the folders: every file is in that account's folder for its year, and nothing sits directly in the account folder.

### Tests for User Story 1 (write first, confirm they fail) {C5}

- [x] T011 [P] [US1] Write unit tests in `tests/framework/cache/puzzle/unit/test_paths_and_validation.py`: constructing a `CachedPuzzle` for a valid year and day creates the account's year folder with mode `0700` and reassigns `input_data_path`, `answer_a_path`, `answer_b_path`, `submit_results_path`, `prose1_path`, `prose2_path` to the `PuzzlePaths` values and `prose0_path` to the private staging path; the stored path attributes are `PrivatePath` instances; an invalid year or day raises `InvalidPuzzleDateError` before any file or folder exists (assert the data folder is untouched); a year folder that cannot be created (parent made read-only) raises `CacheDirectoryError` naming the folder and leaves no partial file; empty or non-UTF-8 private files of that puzzle are removed with a WARNING that names the file and not its contents, other files are left alone; files in the old flat layout (`<account id>/<year>_<DD>_*`) are never read, moved, or deleted; a token-looking value used as the token never appears in any path or log record {C5}
- [x] T012 [P] [US1] Write integration tests in `tests/framework/cache/puzzle/integration/test_layout_in_use.py` with the fake site: `input_data` for year 2025 day 1 is saved as `<account id>/2025/2025_01_input.txt` mode `0600` and nowhere else; saving answers, the submit record, and solved pages puts them beside the input with the layout's names and mode `0600`; two years give two year folders with no cross-year files; a user whose token is replaced by one of a different account (explicit `allow_owner_change`) uses the new account's folders and the old account's folders are byte-for-byte unchanged; the first puzzle of a user with no recorded account verifies and records it (feature-001 behaviour) and stores in the new layout; caching all 25 days of two years leaves no account-root puzzle file and no folder with more than 150 puzzle files (SC-001); a simulated failure while aocd writes an answer, a page copy, or the submit record leaves the previous file intact, and every file aocd writes has mode `0600`; a page saved as received (a solved page) is byte-identical to the served text {C5}

### Implementation for User Story 1 {C5}

- [x] T013 [US1] Implement the first part of `src/framework/cache/puzzle.py`: `CachedPuzzle(*, year, day, user, layout)` as a subclass of `Puzzle` (obtained through the gateway), validation first, `ensure_private_dir` for the year folder, path reassignment after `super().__init__`, removal of damaged private files, wrapping an `OSError` from `ensure_private_dir` in `CacheDirectoryError`, and assigning `PrivatePath` objects to the path attributes so aocd's own writes are atomic and owner-only (no override of `_save_correct_answer` or `_save_submit_result`); create `src/framework/cache/__init__.py` exporting `CachedPuzzle`, `CacheLayout`, `PuzzlePaths`, and the errors {C5}
- [x] T014 [US1] Change `AocUser.puzzle(*, year, day)` in `src/framework/users/models.py` to build a `CachedPuzzle` (lazy import at call time, per research R-07) with `CacheLayout(root=<the aoc-data folder>, account_id=<recorded account id>)`, keeping the signature, the token verification, the memo priming, and the errors; update the feature-001 tests that assert the old flat folder contents (find them with `grep -rn "data_dir\|_input.txt" tests/framework/users`) to the year layout; add a unit test that the returned object is a `CachedPuzzle` and an aocd `Puzzle` {C5}

**Checkpoint**: layout works end to end for one account; US1 is demonstrable on its own.

---

## Phase 4: User Story 2 - One account never sees another account's answers or inputs (Priority: P1)

**Goal**: no file of another account is ever read, even through aocd's own cross-account lookups, and no request is made when a usable cached page exists.

**Independent Test**: cache a solved page and an input with recognisable text for account B; request the same puzzle for account A against a fake site that serves different content; A receives only its own data and none of B's text reaches A's results or example parsing.

### Tests for User Story 2 (write first, confirm they fail) {C6}

- [x] T015 [P] [US2] Write unit tests in `tests/framework/cache/puzzle/unit/test_get_prose.py`: the override returns, in order, the account's own part-two page, its own part-one page (both through `sanitise_solved_page`, so no "Your puzzle answer was" paragraph), the shared initial page, and otherwise requests the page once and repeats the lookup; `force_precheck=True` is accepted and changes nothing (no request when any usable copy exists); an unreadable page raises `PageNotRecognisedError`; nothing in another account's folder is opened (spy on `Path.open`/`read_text`) {C6}
- [x] T016 [P] [US2] Write integration tests in `tests/framework/cache/puzzle/integration/test_isolation.py` with the fake site and two accounts: account B's solved page and input (in the new layout and also placed upstream-style at `<B id>/<year>_<DD>_prose.1.html` and `<B id>/<year>_<DD>_input.txt`) are never returned, read, or passed to an example parser for account A (the parser receives no real inputs); A's `title`, `examples`, and `easter_eggs` come from A's pages or the shared initial page only; no request is made by `examples` or `easter_eggs` when a usable page is cached (count requests); B's text and B's answers appear nowhere in A's folders {C6}
- [x] T017 [P] [US2] Write guard tests in `tests/framework/cache/puzzle/unit/test_aocd_guard.py`: the installed `advent-of-code-data` version (read with `importlib.metadata.version`) equals the verified `2.2.0` and the failure message says to re-verify research R-01 and R-03 on an upgrade; aocd's own unmodified `Puzzle._get_prose` and `examples._get_unique_real_inputs` find nothing in the new layout (the upstream cross-account globs match no file); the methods this feature overrides are exactly `_get_prose`, `_get_examples`, and `_request_puzzle_page`, and they still exist on `Puzzle` with the expected parameters; a spy proves aocd's write sites (`_request_puzzle_page`, `_save_correct_answer`, `_save_submit_result`) call `PrivatePath.write_text`; a scan of the installed aocd source for `.glob(` and `glob.glob(` call sites against an allow-list (`_get_prose`, `examples._get_unique_real_inputs`, and the cookie helper that is never called) fails if a new cross-account lookup appears {C6}

### Implementation for User Story 2 {C6}

- [x] T018 [US2] Implement `CachedPuzzle._get_prose(force_precheck=False)` in `src/framework/cache/puzzle.py` per research R-03 and `contracts/python-api.md` (own part-two page, own part-one page, both sanitised; the shared initial page; the staged initial page through `clean_initial_page`; then one request and the same lookups, else raise aocd's `AocdError`; `force_precheck` ignored and documented), and a minimal `_get_examples(parser_name="reference")` replacement that parses `_get_prose(force_precheck=True)` with `Page.from_raw` and calls the parser from `load_example_parser` with an empty list of real inputs (returning `[]` and a warning naming only the error class on any failure), so no real input of any account can reach a parser; keep the debug logging style of aocd without logging page text {C6}

**Checkpoint**: layout and isolation both hold; this is the MVP (US1 + US2).

---

## Phase 5: User Story 3 - The initial puzzle page and the example data are shared (Priority: P2)

**Goal**: the first account to fetch an initial page or example data pays for it; every other account reuses the saved copy, which holds nothing account-specific.

**Independent Test**: with a request-counting fake site, account A fetches a puzzle's initial page and example data; account B asks for the same and the site sees no second request for them; B receives identical data and the shared files contain no answer, input, name, id, or token.

### Tests for User Story 3 (write first, confirm they fail) {C7}

- [x] T019 [P] [US3] Write unit tests in `tests/framework/cache/examples/unit/test_examples.py`: `read_shared_examples(path=)` returns `None` for a missing file and for a damaged one (invalid JSON, `"version"` other than the integer 1, missing or non-object `parts`, a part that is not a list, an entry without a string `input_data`, an `answer` that is neither a string nor `null`) and logs a WARNING that quotes no content; `merge_parts(stored=, extracted=)` adds a part that is not stored and never replaces a stored part; `replace_parts(...)` replaces exactly the supplied parts; `to_examples(data=)` joins entries with identical `input_data` into one `Example(input_data, answer_a, answer_b)` in first-seen order with `extra=None`; an example with no answer is kept under part `a` with `null`; `write_shared_examples` writes mode `0600`, sorted keys, trailing newline, atomically (a failure leaves the old file) and creates `examples/<year>/` owner-only; round trip read(write(x)) == x {C7}
- [x] T020 [P] [US3] Write unit tests in `tests/framework/cache/puzzle/unit/test_publish.py`: after a fetch of an initial page `_request_puzzle_page` leaves a cleaned copy at the shared path (title and articles only; none of the made-up display name, star count, header, footer, form, or answer text) and **no staging file**; an existing shared page is not overwritten; a page that cannot be cleaned publishes nothing, keeps the private staging file (which `_get_prose` does not read), and raises `PageNotRecognisedError`; the published page passes `assert_valid_html` (FR-021); a fetch of a solved page publishes nothing; the raw page never exists at the shared path at any moment (spy on writes) {C7}
- [x] T021 [P] [US3] Write integration tests in `tests/framework/cache/examples/integration/test_sharing.py` with the fake site: account A's first `examples` call fetches and writes `examples/<year>/<year>_<DD>_examples.json`; account B's call makes zero requests for the initial page and for examples (SC-003) and returns equal `Example` lists; part-one-only data is stored from the initial page and part two is **added** when an account that solved part one provides its page, leaving part one byte-for-byte unchanged; a later extraction that differs for a stored part changes nothing; a damaged shared example file is rebuilt; two threads writing the same shared file leave one complete valid file; with pages carrying each account's answers, display name, input, and id, a scan of every file under `prose/` and `examples/` finds none of them and no token (SC-004, SC-005); an extraction with no example data writes nothing; every file under `prose/` passes `assert_valid_html` {C7}

### Implementation for User Story 3 {C7}

- [x] T022 [US3] Implement `src/framework/cache/examples.py` (`SharedExamples` typed structure, `read_shared_examples`, `from_examples`, `merge_parts`, `replace_parts`, `to_examples`, `write_shared_examples`) per `contracts/layout.md`, using `write_private_atomic` and the new `ensure_private_tree` in `src/framework/private_files.py` (every folder below `aoc-data` down to the file owner-only; tests in `tests/framework/private_files/unit/test_private_tree.py`) {C7}
- [x] T023 [US3] In `src/framework/cache/puzzle.py` implement the publish step in `_request_puzzle_page` (call aocd, then clean the private staging initial page, write it to the shared path if absent, delete the staging file) and extend the `_get_examples(parser_name="reference")` replacement introduced in C6 (research R-03 and R-05; `_get_prose` no longer reads the staging file, and the publish step removes any stale one before the request): read the shared file, parse the sanitised page with `Page.from_raw` and the parser from `load_example_parser` called with an empty list of real inputs (returning `[]` with a warning on any parser error) only when a part is missing, merge missing parts, write if changed, return the rebuilt list; with part one stored and no solved page of the account's own, neither the parser nor the site is touched {C7}

**Checkpoint**: sharing works; US1 to US3 are all demonstrable.

---

## Phase 6: User Story 4 - Cleaning up and refreshing (Priority: P3)

**Goal**: the owner can remove an account's cached data completely and can explicitly refresh a shared item; nothing expires on its own.

**Independent Test**: cache data for two accounts and the shared items; remove one user with its data and confirm only that account's folder is gone; refresh one shared item and confirm it is fetched again while everything else is unchanged.

### Tests for User Story 4 (write first, confirm they fail) {C8}

- [x] T024 [P] [US4] Write unit tests in `tests/framework/cache/puzzle/unit/test_refresh.py`: `refresh_initial_page()` replaces the shared page atomically only after a successful fetch of an initial-state page, and raises `InitialPageUnavailableError` (shared page untouched) when the account's page is already a solved page, while a failed fetch propagates aocd's own error and leaves the old page untouched; `refresh_examples()` re-extracts from the account's best sanitised page and replaces exactly the parts it supplies, leaving the others, and returns the rebuilt list; `refresh_examples()` requests the page once, a failed request raises the underlying error and leaves the stored data untouched, and a page fetched in the solved state is saved as the account's solved page and its part-two examples are added; neither method changes any private file other than staging, that solved page, and the answer files aocd itself saves from it; the page replaced by `refresh_initial_page()` passes `assert_valid_html` (FR-021) {C8}
- [x] T025 [P] [US4] Write integration tests in `tests/framework/cache/puzzle/integration/test_cleanup.py` with the fake site and time-machine: advancing the clock by years triggers no request and no change to any cached item (FR-009); `remove_user(name=, purge_data=True)` removes all of that account's year folders and leaves the other account's folders and `prose/` and `examples/` untouched, while `purge_data=False` leaves the data in place (FR-019); after the user's statistics are requested through the fake site (`get_stats`), no file other than the puzzle files of the layout exists under `aoc-data` {C8}

### Implementation for User Story 4 {C8}

- [x] T026 [US4] Implement `CachedPuzzle.refresh_initial_page()` and `CachedPuzzle.refresh_examples()` in `src/framework/cache/puzzle.py` per research R-09 and `contracts/python-api.md` (`refresh_examples` requests the current page first); `remove_user` needs no code change (verify only) {C8}

**Checkpoint**: all four stories work independently.

---

## Phase 7: Acceptance and Polish

### BDD scenarios {C9}

- [x] T027 [P] Write the Gherkin feature `tests/framework/cache/layout/bdd/features/layout_by_year.feature` and steps `tests/framework/cache/layout/bdd/test_layout_by_year.py` covering the layout parts of US1 acceptance scenarios 1 to 7 (paths by year, invalid year or day), the feature `tests/framework/cache/errors/bdd/features/error_messages.feature` with `test_error_messages.py` covering the error-message scenarios (cause and fix, no token, FR-016, FR-017, FR-018), and the puzzle-level US1 scenarios in `tests/framework/cache/puzzle/bdd/`, each scenario citing its requirements in a `# Covers:` comment (FR-001 to FR-003, FR-012, FR-013, FR-014, FR-017) and write `tests/framework/private_files/bdd/features/private_writes.feature` with `test_private_writes.py` covering atomic owner-only writes (FR-015; feature 001 FR-006: a failed write leaves the previous file and no temporary file, files are owner-only, a replaced file is complete) because every framework module has BDD tests (constitution VIII) {C9}
- [x] T028 [P] Write `tests/framework/cache/puzzle/bdd/features/account_isolation.feature` and `test_account_isolation.py` covering US2 scenarios 1 to 4 (FR-008) {C9}
- [x] T029 [P] Write `tests/framework/cache/examples/bdd/features/shared_items.feature` and `test_shared_items.py` covering US3 scenarios 1 to 8 (FR-004 to FR-007, FR-016, FR-021) {C9}; the page-cleaning scenarios (3, 6, 8) go in their own `tests/framework/cache/pages/bdd/` files, as the BDD folders mirror the source modules
- [x] T030 [P] Write `tests/framework/cache/puzzle/bdd/features/cleanup_and_refresh.feature` and `test_cleanup_and_refresh.py` covering US4 scenarios 1 to 4 (FR-009, FR-010, FR-019, FR-021 for the refreshed page) {C9}

### Verification (no commit of its own)

- [x] T031 Run the negative mutation checks of research R-10, **each alone** with an explicit restore and a `cmp` of the source afterwards, and confirm each makes at least one test fail: read another account's folder; keep the raw initial page in the shared folder; store page text in the shared example file; store `extra`; replace a stored example part on a later request; skip removing answer paragraphs; write a shared file non-atomically; accept year 2014 or day 26; write a token-bearing string into a cached file; skip the owner-only mode on a written file; restore `force_precheck` cross-account behaviour in `_get_prose`; assign a plain `Path` instead of `PrivatePath`; make `PrivatePath.write_text` write non-atomically; pass another account's real input to the parser; build the cleaned page by cutting the raw text instead of serialising parsed tags
- [x] T032 Final gates: `ruff check .`, `ruff format --check .`, `pyrefly check`, `uv run pytest` with coverage at 100% for `framework.cache` and `framework.private_files` (gate 90%), seeds 1 to 3, serial `-n 0`, and each mark on its own; no leftover files outside `tmp_path`; the quickstart's offline section passes

### Documentation {C10}

- [x] T033 [P] Update `README.md` (the cache layout, the shared folders, `refresh_initial_page`/`refresh_examples`, that old flat files are ignored and can be deleted, the limitation that `Example.extra` is not kept) and the layout line in `CLAUDE.md` (`aoc-data/` description) {C10}
- [x] T034 [P] Add Run 3 cases to `docs/user-acceptance-testing.md` (not run): layout by year on a real account (names only), second account sees no data of the first, shared initial page contains no display name (owner opens and looks, no paste), shared examples hold no answers, part-two examples appear after solving part one, purge removes only the named account; and a leftover/permissions check using `"$HOME"` style commands {C10}

### Owner acceptance and merge

- [x] T035 The owner runs the Run 3 cases of T034 and `quickstart.md` section 3 with real accounts and reports; the results are recorded in `docs/user-acceptance-testing.md` only from those reports, never marked Pass by the assistant {C11}
- [x] T036 After the owner approves, run `/gl-mr` (owner), check `/gl-ci status`, merge in the GitLab UI, run `/gl-sync`; then move TODO-001 to Done in `local/to-do.md`

---

## Requirement coverage

| Requirement | Tasks |
|-------------|-------|
| FR-001 | T007, T008, T011, T012, T013, T027 |
| FR-002 | T007, T012, T013, T027 |
| FR-003 | T007, T012, T013, T027 |
| FR-004 | T009, T010, T020, T021, T023, T029 |
| FR-005 | T019, T021, T022, T023, T029 |
| FR-006 | T019, T021, T022, T029 |
| FR-007 | T019, T021, T023, T029 |
| FR-008 | T015, T016, T017, T018, T028 |
| FR-009 | T025, T030 |
| FR-010 | T024, T026, T030 |
| FR-011 | T025 |
| FR-012 | T012, T027 |
| FR-013 | T012, T014, T027 |
| FR-014 | T011, T027 |
| FR-015 | T003, T004, T011, T012, T013, T017, T019, T021, T027 |
| FR-016 | T011, T019, T021, T029 |
| FR-017 | T005, T007, T008, T011, T027 |
| FR-018 | T005, T011, T021 |
| FR-019 | T025, T030 |
| FR-020 | T001, T002 (offline fixtures), all integration tests |
| FR-021 | T002, T009, T010, T020, T021, T024, T029, T030 |

| Success criterion | Tasks |
|-------------------|-------|
| SC-001 | T012 |
| SC-002 | T016, T028 |
| SC-003 | T021 |
| SC-004 | T021 |
| SC-005 | T011, T021 |
| SC-006 | T007, T012 (predictable names), T033 |
| SC-007 | T032 |
| SC-008 | T009, T020, T021, T024 |

## Edge-case coverage

| Edge case (spec) | Tasks |
|------------------|-------|
| Existing shared example file, different later data for a stored part | T019, T021 |
| Two processes write the same shared item | T021 |
| Damaged or empty cached item | T011, T019, T021 |
| Page with no recognisable example data | T021 |
| Year before 2015, day outside 1 to 25, non-integer | T007, T011 |
| Folders cannot be created (permissions, full disk) | T003, T005, T011, T013 (`CacheDirectoryError`, nothing partial) |
| Token in text to be saved | T011, T021 |
| Old flat files from feature 001 | T011, T027 |

---

## Dependencies & Execution Order

### Phase dependencies

- **Phase 1 (Setup)**: T001, then T002.
- **Phase 2 (Foundational)**: needs Phase 1 for fixtures; T003/T004 (helper), T005/T006 (errors), T007/T008 (layout, needs errors), T009/T010 (cleaning, needs errors); blocks all user stories.
- **Phase 3 (US1)** needs Phase 2. **Phase 4 (US2)** needs US1 (same class). **Phase 5 (US3)** needs US2 (`_get_prose` reads the shared page) and T010. **Phase 6 (US4)** needs US3.
- **Phase 7**: BDD (T027 to T030) after all implementation; T031 and T032 after BDD; docs T033, T034 after the API is final; T035 and T036 last.

### Dependency graph

```text
T001 -> T002 -> (all cache tests)
T003 -> T004 (private_files) ----------------------------------------------> T013, T022
T005 -> T006 (errors) -> T007 -> T008 (layout) ----------------------------> T011..T014
T006 -> T009 -> T010 (pages) ----------------------------------------------> T015, T018, T020, T023
T008,T010 -> T011,T012 -> T013 -> T014                                       (US1, C5)
T013 -> T015,T016,T017 -> T018                                               (US2, C6)
T018,T010,T004 -> T019,T020,T021 -> T022 -> T023                             (US3, C7)
T023 -> T024,T025 -> T026                                                    (US4, C8)
T026 -> T027..T030 (BDD, C9) -> T031 -> T032 -> T033,T034 (C10) -> T035 (owner) -> T036
```

### Within each story

Test tasks (red) -> implementation (green) -> integration tests; unit and integration tests of one slice ship in that slice's single commit.

### Parallel opportunities

- T003, T005, T007, T009 (four independent test files, after T002); their implementations follow in order (T006 before T008 and T010).
- T011, T012 (US1 tests); T015, T016, T017 (US2 tests); T019, T020, T021 (US3 tests); T024, T025 (US4 tests).
- T027 to T030 (four BDD files) and T033, T034 (docs) are independent files.

### Parallel example: Foundational tests

```text
Task: "Unit tests for private files in tests/framework/private_files/unit/test_private_files.py"        (T003)
Task: "Unit tests for cache errors in tests/framework/cache/errors/unit/test_errors.py"                  (T005)
Task: "Unit tests for the layout in tests/framework/cache/layout/unit/test_layout.py"                    (T007)
Task: "Unit tests for page cleaning in tests/framework/cache/pages/unit/test_pages.py"                   (T009)
```

### Parallel example: User Story 2 tests

```text
Task: "Unit tests for _get_prose in tests/framework/cache/puzzle/unit/test_get_prose.py"                 (T015)
Task: "Integration isolation tests in tests/framework/cache/puzzle/integration/test_isolation.py"        (T016)
Task: "Guard tests in tests/framework/cache/puzzle/unit/test_aocd_guard.py"                              (T017)
```

---

## Implementation Strategy

### MVP first (User Story 1 + User Story 2)

1. Phase 1 and Phase 2 (helper, errors, layout, cleaning).
2. Phase 3 (US1): the per-year layout for one account.
3. Phase 4 (US2): isolation. Together these two stories are the MVP: a manageable layout that cannot leak another account's answers or inputs.
4. **Stop and validate**: run the offline gates, then optionally a manual look at the folder names with two accounts (`quickstart.md` section 2).

### Incremental delivery

1. Add US3 (sharing) and test the request counts and shared-file contents.
2. Add US4 (refresh and cleanup).
3. Add BDD, mutation checks, docs, then the owner's acceptance run.
4. Merge request after the owner's results are recorded.

### Notes

- Tests first, one slice per commit, each commit message approved before it runs.
- The aocd version is pinned and guarded (T017); on an upgrade, re-verify research R-01 and R-03 before changing the pin.
- Nothing in this feature touches throttling, request headers, or submission behaviour (feature 003).
