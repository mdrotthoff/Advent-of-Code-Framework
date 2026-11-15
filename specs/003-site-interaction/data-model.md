# Data Model: Site Interaction

Entities from the spec and where they live. Files are in the gitignored, owner-only `aoc-data/` folder
(`DATA`). Formats: [contracts/config-format.md](contracts/config-format.md); functions and errors:
[contracts/python-api.md](contracts/python-api.md).

## Request identity

| Field | Type | Rule |
|-------|------|------|
| `user_agent` | `str` | `"<project name>/<project version> (<contact email>)"`, for example `advent-of-code/0.1.0 (drotthoff@gmail.com)`, name and version read from `pyproject.toml`; with an empty contact `"<name>/<version>"`; no web address, user name, or token (FR-001). Set on aocd's client before any request and kept equal to the current settings (FR-002). |

## SiteSettings (frozen value, in memory)

| Field | Type | Source and rule |
|-------|------|-----------------|
| `request_gap` | `float` seconds | `config.json` `request_gap`, else `2.0`; finite, `>= 0` (0 means no spacing). |
| `contact_email` | `str` | `config.json` `contact_email`, else the owner's public address; empty means none; `local@domain` without space, parenthesis, quote, comma or control character. |
| `default_wait_limit` | `float` seconds | `config.json` `default_wait_limit`, else `120.0`; finite, `>= 0`. |

Held in a module-level cache, filled on first need and replaced by `reload_settings()` or a settings operation
(FR-023). An account's effective wait limit is `account.wait_limit` if valid, else `default_wait_limit`.

## Program configuration (`DATA/config.json`)

A JSON object with the three optional keys above. Created with the three defaults when absent (FR-024); never
overwritten, completed, or repaired by a read. Unknown keys are kept by the setters and ignored by readers.
Mode 0600, written all at once. Holds no token and no account data.

## Account settings (field in `DATA/users.json`)

`AccountRecord` = `provider`, `account_name`, `account_id` (feature 001, unchanged) plus the optional
`wait_limit` (a number). Absent means "use the default". A value that is not a finite, non-negative real number
is ignored with a warning naming the account; the rest of the file is unaffected. `record_verified` keeps the
field when it replaces a record.

## Opening moment

`datetime(year, 12, day, tzinfo=America/New_York)`. Derived, nothing stored. `time_until_unlock` is
`max(opening - now, 0)`; the exact instant counts as open (FR-005, FR-006).

## SubmitResult (frozen value returned by `submit_answer`)

| Field | Type | Meaning |
|-------|------|---------|
| `kind` | `SubmitKind` | one of the nine kinds below |
| `part` | `"a"` or `"b"` | the part submitted |
| `message` | `str` | the site's own wording; for a memory decision (`KNOWN_RIGHT`, `KNOWN_WRONG`) the wording of the earlier reply that decided it, or, when the part's answer file decided, a fixed local sentence that never contains a value |
| `previous` | `SubmitKind` or `None` | for `KNOWN_RIGHT` and `KNOWN_WRONG`: the earlier outcome that decided it |
| `second_star` | `SubmitResult` or `None` | final day only: the automatic part-two ("done") result |
| `stars_missing` | `int` or `None` | final day only: stars still missing after a correct part one when more than one |

`SubmitKind`: `CORRECT`, `WRONG_TOO_HIGH`, `WRONG_TOO_LOW`, `WRONG`, `ALREADY_SOLVED`, `KNOWN_RIGHT`,
`KNOWN_WRONG`, `NOT_OPEN`, `UNRECOGNISED` (FR-008).

## Result memory (existing)

`<year>_<DD>_post.json` in the account's year folder (feature 002): a JSON list of
`{"part", "value", "when", "message"}`. Records are written for judged replies only (correct, wrong with or
without hint, already solved). Too-soon, not-open and unrecognised replies are never written (FR-010, FR-014).
Older files that contain too-soon records stay valid: they are skipped when the memory is read, as aocd does.

## State: one submission call

```text
validate -> (locked? error) -> memory decides? -> post -> classify
   classify = too soon  -> within limit? wait, post again : error with remaining wait
   classify = judged    -> record, save answer if correct -> (final day part a: stars check, maybe "done")
   classify = other     -> result without recording
```

## Relationships

- One process-wide gate serves every user and thread; the settings cache serves the gate and every
  submission.
- One account record optionally carries one wait limit; the program configuration carries the defaults.
- A user's puzzle (feature 002 `CachedPuzzle`) owns the submission call and the guard; the memory file is the
  account's, in its year folder.
