# Contract: Settings Files

Two files hold settings; both live in the private `aoc-data/` folder (mode 0700), are readable by their owner
only (0600) and are written all at once. Neither ever holds a token. Related:
[python-api.md](python-api.md), [../data-model.md](../data-model.md).

## `config.json` (program-level)

```json
{
  "contact_email": "drotthoff@gmail.com",
  "default_wait_limit": 120.0,
  "request_gap": 2.0
}
```

- A JSON object. Keys: `contact_email` (the address shown in the identification of every request; an empty
  string means none), `request_gap` (seconds between any two requests of the running program) and
  `default_wait_limit` (seconds one submission call may spend waiting out "too soon" replies, for accounts
  with no limit of their own). Written with sorted keys and a trailing newline.
- A value is **valid** when it is a JSON number (not a boolean, not a string), finite, and `>= 0`. A missing
  key means the built-in default (`2.0`, `120.0`, the owner's public address). An invalid value is ignored with a warning that names the
  file and the key and quotes no content; the built-in default applies to that key only.
- `contact_email` is valid when it is a string that is empty or of the form `local@domain` with no space,
  parenthesis, quote, comma or control character; an invalid value is ignored with a warning naming the file
  and the key, and the built-in default (the owner's public address) applies.
- Unknown keys are ignored by readers and kept by the setters.
- **Absent file**: the first read creates it with the three defaults (FR-024). **Existing file**, whether valid,
  empty, damaged, or missing keys: never created over, changed, or completed by a read. A damaged file
  (empty, not valid UTF-8 or JSON, not an object) gives a warning naming the file and the three defaults.
- A setter refuses to change a damaged file (the owner repairs or deletes it by hand).

## `users.json` (per account; now the entry in `accounts.json`)

> **Changed by feature 004:** the per-account `wait_limit` described here now lives in the account's entry in `aoc-data/accounts.json` (the old `users.json` is migrated at the first read and then kept untouched, never read again). Rules, validity and layers below are unchanged; read "record in `users.json`" as "entry in `accounts.json`".

An account record keeps its three fields (feature 001) and may add one:

```json
{
  "me": {
    "account_id": "123456",
    "account_name": "octocat",
    "provider": "github",
    "wait_limit": 60.0
  }
}
```

- `wait_limit` is optional and has the same validity as above. Absent means "use `default_wait_limit`".
- A present but invalid value is ignored with a warning naming the account (and the file); the layers below
  apply. It does **not** make the file damaged.
- `record_verified` (re-verification of the same or a new account) keeps an existing `wait_limit`.
- Files written before this feature (no field) behave exactly as before.

## Resolution

```text
gap          = config.request_gap          if valid else 2.0
wait limit   = account.wait_limit          if valid
             else config.default_wait_limit if valid
             else 120.0
```

Read when the program starts (the first request through the gate or the first submission) and again only on
`reload_settings()` or after a settings operation of the same program. The cache is kept per data folder, and
the accounts' own limits are read once together with `config.json`.
