# Research: Site Interaction

Decisions that settle the open points of the spec ([spec.md](spec.md)). aocd means `advent-of-code-data`
2.2.0, read from the installed source on 2026-11-15. Spec requirement numbers are given as FR-nnn.

## R-01: What aocd does today (the facts the design rests on)

- **One process-wide client.** `aocd.utils.http` is a single `HttpClient`; `aocd.models` and every other
  module use that same object. Its `pool_manager.headers` holds the `User-Agent` set once from
  `USER_AGENT` (`github.com/wimglenn/advent-of-code-data vX by hey@wimglenn.com`). Both `get` and `post`
  call `self._limiter()` first. `get_owner`, input, page, answer and statistics requests all go through it.
- **The limiter** keeps the times of the last four requests and sleeps `0.16 s` (doubling to 10 s) only when
  four requests fall within three seconds. It is per process and not thread-safe in any designed way.
- **`Puzzle._submit`** does everything in one method: it refuses non-answers, checks the memory
  (`submit_results`, the `post.json` file), refuses a part-two answer equal to part one, calls
  `_check_already_solved` (which may fetch the page), **logs the posted value** (`posting %r ...`), posts,
  **records every reply in the memory, including "You gave an answer too recently"**, prints coloured text,
  on a right answer **opens a web browser** (`reopen=True` by default) and writes the answer file through
  `_save_correct_answer` (which **logs the answer**), on the final day may submit "done" for part two after a
  statistics request, and on "too soon" **sleeps for the whole wait with `time.sleep` and recurses**.
- **The memory rules** inside `_submit` (kept in spirit here): a previous right answer makes any different
  value certainly wrong; "too high" makes any value above it (or non-numeric) certainly wrong; "too low" the
  reverse; an identical earlier value is not sent again; replies starting "You gave an answer too recently"
  or "You don't seem to be solving the right level" are skipped when reading the memory.
- **Helpers worth reusing** (all instance methods or attributes of `Puzzle`): `submit_results` (reads the
  memory), `_save_submit_result` (appends one record; logs no value), `submit_url`, `answer_a_path` /
  `answer_b_path`, `_is_final_day`, `unlock_time(local=False)` (midnight America/New_York on the December
  day), `user.get_stats(year)` (hard-coded URL, through `http`).
- **Reply texts**: right answer "That's the right answer!"; wrong "That's not the right answer" with
  "your answer is too high" / "too low" hints; too soon "You gave an answer too recently ... You have 1m 30s
  left to wait"; and **one** wording for both "already completed" and "not open yet": "You don't seem to be
  solving the right level.  Did you already complete it?" (aocd tests for both phrases in the same message).
- **`bs4` soups are cached by page text** (`_get_soup` is `functools.cache`d): the code must never mutate
  one (the lesson of feature 002, slice C4).

## R-02: Where the identification and the gap are installed

