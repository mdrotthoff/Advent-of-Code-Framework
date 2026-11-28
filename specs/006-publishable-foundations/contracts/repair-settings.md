# Contract: `repair_settings`

`aoc_framework.site.repair_settings(dry_run: bool = False) -> RepairReport` (module `aoc_framework.site.repair`, exported lazily from `aoc_framework.site`). Explicit and owner-invoked only.

## Behaviour

| Starting state of `config.json` | Result | Actions in the report |
|---------------------------------|--------|-----------------------|
| Missing | created with the three defaults | `created(config.json)` |
| Empty, not UTF-8 text, not JSON, or not a JSON object | the damaged file is copied to a new backup, then replaced by a file with the defaults | `backed_up(<backup name>)`, `replaced(config.json)` |
| A JSON object lacking `request_gap`, `default_wait_limit` or `contact_email` | only the missing keys are added with their defaults | `added(<key>)` per key |
| An object with an unusable value | that key gets its default | `replaced(<key>)` per key |
| An object that is good | untouched | none (`changed` is false) |
| Unreadable for another reason (permission, a directory) | nothing changes | the `OSError` propagates |

- Valid values and unknown keys are always kept as they are.
- An unusable value: for `request_gap` and `default_wait_limit` anything that `is_valid_seconds` refuses (negative, not a number, a boolean, NaN or infinite); for `contact_email` a non-string or a string that `is_valid_contact` refuses (the empty string is valid: it clears the address).
- `dry_run=True` performs the same analysis and returns the same actions with `RepairReport.dry_run` true; it writes nothing, creates no backup and does not reload the settings. In a dry run the backup name in the report is the name the repair would use.
- A second repair of a repaired file returns no actions.

## Safety

- Everything happens while holding the exclusive lock of the data folder (`exclusive_lock` on the lock file, the same lock as the setters); a repair that cannot get the lock raises `LockTimeoutError` and changes nothing.
- The data folder is `paths.data_dir()` (created owner-only if missing, as the setters do); `DataFolderNotFoundError` propagates when none can be chosen.
- The settings file is written with `write_private_atomic` (all at once, mode 0600); afterwards `reload_settings()` refreshes the cached settings of this process.
- A backup is `config.json.damaged-<YYYYMMDDTHHMMSSZ>` (then `-2`, `-3`, ... if the name exists), created with `O_CREAT|O_EXCL|O_NOFOLLOW`, mode 0600, holding the exact bytes of the damaged file, written and fsynced before the settings file is replaced. A backup is never overwritten and never deleted by the framework; the owner removes old ones by hand. It is not a data-folder marker file and the framework never reads it.
- The report, the log lines and every exception raised by the repair name keys, file names and backup names only, never a value (the settings values are not secrets, but the rule is uniform).

## Never automatic

No read of the settings (`current_settings`, `wait_limit_for`, `reload_settings`), no setter, no test of other code and no background code calls it. A guard test fails if any module of `src/aoc_framework` other than `repair.py` calls `repair_settings`. The message of `SettingsFileDamagedError` points to it (see [errors.md](errors.md)).

## Tests

Unit: each state, dry run, idempotence, unknown keys and valid values kept, no value in the report text (including `repr`), backup name collision (`-2`), clock via time-machine. Integration: file modes, the lock (two repairs started together leave one complete file and every backup), atomicity (a failure while writing leaves the old file). BDD: the scenarios of user story 3. The guard for "never called".
