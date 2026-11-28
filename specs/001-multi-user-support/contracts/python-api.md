# Contract: `framework.users` Python API

> Superseded for the framework's own signatures by feature 006: parameters are positional-or-keyword; this text is kept as history.

Public surface of the feature, re-exported from `framework.users`. All parameters are keyword-only
(constitution Principle VI). Names refer to [data-model.md](../data-model.md); errors are in
[errors.md](errors.md). No function here reads `AOC_SESSION`, `AOC_USER`, or aocd's `token` file, and
none falls back to a default user (FR-002).

## Registry operations (`registry.py`)

| Function | Contacts AoC? | Behaviour |
|----------|---------------|-----------|
| `add_user(*, name: str, token: str \| None = None) -> None` | No | Validates `name`; refuses an existing name (`UserExistsError`) and a token already registered under another name (`DuplicateTokenError`); stores under lock, atomically. With no `token` the name is registered without one (stored as an empty string); the first operation for it raises `MissingTokenError` until `refresh_token` fills it in |
| `replace_token(*, name: str, token: str) -> None` | No | Name must exist (`UnknownUserError`); non-empty token; same duplicate-token rule; does not change recorded account details |
| `remove_user(*, name: str, purge_data: bool = False) -> None` | No | Removes the token and account entries only; leaves every other user's data untouched; deletes the user's data area only when `purge_data=True` and the account id is recorded |
| `list_users() -> list[UserSummary]` | No | Name plus recorded `AccountDetails` or `None` ("not yet verified"); never a token; sorted by name |
| `get_user(*, name: str, owner_of: OwnerLookup = aocd_get_owner) -> AocUser` | No | The lookup is kept on the returned `AocUser` for later verification (tests inject a fake); name required; `UnknownUserError` lists known names; raises `MissingTokenError` if the name has no token |
| `check_token(*, name: str, owner_of: OwnerLookup = ..., allow_owner_change: bool = False) -> AccountDetails` | **Yes** (one owner lookup) | Verifies the stored token, records or updates the account details, returns them; dead token raises `ExpiredTokenError`; Advent of Code unreachable raises `VerificationUnavailableError` (nothing recorded); an account id already recorded for a different name raises `AccountAlreadyRegisteredError`; a token for a different account than the one recorded raises `AccountMismatchError` unless `allow_owner_change=True`; a live token whose account cannot be determined is returned but not recorded |
| `guard_dead_token(*, user: AocUser) -> ContextManager[None]` | n/a | Maps aocd `DeadTokenError` raised inside the block to `ExpiredTokenError` naming the user and the refresh step |

`UserSummary` is a frozen dataclass: `name: str`, `account: AccountDetails | None`.

## Using a user (`models.py`)

| Member | Behaviour |
|--------|-----------|
| `AocUser.name` | The local name |
| `AocUser.account` | `AccountDetails` or `None` |
| `AocUser.puzzle(*, year: int, day: int) -> aocd.models.Puzzle` | Ensures the account is recorded (one lookup through the `owner_of` given to `get_user` if not), primes aocd's id memo (research R-03), then returns `Puzzle(year, day, user=aocd User(token))`; never calls `default_user()` |
| `AocUser.data_dir -> pathlib.Path` | `aoc-data/<account_id>/`; raises `AccountNotRecordedError` if the account has not been recorded yet (not yet verified) |
| `repr(AocUser)` | `AocUser(name='alex')`, never the token |

## Token gathering (`acquire.py`)

```python
def refresh_token(
    *,
    name: str,
    allow_owner_change: bool = False,
    login_timeout: float = 300.0,
    poll_interval: float = 1.0,
    driver_factory: DriverFactory = plain_firefox_factory,
    sleep: Callable[[float], None] = time.sleep,
    owner_of: OwnerLookup = aocd_get_owner,
) -> AccountDetails: ...
```

Preconditions: interactive terminal (else `NotInteractiveError`) and a display (else
`NoDisplayError`); the user must exist (`UnknownUserError`). Effects: opens a fresh temporary
Firefox profile at the Advent of Code login page, waits up to `login_timeout` for the `session`
cookie (`LoginTimeoutError`; `BrowserClosedError` if the owner closes the window), verifies it (`ExpiredTokenError`; `VerificationUnavailableError` if Advent of Code cannot be reached), enforces the account rule
(`DuplicateTokenError` if another user holds the token; `AccountMismatchError` unless `allow_owner_change=True`; `AccountAlreadyRegisteredError` if the account belongs to another local user), stores the token and account details,
and always closes the browser. Returns the recorded `AccountDetails`. The token is never printed,
logged, or returned.

