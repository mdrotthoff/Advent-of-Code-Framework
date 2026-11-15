# Research: Page Caching

Decisions for [plan.md](plan.md). Facts about aocd were verified by reading the installed
`advent-of-code-data` 2.2.0 source (`aocd/models.py`, `aocd/examples.py`, `aocd/utils.py`); nothing
upstream is modified. No open clarification marker remained after `/speckit-clarify`.

## R-01: What aocd does today (the facts the design rests on)

- **Per-puzzle paths are plain instance attributes** set in `Puzzle.__init__`, all derived from
  `user.memo_dir` (`aoc-data/<account id>`): `input_data_path`, `answer_a_path`, `answer_b_path`,
  `submit_results_path`, `prose1_path`, `prose2_path`. `prose0_path` is
  `aoc-data/prose/<year>_<day>_prose.0.html`. They are read when used, and writes create missing parents
  (`atomic_write_file` and `_ensure_intermediate_dirs`). They can therefore be reassigned after
  construction.
- **`_request_puzzle_page`** fetches the page and writes the **raw** page text to `prose2_path` (both parts
  solved), `prose1_path` (part one solved) or `prose0_path` (initial state), each only if absent. It also
  saves the account's real answers from the "Your puzzle answer was" paragraphs.
- **`_get_prose(force_precheck)`** with `force_precheck=True` globs `aoc-data/*/<year>_<day>_prose.1.html`
  and `.2.html` **over all accounts**; if nothing matches it requests the page (a network call). It then
  returns, in order, the own solved copy, **another account's solved copy** (`aoc-data/*/...`), the initial
  copy. `examples` and `easter_eggs` use `force_precheck=True`; `title` uses `False`.
- **`examples._get_unique_real_inputs`** globs `aoc-data/*/<year>_<day>_input.txt` over all accounts and
  hands **every account's real input** to example parsers that want them (`uses_real_datas`; the default
  reference parser does not).
