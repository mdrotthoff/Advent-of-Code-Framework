# Data Model: Account Identity and Sign-In

Everything here lives in memory or in the one private file `aoc-data/accounts.json`
([storage-format.md](contracts/storage-format.md)). No token is ever part of a result, an error
message or a log line.

## Entities

### Entry (one stored account, keyed by local name)

| Field | Type | Rule |
|-------|------|------|
| name (key) | str | matches `^[a-z][a-z0-9_-]{0,31}$` (unchanged); unique |
| token | str | session token; `""` only for a legacy entry registered without one; registered with the log filter on every read |
| provider | str | one of github, google, twitter, reddit, unknown; present together with the next two or not at all |
| account_name | str | non-empty; what Advent of Code shows (may contain spaces, accents, dots) |
| account_id | str | digits only; unique across entries (one account, one name) |
| wait_limit | number | optional account setting of feature 003; validated by the site settings reader, never makes the file damaged |
| other keys | any | kept unchanged when the entry is rewritten |

Derived properties: `verified` (account fields present), `needs_sign_in` (not verified),
`derived_name` (from `derive_name`, only when verified and the provider is supported),
`matches_account` (`name == derived_name` computed against the other verified accounts).

### Account details (`AccountDetails`, exists)

provider, account name, account id; parsed from aocd's owner string; `is_determinable` (a real id).

### Derived name

`<provider>-<slug>` or `<provider>-<slug>-<id suffix>`; at most 32 characters; see research R-04.

### Registration plan (`plan_registration` result)

| Variant | Meaning | Write |
|---------|---------|-------|
| `Create(name)` | new account, new entry | add entry with token and account |
| `ReplaceToken(name)` | account already registered | change that entry's token only |
| `Adopt(old, new)` | a never-verified entry holds the verified token | rename the entry to `new` and record the account |
| `RecordAccount(name)` | adopt where the names are equal | record the account on the entry |
| `Refuse(error)` | rule violated | nothing is written |

### Registration (public result of `sign_in` and `enter_token`)

`name: str`, `account: AccountDetails`, `outcome: Outcome` (`CREATED`, `TOKEN_REPLACED`,
`ADOPTED`). No token.

### Align result

`old: str`, `new: str`, `changed: bool`.

### User summary (`UserSummary`, extended)

`name`, `account: AccountDetails | None` (unchanged), plus `needs_sign_in: bool` and
`matches_account: bool` (`True` for an entry that needs sign-in is not meaningful; it is `False`).

### Legacy files (migration input only)

`tokens.json` (`{name: token}`) and `users.json` (`{name: {provider, account_name, account_id[, wait_limit]}}`).
Read once; never modified, renamed or deleted; ignored once `accounts.json` exists.

## States and transitions of an entry

```text
(absent) --sign_in / enter_token, verified--------------> verified, name = derived
(absent) --legacy migration, token only------------------> needs sign-in (legacy name)
needs sign-in --first puzzle use (verify) ---------------> verified, legacy name kept
needs sign-in --sign_in / enter_token, same token-------> verified, renamed (adopted)
verified --sign_in / enter_token / refresh, same account-> verified, token replaced, name kept
verified, name != derived --align_user_name--------------> verified, name = derived
any --remove_user----------------------------------------> (absent)
```

An account id is held by at most one entry; a token is held by at most one entry; the data folder
of an account is `aoc-data/<account id>/` and never moves on rename or adoption.

## Validation rules (in one place each)

- Name syntax: `validate_name` (unchanged).
- Derivation: `derive_name`; registration decisions: `plan_registration`; both pure.
- File shape: `AccountsFile` validation (format number, entries, field types, id digits, provider set).
- Migration equivalence: after migration every name in `tokens.json` appears with its token and its
  account record (including `wait_limit`); nothing else is added. An account record in `users.json` with no token entry is not carried and no longer reserves its account id.
