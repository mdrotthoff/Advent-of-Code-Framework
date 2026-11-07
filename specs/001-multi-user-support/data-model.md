# Data Model: Multi-User Support

Entities from [spec.md](spec.md) (Key Entities, FR-005 to FR-009, FR-020) with the concrete shapes
chosen in [research.md](research.md). All files live under the gitignored `aoc-data/` (mode 0700);
files are mode 0600; none is ever committed.

## Entities

### UserName (value)
- A short local identifier. Valid form: `^[a-z][a-z0-9_-]{0,31}$` (1 to 32 characters, starts with a lower-case letter, then lower-case letters, digits, hyphen, underscore).
- Never converted: upper case is rejected (clarification 3). Uniqueness is exact match.
- Validated before any file is touched (FR-004).

### Token (secret value)
- The Advent of Code `session` cookie value. Never logged, printed, or put in an error or `repr`; shown only as `mask_token()` (`...` plus the last four characters).
- Unique across users: the same token cannot be registered under two names (FR-009).
- Stored only in `tokens.json`. A user registered without a token has the empty string as its value ("no token yet"); any operation needing the token raises `MissingTokenError`. Empty strings are not subject to the uniqueness rule.

### AccountDetails (value, FR-020)
| Field | Type | Meaning |
|-------|------|---------|
| `provider` | str | `github`, `google`, `twitter`, `reddit`, or `unknown` |
| `account_name` | str | Advent of Code display name, or `unknown` |
| `account_id` | str | Stable numeric account id (digits). Used for comparison and to name the data area |

- Recorded on the first successful verification of any of the user's tokens; updated when a later verification of the same `account_id` shows a changed name or provider.
- Parsed from aocd's owner string `"<provider>.<account name>.<account id>"` (research R-07).

### AocUser (entity)
| Attribute | Description |
|-----------|-------------|
| `name` | `UserName` |
| `token` | `Token`, held privately; excluded from `repr` and comparisons shown to the owner |
| `account` | `AccountDetails` or none (lazy) |
| `data_dir` | `aoc-data/<account_id>/` (requires a recorded account) |

- Behaviour: `puzzle(*, year, day)` builds an aocd `Puzzle` for exactly this user; it never calls aocd's `default_user()` (FR-002, FR-018).
- Created only through the registry (`get_user`), never with an implicit default.

### TokenStore file: `aoc-data/tokens.json`
```json
{ "alex": "<token>", "sam": "<token>" }
```
- Flat object, aocd-compatible. Missing file: no users. Empty, unreadable, not an object, or any non-string value: `DamagedTokenFileError`, never rewritten automatically. An empty-string value is valid and means "registered, no token yet".
- Mode 0600 in a 0700 directory; replaced atomically under an exclusive lock.

### AccountStore file: `aoc-data/users.json`
```json
{ "alex": { "provider": "github", "account_name": "octocat", "account_id": "123456" } }
```
- Keys are user names present in `tokens.json`. A name without an entry is "not yet verified". Same locking, mode, and atomic-write rules; same damaged-file rule.
- Contains no tokens.

### Lock file: `aoc-data/.tokens.lock`
- Held with `fcntl.flock(LOCK_EX)` while reading-modify-writing either JSON file. Taken with non-blocking attempts for up to 5 seconds, then `LockTimeoutError` (clarification 5). Empty file; safe to delete when no process runs.

### RefreshSession (transient, never stored)
- Inputs: user name, `allow_owner_change`, `login_timeout` (default 300 s), `poll_interval` (default 1 s), driver factory, sleep, owner lookup.
- States: `waiting_for_login` then one of `stored`, `timed_out`, `refused_mismatch`, `expired_token`, `failed`; the browser is closed and its temporary profile discarded in every terminal state (FR-016).

## Relationships

- `tokens.json` 1 : 1 `users.json` entry per name, joined by name (the account entry may be absent).
- `AccountDetails.account_id` 1 : 1 data area folder `aoc-data/<account_id>/` (aocd-managed).
- Many names may not map to one account: a token already registered under another name is refused, and an account id already recorded for another name is refused when verifying with `AccountAlreadyRegisteredError`, naming the existing user (the second name is never silently merged).

## Validation rules (traceable to requirements)

| Rule | Requirement |
|------|-------------|
| Name form and rejection before any file access | FR-004 |
| Unknown name error lists known names | FR-004, US1-4 |
| Token file owner-only; folder owner-only | FR-005, SC-007 |
| Atomic, locked updates; damaged file never overwritten | FR-006, clarifications 4-5 |
| No full token anywhere but `tokens.json` | FR-007, SC-002 |
| Add/replace do not contact Advent of Code | FR-008, clarification 2 |
| Duplicate token refused | FR-009 |
| Missing/expired token error names the fix | FR-010 |
| Refresh: terminal, display, timeout, session cookie only, cleanup | FR-011 to FR-014, FR-016 |
| Refresh compares account id; first verification records it | FR-015, clarification 1 |
| Account details recorded and listed, no token | FR-020, SC-009 |

## State transitions

```text
(no entry) --add_user (with or without a token)--> registered (not yet verified; possibly no token)
registered (no token) --refresh_token--> registered (token stored, account recorded)
registered --check_token / refresh_token / first puzzle use (verification ok)--> verified (account recorded)
verified --token expires--> verified (token dead): operations raise ExpiredTokenError(name the refresh step)
verified (token dead) --refresh_token (same account)--> verified (new token)
verified --refresh_token (different account, no allow_owner_change)--> unchanged (AccountMismatchError)
any --remove_user--> (no entry); data area kept unless purge_data=True
```
