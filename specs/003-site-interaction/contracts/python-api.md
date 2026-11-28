# Contract: Python API of `framework.site`

> Superseded for the framework's own signatures by feature 006: parameters are positional-or-keyword; this text is kept as history.

Library functions only; no command line (constitution I). Parameters are keyword-only unless one obvious
argument. Related: [config-format.md](config-format.md), [../data-model.md](../data-model.md).

## Errors (`framework.site.errors`)

All derive from `SiteError`, which derives from `framework.users.errors.UserError` (so they keep their
keyword arguments and survive pickling). Messages state cause and fix, show no token and no answer.

| Error | Raised when |
|-------|-------------|
| `InvalidSettingError(setting, value)` | a setter receives something that is not a finite, non-negative number (booleans included) or not an acceptable address; the file is unchanged |
| `SettingsFileDamagedError(path)` | a setter is asked to change a damaged `config.json` (never overwritten) |
| `PuzzleNotUnlockedError(year, day, remaining)` | a request for a puzzle that has not opened is attempted; `remaining` is a `timedelta` |
| `SubmissionTooSoonError(remaining, limit)` | the site's wait does not fit in the call's wait limit; carries the remaining wait in seconds |
| `SubmissionRejectedError(reason)` | a value is refused before any request (non-answer, or a part-two value equal to the part-one answer) |
| `ProjectIdentityError(path, reason)` | the project file, or its name or version, cannot be read for the identification |
| `SubmissionRequestError(status, reason)` | the site answered a submission with an error status (`status` set) or the connection failed (`status` is `None`, `reason` names the kind of failure); nothing was recorded |

