# Contract: Combined account file (feature 004)

Supersedes feature 001's `storage-format.md` for the stored token and account files. Everything is
under the gitignored `aoc-data/`; nothing here is ever committed.

| Path | Mode | Contains tokens? | Writer |
|------|------|------------------|--------|
| `aoc-data/` | 0700 | n/a | existing private-folder helper |
| `aoc-data/accounts.json` | 0600 | **Yes** | `AccountsFile` / `AccountBook` |
| `aoc-data/.tokens.lock` | 0600 | No | lock helper (unchanged) |
| `aoc-data/tokens.json`, `aoc-data/users.json` | as they were | tokens.json: yes | **nobody**: legacy, migrated once, kept as a backup |

## Format

```json
{
  "format": 1,
  "accounts": {
    "github-mdrotthoff": {
      "token": "<session token>",
      "provider": "github",
      "account_name": "mdrotthoff",
      "account_id": "123456",
      "wait_limit": 90
    }
  }
}
```

- `provider`, `account_name`, `account_id` appear together or not at all (no account recorded: the entry
  needs sign-in). `wait_limit` is optional. Unknown entry keys are kept when an entry is rewritten.
- `account_id` is digits only and unique across entries; `token` is unique across non-empty tokens; names
  match `^[a-z][a-z0-9_-]{0,31}$`.

## Rules

1. **Missing file**: with no legacy file it means no entries and a read creates nothing. **Existing but empty,
   unreadable, not a JSON object, wrong `format`, or failing validation**: `DamagedTokenFileError` (naming
   the file, never its contents); the file is never replaced, repaired or deleted automatically.
2. **Writes** hold the exclusive lock on `.tokens.lock` (up to five seconds, then `LockTimeoutError`), write a
   temporary 0600 file in the same folder, `fsync`, `os.replace`, then `fsync` the folder (the existing helper).
   One operation is one write: an entry is never half changed.
3. **Migration at the first read** (when `accounts.json` is absent and a legacy file exists): under the lock, build
   the combined file from `tokens.json` (the names and tokens) and `users.json` (account details and
   `wait_limit`, attached by name); an account record without a token entry is not carried (it was never listed, and it no longer reserves its account id); write atomically;
   read back and compare. The legacy files are not modified, renamed or deleted, and are ignored once
   `accounts.json` exists. A damaged legacy file stops the migration and the operation (nothing is created).
   If the lock times out or the folder is not writable, the read serves the legacy data unchanged and tries again
   at the next read, with one log line that names the file and never a value.
4. **aocd**: the combined file is not aocd's flat `{name: token}` map; aocd's own `aocd-token` scraper (never used
   by this project) will not see these tokens. `token2id.json` and the other aocd files are untouched.
5. **Wait limits** (feature 003) live in the entry; `config.json` (program settings) is a separate file and is
   unchanged.
6. No file in this table is read or written outside `aoc-data/`; `aoc-data/` is gitignored.