`DriverFactory = Callable[[], DriverSession]` where the protocol needs only `get(url)`,
`get_cookie(name) -> Mapping | None`, and `quit()`. A driver signals that the browser window is gone by
raising `acquire.BrowserGoneError` (re-exported from `browser.py`; the plain session raises it when Firefox has exited without a cookie), which
`refresh_token` reports as `BrowserClosedError`. A live token whose account cannot be determined
is refused with `AccountNotRecordedError`; every refusal happens before anything is stored. `OwnerLookup = Callable[[str], str]` returns aocd's
`"<provider>.<name>.<id>"` string and raises aocd's `DeadTokenError` for a dead token.

### Plain browser (the only sign-in, `plain_browser.plain_firefox_factory`; issue #2)

`plain_firefox_factory(*, firefox: Path | None = None, profile_parent: Path | None = None, grace_seconds: float = 60.0, popen=..., sleep=..., which=...) -> PlainFirefoxSession` is the default `driver_factory`. `refresh_token` prints `Signed in; closing the window.` after capturing the cookie. `get(url)` creates a new owner-only temporary profile (under `~/snap/firefox/common/` for a snap Firefox, else the system temporary folder) and runs `firefox --no-remote --profile <folder> <url>`: no Marionette, remote-debugging, headless, or preference option. `get_cookie("session")` copies that profile's `cookies.sqlite` and `cookies.sqlite-wal` into a private temporary folder (Firefox keeps the live file locked while it runs), runs one query for the `session` cookie of `adventofcode.com` on the copy, and deletes the copy (nothing else is selected; any database or copy problem means "not yet"; the profile's own files are never written); if Firefox has exited and there is no cookie it raises `BrowserGoneError` (reported as `BrowserClosedError`), except that an exit within `start_failure_seconds` (2 s) of the start raises `BrowserStartError` whose detail gives the exit status and the last line of Firefox's error output (kept in `firefox-start.log` inside the profile and deleted with it). A launcher script for a snap Firefox (the `firefox` on the `PATH`) counts as the snap when the snap's program exists, so the profile is placed under `~/snap/firefox/common/`. `quit()` sends a terminate request to the process it started and waits up to `terminate_wait_seconds` (3 s) in silence; only if Firefox is still running does it ask the owner to close the window and wait up to `grace_seconds`; it then deletes the profile, or keeps it (owner-only) and prints its path when Firefox is still running or the folder cannot be deleted. A missing Firefox or a failed start is `BrowserStartError` and nothing is stored.

### Messages (issue #2)

The opening line on standard error is `Opening an ordinary Firefox window for user '<name>' (this window is not automated). Sign in to Advent of Code with any provider; the window closes by itself once you are signed in. Waiting up to <N> seconds.` `BrowserClosedError` and `LoginTimeoutError` name the user and the fix (`refresh_token(name=...)`) and carry no provider advice. `BrowserStartError` names `functools.partial(plain_firefox_factory, firefox=...)`. `browser.summarize_start_failure(text=, limit=200)` joins the words of Firefox's last error line into one short line (`unknown error` when empty). `browser.py` also holds `is_launcher_script` and `is_snap_executable`, used to place the profile where a snap Firefox can read it. No page text or URL is read, and no automation signal is hidden (none exists). An automated Selenium browser existed until feature branch 001-007 and was removed.

## Configuration (`paths.py`)

| Function | Behaviour |
|----------|-----------|
| `configure_aocd(*, data_dir: Path \| None = None, create: bool = True) -> Path` | Resolves the data directory (default: project `aoc-data/`), creates it with mode 0700 when `create` is true, sets `AOCD_DIR`/`AOCD_CONFIG_DIR`, patches already-imported aocd modules (`aocd.models`, `aocd.cookies`, `aocd.runner`), resets `User._token2id`, attaches the log-redaction filter; returns the directory. Idempotent. The `_aocd` gateway calls it with `create=False` so importing the package creates nothing |
| `ensure_private_dir(*, path: Path) -> Path` | Creates `path` (and missing parents) with mode 0700, or tightens an existing looser directory to 0700; reused by the token store |
| `resolve_data_dir(*, data_dir: Path \| None = None) -> Path` | The explicit folder, or `aoc-data/` in the project root; creates nothing |
| `find_project_root(*, start: Path) -> Path` | Nearest ancestor containing `pyproject.toml`; `FileNotFoundError` if none |
| `data_dir() -> Path` | The configured data directory: `AOCD_DIR` when set, otherwise the default (stateless) |

## Guarantees (testable)

1. Any call that needs a user and is given none, an unknown name, or an invalid name fails before any file or network access (FR-002, FR-004).
2. A request built for user A carries only A's token (FR-003).
3. Tokens never appear in `repr`, `str`, exceptions, captured logs (including aocd's), or any file except `tokens.json` (FR-007).
4. `add_user`, `replace_token`, `remove_user`, `list_users` and `get_user` perform no network access (FR-008, FR-019).
5. `refresh_token` closes the browser on every path (FR-016).