- **aocd caches no parsed examples**; `Puzzle.examples` re-parses the prose on every call.
- **Page structure**: `Page.from_raw(html)` (public in `aocd.examples`) needs `<title>Day N - Advent of
  Code YYYY</title>` and one or two `<article>` elements and exposes `soup`, `article_a`, `article_b`,
  `year`, `day`. The signed-in header (with the account's display name) and footer are outside the
  articles; the account's real answers are in `<p>Your puzzle answer was <code>...</code>.</p>` paragraphs
  inside the articles of solved pages.
- **Reads** (every `read_text`, `is_file`, and `glob` in `aocd/models.py`, `aocd/examples.py`, and
  `aocd/cookies.py`): the input, the answers, the submit record, and the page-copy existence checks read
  only the path attributes that `CachedPuzzle` reassigns, so they cannot leave the account's year folder.
  Cross-account reads exist at exactly two places: the globs inside `_get_prose` and
  `examples._get_unique_real_inputs` (reached only from aocd's `_get_examples`). The cookie helpers read
  token files and are never used by this project.

**Consequences.** (1) Splitting the folders by year makes both cross-account globs match nothing: the
privacy leak closes, but with `force_precheck=True` aocd would then issue a **network request on every
`examples`/`easter_eggs` call** because it never finds an "unlocked" copy. (2) aocd writes the raw initial
page, header included, wherever `prose0_path` points. (3) Examples are not shared or cached by aocd at
all.

## R-02: Layout and file names

- **Decision**: private files at `aoc-data/<account id>/<year>/<year>_<day:02d>_input.txt`,
  `<year>_<day:02d>a_answer.txt`, `<year>_<day:02d>b_answer.txt`, `<year>_<day:02d>_post.json`,
  `<year>_<day:02d>_prose.1.html`, `<year>_<day:02d>_prose.2.html` (aocd's own names, unchanged). Shared:
  `aoc-data/prose/<year>/<year>_<day:02d>_prose.0.html` (cleaned initial page) and
  `aoc-data/examples/<year>/<year>_<day:02d>_examples.json`. Details in
  [contracts/layout.md](contracts/layout.md).
- **Rationale**: keeping aocd's file names means aocd's own read/write code works unchanged on the
  reassigned paths; at most 6 files per day x 25 days = 150 per folder (SC-001).
- **Alternatives**: a folder per day (more folders, no gain); changing the file names (would require
  overriding every aocd read/write); keeping the shared folders flat (about 300 files per folder over
  twelve years; rejected for the same manageability reason as the private folders, clarification 2026-11-08).

## R-03: Isolation of accounts (FR-008)

- **Decision**: `CachedPuzzle` **overrides `_get_prose`** with a version that never looks at another
  account's folder and never requests a page when any usable copy exists. Order: own `prose2`, own `prose1`
  (both with answer paragraphs removed, R-04), the shared initial page, then request the page and repeat
  the same lookups, else raise aocd's `AocdError`. `force_precheck` is accepted and ignored. The year-split
  layout additionally makes aocd's remaining cross-account glob (`_get_unique_real_inputs`) match nothing,
  so no other account's real input can reach an example parser; no real inputs are passed at all.
  `_get_examples` is **replaced, not wrapped**: it parses the sanitised page with `Page.from_raw`, loads the
  parser through the gateway (`load_example_parser`, aocd's `_load_example_parser`), calls it with an empty
  list of real inputs, and returns `[]` with a warning on any parser error, as aocd does. No aocd code path
  used by this feature then reaches either cross-account lookup.
- **Guard tests** (failing tests are the alarm): (a) a test pins the installed `advent-of-code-data` version
  (`importlib.metadata.version`; aocd has no `__version__`) to the verified version and fails with an instruction to re-verify R-01 on upgrade; (a2) a scan of the installed aocd source for `.glob(` and `glob.glob(` call sites against an allow-list
  (`_get_prose`, `_get_unique_real_inputs`, and the cookie helper that is never called) fails if a new
  cross-account lookup appears; (b) behaviour tests build account B's
  solved page and input with recognisable text in the new layout and in a deliberately mis-placed
  upstream-style location (`aoc-data/<B id>/<year>_<day>_prose.1.html`), then show account A never reads or
  returns it, never gives it to a parser, and makes no extra network request; (c) a test calls aocd's own
  unmodified `Puzzle._get_prose` on the reassigned paths to prove the upstream glob finds nothing in the new
  layout, so a future upstream change to that glob is noticed.
- **Rationale**: relying on the glob mismatch alone would be accidental and would cost a request per call
  (R-01); an explicit override states the rule and keeps it testable.
- **Alternatives**: no override, rely on the layout (rejected, R-01 consequence 1); monkeypatching aocd
  module functions (global, affects other users of aocd in the process); filtering paths by account at
  the filesystem level (cannot stop an upstream glob).

## R-04: The initial page: staging, cleaning, publishing (FR-004, clarification 1)

- **Decision**: `prose0_path` is reassigned to a **private staging file** in the account's year folder
  (`<year>_<day>_prose.0.html`). aocd writes the raw initial page there. `CachedPuzzle._request_puzzle_page`
  calls the aocd implementation and then, if the staging file exists: cleans it
  (`pages.clean_initial_page`), writes the cleaned text to the shared path with an atomic private write if
  no shared copy exists yet, and **deletes the staging file**. The raw page, with its header, therefore
  never exists outside the account's own folder and never for longer than the request. `_get_prose` never reads the staging file, and a leftover one is removed before the next request. The cleaned
  page's title is rebuilt from the requested year and day, and the page's own title must agree with
  them, so a page for another puzzle is never published under this one.
- **Cleaning rule** (`framework.cache.pages`): parse with aocd's `Page.from_raw`, keep only the `<title>`
  (rebuilt from the page's year and day) and the `<article>` elements; remove every paragraph that starts
  with "Your puzzle answer was"; emit a minimal HTML document (`<title>` plus `<main>` with the articles).
  The document is built by serialising the kept `<article>` tags from the parsed tree into a fixed template
  (`<!DOCTYPE html>`, `<html lang="en-us">`, `<head>` with `<meta charset="utf-8"/>` and `<title>`,
  `<body><main>`), so the result is well-formed by construction (FR-021); string slicing and regular
  expressions are not used. "Clean" is used for the initial page (header, footer, and forms dropped);
  "sanitise" for an account's own solved page when it is read (R-03; the answer paragraphs dropped, so
  example parsing never sees real answers); both yield the same document shape.
- **Failure**: a page that `Page.from_raw` cannot parse raises `PageNotRecognisedError`; nothing is
  published, the private staging file is left in place and is not read by `_get_prose` (a page that cannot
  be cleaned cannot be used), and the error message names the puzzle but quotes no page text.
- **A solved account cannot publish an initial page.** aocd writes `prose0_path` only when the fetched
  page is in the initial state. An account that already solved part one therefore adds nothing to the
  shared initial pages; this also bounds explicit refresh (R-09).
- **Rationale**: private staging avoids ever putting a raw page into a shared folder, so there is no
  window in which another process could read the fetching account's display name.
- **Alternatives**: point `prose0_path` at the shared folder and clean in place (a raw page is briefly
  shared; rejected); share the raw page (leaks the display name; rejected by clarification 1); do not share
  the page (rejected by clarification 1).

## R-05: The shared example store (FR-005 to FR-007, clarification 2)

- **Decision**: `CachedPuzzle._get_examples` is overridden. Steps: read the shared example file (a damaged
  or unreadable file counts as missing, with a warning that quotes no content); if both parts are stored,
  rebuild and return `Example` tuples; otherwise run the example parser on the sanitised page with no
  real inputs (our own `_get_examples`, R-03), split the result by part, **add only the parts that
  are not stored yet**, write the merged file atomically if it changed, and return the rebuilt list.
- **Format** (details in [contracts/layout.md](contracts/layout.md)): JSON with `"version": 1` and a `parts`
  object whose optional keys `a` and `b` each hold a list of `{"input_data": str, "answer": str | null}`.
  Part `a` holds the entries whose `answer_a` is set, part `b` those whose `answer_b` is set; an example with
  no answer at all is kept under `a` with a `null` answer so that it is not lost. Rebuilding joins entries
  with identical `input_data` into one `Example(input_data, answer_a, answer_b)` in first-seen order.
- **`extra` is not stored.** The spec limits the shared file to example inputs and expected answers
  (FR-006), so `Example.extra` is dropped and rebuilt examples carry `extra=None`. If a future parser needs
  `extra`, that needs a spec amendment; noted as a known limitation.
- **Rationale**: per-part fill-in lets part-two examples appear once any account solves part one without
  letting a later page change what is stored; storing parsed data only keeps pages, answers, and names out.
- **Alternatives**: store whole examples as aocd returns them (breaks per-part rules); store the sanitised
  pages and parse each time (shares more text than needed, and re-parses on every call).

## R-06: A shared helper for private, atomic writes

- **Decision**: new module `framework/private_files.py` with `PRIVATE_DIR_MODE`, `PRIVATE_FILE_MODE`,
  `ensure_private_dir(path)`, `fsync_directory(path)`, and `write_private_atomic(path, text)` (temporary
  owner-only file in the same folder, flush and `fsync`, rename over the target, fsync the folder, remove
  the temporary file on any error), and `PrivatePath(Path)`, a path class whose `write_text(...)` calls
  `write_private_atomic`. `framework.users.paths` and `framework.users.store` import from it
  (existing names stay importable); behaviour and tests of feature 001 are unchanged.
- **Rationale**: DRY (principle VI); the cache needs exactly what `JsonStore.write` already does, and the
  helper must not live in `framework.users` (R-07).
- **Alternatives**: copy the code (violates DRY); import `framework.users.store` helpers into the cache
  (couples cache writes to the user-store internals).

## R-07: Package dependency direction

- **Decision**: `framework.cache` may import from `framework.users` (the aocd gateway `_aocd` for `Puzzle`,
  `Page`, `Example`, `AocdError`, `ExampleParserError`, and `load_example_parser`, `paths` for the data folder, `redaction` for token filtering). `AocUser.puzzle()` imports
  `CachedPuzzle` **lazily at call time** to avoid an import cycle at start-up. `framework.users` imports
  nothing else from `framework.cache`.
- **Rationale**: the gateway must configure aocd before it is imported (feature 001, R-02); moving it, the
  paths module, and the redaction module to a neutral package would be a large change to a merged
  feature. Recorded under Complexity Tracking in the plan; revisit when feature 003 is planned.
- **Alternatives**: a neutral `framework.aocd` package (clean but a big refactor now); the cache importing
  aocd directly (would break the configure-before-import rule if cache is imported first).

## R-08: Damaged items and permissions (FR-015, FR-016)

- **Damaged private items.** On construction `CachedPuzzle` removes private cache files of that puzzle that
  are empty or not valid UTF-8 text (input, answers, solved pages, submit record), logging the file name
  only. aocd then treats them as missing and fetches again. Shared items: invalid JSON, wrong version, or
  wrong shape counts as missing (R-05); a shared page that cannot be parsed is ignored and replaced on the
  next publish.
- **Permissions and atomic writes.** The account folder and its year folder are created owner-only (`ensure_private_tree`, which
  also tightens an existing looser folder and leaves the data folder itself alone; issue #4: tightening only
  the leaf left the account folder at the umask mode) when the puzzle is built, after year and day validation. Files that aocd writes with `write_text` (the
  three page copies, the answers, the submit record) go through the path attributes that `CachedPuzzle`
  assigns. Those are `PrivatePath` objects (R-06), so each write is all-or-nothing and the file owner-only,
  with no override of the aocd methods that perform it. aocd's own `atomic_write_file` (the input) is already
  atomic and owner-only. Residual: if the process is killed during aocd's `atomic_write_file`, its
  temporary file can remain (upstream behaviour). A guard test (T017) spies that aocd's write sites call
  `PrivatePath.write_text` and fails if an upstream change uses another writer. Shared files and folders
  are written with `write_private_atomic` and `ensure_private_dir`.
- **Rationale**: the aoc-data root is already owner-only, so other accounts cannot traverse into it, but the
  spec asks for owner-only items throughout (FR-015); tests assert the modes.
- **Alternatives**: changing the process umask (process-wide and unsafe with threads); overriding each aocd
  writer method (copies aocd logic and grows the private-method surface); leaving aocd's modes and write
  calls (does not meet FR-015).

## R-09: Explicit refresh (FR-010)

- **Decision**: two public methods on `CachedPuzzle`, no command line (constitution I).
  `refresh_initial_page()` requests the page and, only if the account's page is in the initial state
  (staging file produced), replaces the shared initial page atomically; if the account has already solved
  part one it raises `InitialPageUnavailableError` and leaves the shared page as it was.
  `refresh_examples()` first requests the account's current puzzle page (one authenticated request;
  throttling remains feature 003), so a part solved on the website is saved as a solved page, then
  re-extracts from this account's best sanitised page and replaces the stored parts that the extraction
  supplies; parts the page does not supply stay as they are, and if the request fails the stored data is
  unchanged. A failed fetch in either method raises aocd's own error. Besides staging, the only private files
  a refresh can change are the account's solved page and the answer files aocd saves from it. Nothing else
  changes.
- **Rationale**: the refresh needs a signed-in request, so it belongs to a puzzle object that has an
  account; replacing only after a successful fetch means a failed refresh never destroys the old item.
- **Alternatives**: a module-level function taking a user (more plumbing for the same effect); deleting the
  shared item first and rebuilding lazily (a failure would lose the old copy).

## R-10: Testing the feature offline (principle VIII)

- **Decision**: a small fake Advent of Code on the loopback `pytest-httpserver` (as in feature 001) serves
  made-up pages chosen by the request's session cookie, so each fake account gets its own header, state
  (initial, part one solved, both solved) and answers; page builders live in
  `tests/framework/cache/conftest.py`. The reusable feature-001 fixtures (aocd state reset, fake owner
  lookup, loopback fixture) move up from `tests/framework/users/conftest.py` to `tests/framework/conftest.py`
  so both packages use them. Unit tests cover layout (hypothesis: every private path is under
  `<account id>/<year>/`), cleaning, the example store, and permissions; integration tests cover the whole
  puzzle flow with the fake site (including request counts); BDD scenarios (one feature file per user story,
  citing FR numbers) cover every acceptance scenario. Negative mutation checks (each run alone, restored with
  `cmp`): read another account's folder; keep the raw initial page; store page text or `extra` in the shared
  file; replace a stored part; skip the cleaning of answer paragraphs; write a shared file non-atomically;
  accept an invalid year or day; leave a token-bearing string in a cached file; assign a plain `Path` instead
  of `PrivatePath`; write a private file non-atomically; pass another account's real input to the parser;
  build the cleaned page by cutting the raw text. A stdlib `html.parser` based `assert_valid_html` helper
  (document type, one `html`/`head`/`title`/`body`, balanced and properly nested elements) checks every
  shared page (FR-021).
- **Rationale**: this proves isolation and sharing by observation (what was read, what was requested, what
  the shared files contain) rather than by reading the code.
