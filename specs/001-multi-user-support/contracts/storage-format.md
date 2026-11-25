# Contract: On-disk formats and permissions

> **Superseded in part by feature 004** (`specs/004-account-identity/contracts/storage-format.md`): `aoc-data/accounts.json` replaces `tokens.json` and `users.json`. The first read creates it from them and leaves them untouched as a backup, so the table below remains the description of those two old files.

All paths are under the gitignored `aoc-data/` (see [data-model.md](../data-model.md)). Nothing here is
ever committed (constitution Principle IV).

| Path | Mode | Format | Contains tokens? | Owner of writes |
|------|------|--------|------------------|-----------------|
| `aoc-data/` | `0700` | directory | n/a | `configure_aocd` creates and re-applies the mode |
| `aoc-data/tokens.json` | `0600` | JSON object `{"<name>": "<token>"}`; all values strings (`""` = registered without a token yet) | **Yes** | `TokenStore` |
| `aoc-data/users.json` | `0600` | JSON object `{"<name>": {"provider": str, "account_name": str, "account_id": str}}` | No | `AccountStore` |
| `aoc-data/.tokens.lock` | `0600` | empty file used for `flock` | No | lock helper |
| `aoc-data/<account_id>/...` | aocd defaults (inside the 0700 directory) | aocd cache files | No tokens | aocd |
| `aoc-data/prose/...` | aocd defaults | public puzzle prose cache | No tokens | aocd |

## Rules

1. **Missing file** means no entries. **Existing but empty, unreadable, not a JSON object, or with a non-string token / non-object account value** raises `DamagedTokenFileError` (or its account-file equivalent) and the file is never replaced, repaired, or deleted automatically.
2. **Writes** hold an exclusive `flock` on `.tokens.lock` (up to 5 s, then `LockTimeoutError`), write a temporary file created with mode `0600` in the same directory, `fsync`, `os.replace` over the target, then `fsync` the directory.
3. **User names** match `^[a-z][a-z0-9_-]{0,31}$`; both files use exactly that string as the key.
4. **`tokens.json` stays aocd-compatible** (a flat name-to-token map), so aocd's own tools could read it; this feature never writes aocd's `token`, `token2id.json`, or any other aocd config file. aocd's id memo is primed in memory only (research R-03).
5. **No file in this table is ever read or written outside `aoc-data/`**, and `aoc-data/`, `.env`, and any `*.toml` runner configs are gitignored (see `.gitignore`).
