# Data Model: Foundations for a Publishable Framework

Entities, rules and states. The runtime data formats of features 001 to 005 (`accounts.json`, `config.json`, the account folders, the cache layout) are unchanged. This feature adds one kind of stored file (a backup of a damaged `config.json`) and one kind of output folder (the shutdown snapshot).

## Parameter-order rule (public interface)

| Part | Rule | Enforced by |
|------|------|-------------|
| Framework signatures | No function, method, error class, dataclass or named tuple of `aoc_framework` declares a keyword-only parameter; every parameter is positional-or-keyword | Source scan in the signature test (research R-02) |
| Public order | The order of the signature, documented in each docstring's Args section | One pin test with a table (R-02) |
| Project calls | Every call to a framework function, constructor or method names every argument | Call-site guard C1 to C3 (R-03) |

### Signature tables (one constant per package)

Three tables, each a module-level constant in the pin test of its package (`EXPECTED_PARAMETERS` generalised in `tests/aoc_framework/users/public_api/unit/test_public_api.py`, `EXPECTED_SIGNATURES` in `tests/aoc_framework/site/package/unit/test_signature_order.py` and `tests/aoc_framework/cache/public_api/unit/test_signature_order.py`), each a `dict[str, tuple[str, ...]]`; key `module.qualname` (for example `aoc_framework.users.get_user`), value the ordered parameter names without `self` or `cls`. A dataclass or named tuple is listed by its class name with its fields in declaration order. Adding a public name needs a new entry; changing an order is a deliberate edit of this table.

## Call-site guard

| Part | Content |
|------|---------|
| `FUNCTIONS` | module-level function names of `src/aoc_framework` |
| `CLASSES` | class names of `src/aoc_framework` (their constructors) |
| `METHODS` | names of functions defined inside classes of `src/aoc_framework`, dunder methods excluded |
| `EXCLUDED_NAMES` | method names the framework defines that the standard library, aocd or the test tools also have, derived by running the guard, each with a reason; stale entries fail a test; they also exempt same-named framework methods (accepted limitation) |
| Scope | every `.py` file under `src/`, `tests/`, `tools/` |
| Rules | C1 imported or same-module function, C2 constructor (both strict), C3 attribute call with a framework method name not in `EXCLUDED_NAMES` (a documented name heuristic); any positional argument (including `*args`) is a finding |

## Repair report

What `repair_settings` found or did; it holds names, never values.

| Entity | Fields |
|--------|--------|
| `RepairAction` | `kind`: `created`, `added`, `replaced` or `backed_up`; `subject`: the key name, the settings file name, or the backup file name |
| `RepairReport` | `dry_run: bool`; `actions: tuple[RepairAction, ...]`; property `changed` (`bool(actions)`) |

### Repair states

| Starting state of `config.json` | Actions (in order) | Result |
|---------------------------------|--------------------|--------|
| Missing | `created(config.json)` | file with the three defaults |
| Empty, not UTF-8, not JSON, or not an object | `backed_up(<backup name>)`, `replaced(config.json)` | backup kept, file with the three defaults |
| Object lacking keys | `added(<key>)` for each | missing keys get defaults; valid values and unknown keys kept |
| Object with an unusable value (negative, not a number, boolean, non-finite; an invalid address) | `replaced(<key>)` for each | that key gets its default; the rest kept |
| Good | none | untouched; `changed` is false |
| Unreadable for another reason (permission, a directory) | no action | the `OSError` propagates; nothing is changed |

Keys and defaults: `request_gap` 2.0, `default_wait_limit` 120.0, `contact_email` the built-in address (`DEFAULT_CONTACT_EMAIL`); the written text is `json.dumps(indent=2, sort_keys=True)` plus a newline, as before. A dry run computes the same actions and writes nothing.

### Backup file

| Field | Value |
|-------|-------|
| Name | `config.json.damaged-<YYYYMMDDTHHMMSSZ>` and, if that exists, `-2`, `-3`, ... |
| Place | the data folder, next to `config.json` |
| Mode | 0600, created with `O_EXCL` and `O_NOFOLLOW` inside the shared lock |
| Content | the exact bytes of the damaged file |
| Lifetime | never overwritten, never deleted by the framework; the owner removes old ones by hand |
| Status | not a data-folder marker file; never read by the framework |

## Shutdown snapshot

Layout as in `docs/session-handoff.md`, written by `tools/session_snapshot.py`.

| Path | Written by | Notes |
|------|------------|-------|
| `local/session-state/<UTC timestamp>/` | script | mode 0700, built as `<UTC timestamp>.partial` and renamed when the scan is clean |
| `RESTORE.md`, `expiring.md` | script | the standing text of the document with the "as of" date |
| `git/` | script | `git` commands with fixed arguments; copies of small non-secret untracked files |
| `plan/`, `memory/` | script | copies from `--claude-dir` |
| `decisions.md`, `todo.md`, `gitlab.md` (and the list of plan files to copy, `## plans`) | assistant, via `--notes` | the notes are scanned before any copy and written into the partial folder before the folder scan; "not supplied" when absent |
| `local/session-state/LATEST` | script | one line, replaced atomically after the rename |

Never written: tokens or cookies, `.env*`, `aoc-data/`, the glab configuration, puzzle text or inputs, transcripts. Scan patterns: `session=` plus 20 or more hex characters; `glpat-` plus 10 or more characters; 64 or more hex characters. A finding names the file and the pattern, never the text, and removes the partial folder.

## Version

`aoc_framework._about.VERSION` = `[project].version` = the `uv.lock` entry = `0.3.0` after this feature (guard V1 unchanged).