Existing errors keep their meaning: `UnknownUserError`, `AccountNotRecordedError` (setting an account's limit),
aocd's `DeadTokenError` (a dead token during a submission; use `guard_dead_token` as before).

`framework.site.errors.format_remaining(*, remaining) -> str` renders a `timedelta` in its largest units
(`45 s`, `1 min 30 s`, `2 h 05 min 00 s`, `3 d 04 h 05 min 06 s`).

## Identity (`framework.site.identity`)

- `user_agent(*, contact_email, root=None) -> str`: `"<project name>/<project version> (<contact_email>)"` (name and version from
  `pyproject.toml` at the project root, or in `root` for tests); with an empty `contact_email` just
  `"<name>/<version>"`; an unusable contact raises `InvalidSettingError`.
- `project_identity(*, root=None) -> tuple[str, str]`: name and version, each limited to `[A-Za-z0-9._+-]`.
- `is_valid_contact(*, address) -> bool` and `DEFAULT_CONTACT_EMAIL`: the one place that decides what a contact
  may be (empty, or a simple `local@domain`; no space, parenthesis, quote, comma or control character).
- `framework.users.errors.shorten(*, text) -> str` (shared with `framework.cache.errors`): at most 24 characters
  of a value are ever shown.

## Gate and policy

- `RequestGate(*, gap_provider, clock=time.monotonic, sleeper=time.sleep)`; `wait() -> None` blocks until the
  request may be sent (thread-safe, first call never waits). `gap_provider` is a no-argument callable
  returning the current gap in seconds.
- `framework.site.policy.install(*, client, gate=None, settings_source=None) -> RequestGate`: replaces the client's
  header mapping by one that sets `User-Agent` to the current identification whenever the headers are merged for a
  request (aocd merges them before it calls the limiter), and replaces `client._limiter` by a callable that does the
  same refresh and then calls the gate's `wait`; sets no header and reads no file at install time; a second call with
  neither `gate` nor `settings_source` keeps the installation and returns its gate; imports no aocd name.
  `settings_source` (a no-argument callable returning `SiteSettings`) defaults to the cached settings of the data
  folder. An unusable contact or project file makes the request fail (`InvalidSettingError`, `ProjectIdentityError`)
  before the gate. `framework.users._aocd` calls it with aocd's client at import time and also exports `http`,
  `AOC_TZ`, `NON_ANSWER`, `coerce` and `get_soup`.

## Settings (`framework.site.settings`)

- `SiteSettings(request_gap, default_wait_limit, contact_email)` frozen dataclass; `DEFAULT_REQUEST_GAP = 2.0`,
  `DEFAULT_WAIT_LIMIT = 120.0`, `DEFAULT_CONTACT_EMAIL` (the owner's public address).
- `current_settings() -> SiteSettings`: the cached values (reads, and creates `config.json`, on first call).
- `reload_settings() -> SiteSettings`: drops the cache and re-reads `config.json` and the account limits in `users.json` (same fallback and warning rules as the first read).
- `wait_limit_for(*, name) -> float`: the three-layer resolution for a user's local name.
- `set_request_gap(*, seconds)`, `set_default_wait_limit(*, seconds)`, `set_contact_email(*, address)` (empty clears
  it), `set_wait_limit(*, name, seconds)`, `clear_wait_limit(*, name)`: validate, lock, write all at once keeping every other entry or field, update
  the cache. `set_wait_limit` and `clear_wait_limit` raise `UnknownUserError` for an unregistered name and
  `AccountNotRecordedError` for a user with no recorded account. A setter updates only the value it changed in the running
  program; hand edits of the files are picked up only by `reload_settings`. An invalid value raises `InvalidSettingError`
  before any file is touched; a damaged `config.json` raises `SettingsFileDamagedError` and a damaged `users.json`
  raises `DamagedTokenFileError`, both left as they were. A lock that cannot be taken in time raises `LockTimeoutError`
  (feature 001). The account operations use `AccountStore.set_wait_limit(*, name, seconds | None)`, which keeps every other
  field and account and raises `AccountNotRecordedError` when the record is missing.

## Unlock (`framework.site.unlock`)

- `opening_moment(*, year, day) -> datetime` (America/New_York, midnight of the December day).
- `time_until_unlock(*, year, day, now=None) -> timedelta` (zero once open); `is_unlocked(*, year, day, now=None) -> bool`.
- `require_unlocked(*, year, day, now=None) -> None`: raises `PuzzleNotUnlockedError`.
  `year` and `day` are validated by the existing date check (`InvalidPuzzleDateError`).

## Submission (`framework.site.submission`, used through `CachedPuzzle`)

- `SubmitKind`, `SubmitResult` as in [../data-model.md](../data-model.md).
- `CachedPuzzle.submit_answer(*, part, value, sleep=None) -> SubmitResult`:
  - `part` is `"a"`, `"b"`, `1` or `2`; `value` is coerced to text as aocd does. Never prints, never opens a
    browser, never logs the value or the reply text.
  - Order: refuse non-answers; unlock guard; decide from the memory without a request when possible; post; classify;
    record judged replies; write the answer file for a correct answer; wait out "too soon" within the limit; on the
    last day of a year, after a correct part one, check the star count and submit `"done"` for part two when
    exactly one star is missing.
  - `sleep` is an optional `Callable[[float], None]` used for waits (default `time.sleep`).
- `CachedPuzzle.time_until_unlock() -> timedelta` and `CachedPuzzle.is_unlocked() -> bool`.
- Constructor: `CachedPuzzle(*, year, day, user, layout, name=None)`; `name` is the user's local name, used only to
  resolve the account's wait limit (`None` means the default layers). `AocUser.puzzle(*, year, day)` passes it
  and keeps its signature.
- Guarded without an API change: reading `input_data` when the input is not cached, and the page request behind
  `title`, `examples`, `easter_eggs` and `answer_a`/`answer_b`.

## Package exports (`framework.site`)

The package exports **lazily** (PEP 562 `__getattr__` and `__all__`): each name is imported from its module on
first access, so importing `framework.site` or `framework.site.policy` never imports aocd or any module that
needs the gateway (R-08).

`RequestGate`, `SiteSettings`, `set_contact_email`, `SubmitKind`, `SubmitResult`, the errors above, `current_settings`,
`reload_settings`, `wait_limit_for`, the four `set_*`/`clear_*` operations, and the unlock functions.

## Known residual

aocd logs the answers it reads from a fetched solved page when it saves them (`_request_puzzle_page`). That
path is outside `submit_answer` and unchanged by this feature.

## Gateway (`framework.users._aocd`) additions

Exports `http`, `AOC_TZ`, `NON_ANSWER`, `coerce`, and `get_soup` (aocd's `_get_soup`) in addition to the nine
names of feature 002; calls `framework.site.policy.install(client=http)` after importing aocd. The guard test
that lists the gateway's exports and importers is updated.