- **Decision**: a module `framework.site.policy` with `install(client=..., gate=None, settings_source=None)` that
  (a) replaces `client.pool_manager.headers` by a `dict` subclass (`IdentifiedHeaders`) whose `|` operator first sets
  `User-Agent` to `identity.user_agent(contact_email=<current settings>)` when it differs, and (b) replaces
  `client._limiter` with a small callable that does the same refresh on the mapping and then calls the gate's `wait`.
  Why both: aocd builds the headers (`pool_manager.headers | {"Cookie": ...}`) **before** it calls `_limiter()`, so a
  header changed inside the limiter would reach a tokened request one request late (and the very first request would
  carry aocd's own identification). The merge hook covers every tokened `get` and `post`, the limiter covers the
  token-less `get` (which uses the mapping itself); a changed contact or a reload shows on the next request.
  Install itself sets no header and reads no file: setting the header there would import `framework.site.identity`
  while the gateway is being imported, which is the cycle of R-08; the first request refreshes it before it leaves.
  `settings_source` (default: the cached settings of the data folder, imported inside the call) lets tests supply
  fixed settings; a second `install(client=)` with neither argument keeps the installation. The module imports
  nothing from aocd and takes the client as a parameter. The aocd gateway (`framework.users._aocd`), after importing
  `http`, calls `install(client=http)`.
- **Rationale**: FR-002 requires the identification and the gap to be in force before the first request,
  "whichever module is used first". Only the gateway runs at aocd import time, and it is the only module
  allowed to import aocd (Principle V, feature 001 R-02). Because `policy` has no aocd import there is no
  import cycle.
- **Alternatives**: install from `CachedPuzzle` or `AocUser` (the owner lookup and any early request would
  go out unidentified and unthrottled); monkeypatch `aocd.utils.http.get/post` (wraps more, changes the call
  signatures); subclass `HttpClient` and swap the module attribute (every module holds its own reference).

## R-02a: The contact address in the repository

- **Decision**: the owner's public email address is the built-in default of the `contact_email` setting, so the
  source holds that public address (the owner's explicit decision); the running value lives in the
  gitignored `config.json` and can be changed or emptied without touching the code. The address is the only
  personal datum added; the token and any account data never enter the identification.
- **Alternatives**: no built-in default, set by the owner only (the identification would lack the contact
  until the owner sets it); an environment variable (rejected by the owner earlier for settings).

## R-03: The gate (FR-003, FR-004, SC-002)

- **Decision**: `RequestGate(gap, clock, sleeper)` keeps `next_allowed`. `wait()` takes a lock, computes
  `start = max(now, next_allowed)`, sets `next_allowed = start + gap`, releases the lock, and sleeps for
  `start - now` outside the lock. The first call has `next_allowed = -inf` and never sleeps. The gap is read
  from the settings on every call (so a reload applies to the next request). `clock` defaults to
  `time.monotonic`, `sleeper` to `time.sleep`; tests inject fakes.
- **Rationale**: reserving the slot under the lock gives the spacing guarantee across threads and users with
  no polling; sleeping outside the lock lets other threads reserve later slots meanwhile. A monotonic clock
  is immune to wall-clock changes (and is not what time-machine moves, so tests inject their own).
- **Alternatives**: sleep inside the lock (correct but serialises needlessly); a token bucket (no benefit for
  a strict minimum gap); keeping aocd's limiter and adding ours (two delays could stack).

## R-04: Settings: `config.json`, the account field, layers, reload (FR-004, FR-012, FR-023 to FR-025)

- **Decision**: details in [contracts/config-format.md](contracts/config-format.md). `config.json` in the data
  folder holds `{"request_gap": 2.0, "default_wait_limit": 120.0, "contact_email": "drotthoff@gmail.com"}`; an account record in `users.json` may
  hold an optional `"wait_limit"`. `SiteSettings` is a frozen value (gap, default wait limit, contact); a module-level
  cache **keyed by the data folder** is filled on the first need (the first request through the gate or the
  first submission): it holds the program-level settings and, read once with them, the accounts' own wait limits
  (so a changed folder never sees another folder's values), and is replaced by `reload_settings()` or by a
  settings operation. Resolution of an account's wait limit: its own
  field, else `default_wait_limit`, else `120.0`; the gap: `request_gap`, else `2.0`; the contact address: `contact_email`, else the built-in
  default (the owner's public address; an empty string means none). Validation: a finite real number that is not a
  bool and is `>= 0` for the numbers; for the address, an empty string or text of the form `local@domain`
  with no space, parenthesis, quote, comma or control character (so it can never break the header); anything
  else is "unusable".
- **Creation (FR-024)**: when `config.json` is absent the first read creates it with the defaults (owner-only,
  `write_private_atomic`), without overwriting: creation uses an exclusive-create step under the existing
  `exclusive_lock`, so two programs cannot clobber each other; an existing file (valid, damaged, incomplete)
  is never touched; an unwritable folder logs a warning and the built-in defaults are used.
- **Unusable file or value**: a warning that names the file (or the account) and quotes no content; the next
  layer applies, per value, so one bad entry does not discard a good one.
- **Setters (FR-025)**: `set_request_gap`, `set_default_wait_limit`, `set_contact_email`, `set_wait_limit`, `clear_wait_limit`.
  Each validates first, takes the lock, reads the whole file, keeps unknown entries, writes all at once, then
  updates the in-process cache. A setter refuses (names the file or account) to change a damaged
  `config.json`, an account with no recorded account, or an unknown user. Account changes go through
  `AccountStore.set_wait_limit`, which keeps every other field.
- **Preserving the field**: `AccountStore.record_verified` currently stores a fresh record, which would drop
  `wait_limit` on every re-verification; it now keeps an existing field. `_check_record` accepts an optional
  `wait_limit` of any JSON type and leaves its validation to the settings reader: a bad value must not make
  the whole `users.json` look damaged (that would block every user operation), it is ignored with a warning
  naming the account (FR-012). `AccountRecord` gains `wait_limit: NotRequired[object]` and is not otherwise
  changed; files written before this feature (no field) read exactly as before.
- **Rationale**: the owner asked for global values in one `config.json` and per-account values with the
  account; layers keep the built-in defaults as the last word; an explicit reload keeps the request path free
  of file access.
- **Alternatives**: environment variables (rejected by the owner); settings inside `users.json` for the gap
  (a user named like the key could clash); re-reading on every request (extra file access and a race with
  writers).

## R-05: Submission flow (FR-007 to FR-016, FR-022)

- **Decision**: `CachedPuzzle.submit_answer(*, part, value, sleep=None)` is our own flow, in
  `framework.site.submission`, not a call to `_submit`:
  1. normalise `part` (`1/2/"a"/"b"/"A"/"B"` to `a` or `b`) and `value` (aocd's `coerce`); refuse
     non-answers (`NON_ANSWER`) and a part-two value equal to the part-one answer with `SubmissionRejectedError`
     before anything else;
  2. unlock guard (R-06);
  3. memory rules (R-01 list) over `submit_results`, plus: when `answer_{part}_path` exists, a different value
     is `KNOWN_WRONG` and the same value `KNOWN_RIGHT`; any such decision makes no request;
  4. post through `http.post(self.submit_url, token=..., fields={"level": ..., "answer": value})`;
  5. classify the reply text into a `SubmitKind` (the single "right level / already complete" reply cannot be told
     apart by its text: it is `ALREADY_SOLVED` for part `a`, `ALREADY_SOLVED` for part `b` when the part-one
     answer is known, and `NOT_OPEN` for part `b` otherwise) and record it with `_save_submit_result` for kinds the site
     judged (correct, wrong with or without hint, already solved); **not** for too soon, not open, or
     unrecognised; write the answer file with `answer_{part}_path.write_text` (atomic through `PrivatePath`)
     and **not** with `_save_correct_answer` (which logs it);
  6. "too soon": parse the wait (`(\d+)m (\d+)s` or `(\d+)s`), add one second of margin, and if the call's
     total wait plus this wait stays within the limit, log "waiting N seconds" (no value), call the sleeper
     and repeat from step 4; otherwise raise `SubmissionTooSoonError(remaining=, limit=)` without waiting;
  7. final day (FR-022): after `CORRECT` for part a on the last day, call `user.get_stats(year)`; when the star
     count is the maximum minus one, submit `"done"` for part b through steps 4 to 5 and attach its result as
     `second_star`; otherwise report `stars_missing`.
  `submit_answer` also accepts an optional keyword-only `sleep` for tests and callers; the wait limit comes from
  the settings layers for the user's name.
- **Details settled while building the pure parts**: aocd's `coerce` is called with `warn=False` (its warning
  quotes the answer); the final-day congratulation ("You've finished every puzzle ") is classified `CORRECT`; a
  too-soon reply without exactly one parsable wait is treated as unrecognised and is not recorded; a stored value
  that is not a number never raises when a hint is applied (upstream would); the answer-file decision carries a
  fixed local message, never the value.
- **Flow details settled in the build**: the flow lives in `CachedPuzzle` methods (it needs aocd's private
  attributes); the part-one answer is read from its file, never the `answer_a` property (which may request the
  page); the memory write and the answer file are written under the shared data-folder lock (`.tokens.lock`), so
  concurrent submissions leave `post.json` complete; an error from the final-day statistics request propagates
  after the answer is saved (a repeat call then answers `KNOWN_RIGHT`).
- **Waiting (step 6) as built**: `plan_wait` adds one second of margin to the site's wait and counts all of it
  against the limit (a total exactly equal to the limit is allowed); `SubmissionTooSoonError.remaining` is the wait
  the site asked for, `limit` the limit in force; the limit is resolved lazily, once per call, on the first
  too-soon reply (the account's value for the puzzle's user name, else `default_wait_limit`, else 120), so a call
  without a too-soon reply reads no settings file; too-soon replies are never recorded; the INFO line names the
  puzzle, part and seconds, never the value.
- **Result type**: `SubmitKind` (enum: `CORRECT`, `WRONG_TOO_HIGH`, `WRONG_TOO_LOW`, `WRONG`, `ALREADY_SOLVED`,
  `KNOWN_RIGHT`, `KNOWN_WRONG`, `NOT_OPEN`, `UNRECOGNISED`) and a frozen `SubmitResult` (kind, part, message,
  `previous` kind for memory results, `second_star`, `stars_missing`). A failed request or HTTP error status
  raises `SubmissionRequestError`; a dead token raises aocd's `DeadTokenError` unchanged so
  `guard_dead_token` (feature 001) keeps working.
- **Rationale**: every side effect FR-007, FR-010, FR-011 and FR-013 forbid lives inside `_submit`; keeping
  the same decision rules means behaviour users already know is preserved, while printing, browser, silent
  sleep and answer logging are gone.
- **Alternatives**: patch `_submit` (a copy of upstream code under a pin that we would have to track on every
  upgrade, and its prints and logs remain); call `_submit` with `quiet=True, reopen=False` (still sleeps
  for real, still logs the value, still records too-soon replies); wrap `time.sleep` and `webbrowser.open`
  globally (process-wide and fragile).

## R-06: The unlock guard (FR-005, FR-006, SC-003)

- **Decision**: `framework.site.unlock` has `opening_moment(year, day)` (via aocd's `unlock_time(local=False)`
  on a puzzle, or `datetime(year, 12, day, tzinfo=AOC_TZ)`), `time_until_unlock(...) -> timedelta`
  (zero when open), `is_unlocked(...)`, and `require_unlocked(...)` raising `PuzzleNotUnlockedError(year, day,
  remaining)`. `CachedPuzzle` calls `require_unlocked` before the first network use of a puzzle: when the
  input is not cached (an override of `input_data` around aocd's `cached_property`), in
  `_request_puzzle_page` (so `title`, `examples`, `answer_*` lookups are guarded) and in `submit_answer`. A
  cached input or page never needs the guard (it exists, so the puzzle was open). "Now" is
  `datetime.now(tz=AOC_TZ)`, which time-machine controls; the exact opening instant counts as open.
- **Rationale**: it blocks only requests that would be pointless; cached data keeps working offline.
- **Alternatives**: guard inside the gate (it sees URLs, not puzzles; a regex on URLs is brittle); guard at
  `AocUser.puzzle()` construction (would forbid building a puzzle object to compute its opening time).

## R-07: No token and no answer in logs (FR-013, SC-007)

- **Decision**: `submit_answer` never calls aocd methods that log the answer (`_submit`,
  `_save_correct_answer`); aocd's `log.info("posting %r ...")` is therefore never reached. Our own log lines
  carry the puzzle (`year/day part`), the outcome kind and the wait, never the value or the reply text. The
  token redaction filter of feature 001 stays attached to aocd's loggers. A scenario test runs every outcome
  with `caplog` at DEBUG and scans all records, printed output and exception messages for the token and the
  answer. Substring masking of short answers is rejected: it would corrupt unrelated log text (a one-digit
  answer would hide every occurrence of that digit).
- **Residual**: other aocd paths log answers they read from pages (`_request_puzzle_page` saving answers);
  they are outside `submit_answer` and unchanged by this feature (recorded in the contract).

## R-08: Package layout and dependency direction

- **Decision**: `framework.site` may import `framework.users` (errors, store, paths, redaction, the gateway);
  `framework.cache.puzzle` imports `framework.site`; the gateway imports only `framework.site.policy`
  (which imports `framework.site.gate`, `identity`, `settings` and, through them, `framework.users.store`
  and `paths` but never the gateway). `AocUser.puzzle` passes the user's name to `CachedPuzzle` so the
  per-account wait limit can be resolved; its signature does not change.
- **Cycle check**: gateway -> `site.policy` -> `site.gate` -> `site.settings` -> `users.store` /
  `users.paths` -> `users.redaction` and `private_files`; none of these import the gateway. Importing
  `framework.site.policy` first runs `framework/site/__init__.py`, so that file must not import `unlock` or
  `submission` (which need the gateway's `AOC_TZ`, `http`, `coerce`): its exports are **lazy** (PEP 562
  `__getattr__` with a name-to-module table). A second rule closes the loop in the other direction: importing
  any `framework.users` module runs `framework/users/__init__.py`, which imports the gateway, which imports the
  policy; so `policy.py` and `gate.py` import **nothing from `framework.users` and nothing from the other site
  modules at import time** (the policy imports `settings` and `identity` inside the limiter call). Other site
  modules (errors, settings, identity, unlock, submission) may import `framework.users` freely. Verified by
  fresh-interpreter tests: importing `framework.site` loads no aocd module, and each of `framework.site`,
  `framework.site.errors`, `framework.site.identity`, `framework.users._aocd`, `framework.users` (and later
  `framework.site.policy`) works as the very first import.
- **Alternatives**: put the policy code in `framework.users` (mixes concerns and the package is already full).

## R-09: Testing offline (Principle VIII)

- **Decision**: `FakeAdvent` (feature 002) gains scripted answer replies (a list of reply texts and statuses
  consumed in order, with the exact site wording for right, too high, too low, wrong, already complete, too
  soon with a wait, wrong level, unrecognised, and error statuses) and records the arrival time of each request
  and its `User-Agent`. Because the policy is installed when the gateway is imported it is active in every test:
  a suite-wide autouse fixture (`tests/framework/conftest.py`) installs a quiet policy (gap 0, fixed settings, no file read)
  for all tests that do not ask for the real policy, so existing tests never wait for real or create
  `config.json`; site tests install the real policy with injected clock and sleeper. Unit tests drive `RequestGate` with a fake clock and sleeper; threads use a
  barrier and the fake clock under a lock; hypothesis checks setting validation and wait parsing;
  time-machine fixes "now" for the unlock guard and the recorded `when`; the final-day flow uses the fake
  statistics route. BDD scenarios (one feature file per user story) cite FR numbers. Negative mutation checks
  (each run alone with restore and `cmp`): User-Agent changed, extended with anything but the contact, or missing the contact; gate removed; gap read once;
  sleeping beyond the limit; too-soon recorded in the memory; browser opened; answer logged; invalid setting
  accepted; setter dropping other entries; `record_verified` dropping `wait_limit`; existing `config.json`
  overwritten; guard skipped; final-day check skipped.

## R-10: aocd guard tests (FR-019)

- **Decision**: extend the version-pin and name guards of feature 002: the installed version equals 2.2.0
  (the message says to re-verify R-01 and R-05); the names this feature relies on still exist with the same
  shape: `aocd.utils.http` (with `pool_manager.headers`, `_limiter`, `get`, `post`), `Puzzle.submit_url`,
  `submit_results`, `_save_submit_result`, `_is_final_day`, `unlock_time`, `User.get_stats`, `NON_ANSWER`,
  `coerce`, `AOC_TZ`, `_get_soup`; and a spy proves `_limiter` is called by both `get` and `post` so the
  replacement takes effect. The test that lists the overridden methods of `CachedPuzzle` is updated.
