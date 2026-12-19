# `src/aoc_framework/users/store_core.py`

## `TOKENS_FILENAME` `(constant)`

The shared names and limits of the user stores.

Source: `src/aoc_framework/users/store_core.py:39`.

| case | expected | tests | note |
| ---- | -------- | ----- | ---- |
| value | `tokens.json` | test_the_lock_file_is_owner_only, test_a_damaged_old_token_file_stops_the_migration_and_creates_nothing | boundary |

## `ACCOUNTS_FILENAME` `(constant)`

Source: `src/aoc_framework/users/store_core.py:40`.

| case | expected | tests | note |
| ---- | -------- | ----- | ---- |
| value | `users.json` | test_the_lock_file_is_owner_only, test_a_damaged_old_token_file_stops_the_migration_and_creates_nothing | boundary |

## `LOCK_FILENAME` `(constant)`

Source: `src/aoc_framework/users/store_core.py:41`.

| case | expected | tests | note |
| ---- | -------- | ----- | ---- |
| value | the lock file `.tokens.lock` | test_the_lock_file_is_owner_only, test_a_damaged_old_token_file_stops_the_migration_and_creates_nothing | boundary |

## `MAX_NAME_LENGTH` `(constant)`

Source: `src/aoc_framework/users/store_core.py:42`.

| case | expected | tests | note |
| ---- | -------- | ----- | ---- |
| value | `32` | test_valid_names_are_accepted_and_returned_unchanged | boundary |

## `NAME_PATTERN` `(constant)`

Source: `src/aoc_framework/users/store_core.py:43`.

| case | expected | tests | note |
| ---- | -------- | ----- | ---- |
| value | names match `[a-z][a-z0-9_-]{0,31}` | test_valid_names_are_accepted_and_returned_unchanged | boundary |

## `ACCOUNT_ID_PATTERN` `(constant)`

Source: `src/aoc_framework/users/store_core.py:44`.

| case | expected | tests | note |
| ---- | -------- | ----- | ---- |
| value | an account id is ASCII digits only | test_check_record_rejects_anything_that_is_not_a_well_formed_record | boundary |

## `PROVIDERS` `(constant)`

Source: `src/aoc_framework/users/store_core.py:45`.

| case | expected | tests | note |
| ---- | -------- | ----- | ---- |
| value | `github`, `google`, `twitter`, `reddit`, `unknown` | test_check_record_rejects_anything_that_is_not_a_well_formed_record | boundary |

## `DEFAULT_LOCK_TIMEOUT` `(constant)`

Source: `src/aoc_framework/users/store_core.py:48`.

| case | expected | tests | note |
| ---- | -------- | ----- | ---- |
| value | the lock waits 5.0 seconds | test_the_default_lock_settings_wait_five_seconds | boundary |

## `DEFAULT_POLL_INTERVAL` `(constant)`

Source: `src/aoc_framework/users/store_core.py:49`.

| case | expected | tests | note |
| ---- | -------- | ----- | ---- |
| value | the lock polls every 0.05 seconds | test_the_default_lock_settings_wait_five_seconds | boundary |

## `validate_name(name)`

Checks a user name against the allowed form `^[a-z][a-z0-9_-]{0,31}$` and returns it unchanged; names are never converted.

Source: docstring of `validate_name`, FR-004; `src/aoc_framework/users/store_core.py:52-81`. The error message belongs to `InvalidUserNameError` (see `errors.md`); each message names the reason and the allowed form.

| case | name | expected | tests | note |
| ---- | ---- | -------- | ----- | ---- |
| valid_names | `a`, `alex`, `alex-2`, `alex_2`, 32 times `a`, `x0-_9` | the same name | test_valid_names_are_accepted_and_returned_unchanged, test_every_valid_name_round_trips_through_the_store | happy |
| empty | empty | raises `InvalidUserNameError` with reason "the name is empty" | test_invalid_names_are_rejected_with_the_allowed_form | error |
| too_long | 33 times `a` | raises `InvalidUserNameError` with reason "the name has 33 characters (maximum 32)" | test_invalid_names_are_rejected_with_the_allowed_form | boundary |
| upper_case | `Alex`, `aLex` | raises `InvalidUserNameError` with reason "upper-case letters are not allowed"; the name is not lower-cased | test_invalid_names_are_rejected_with_the_allowed_form, test_upper_case_names_are_never_converted | error |
| bad_first_character | `1alex`, `-alex`, `_alex`, `álex` | raises `InvalidUserNameError` with reason "the name must start with a lower-case letter" | test_invalid_names_are_rejected_with_the_allowed_form | error |
| bad_character | `al ex`, `alex` + newline, `alex.sam`, `alexé` | raises `InvalidUserNameError` with reason "the name contains a character that is not allowed" | test_invalid_names_are_rejected_with_the_allowed_form | error |
| invalid_never_touches_files | any invalid name | rejected; the file system is not touched | test_every_invalid_name_is_rejected_without_touching_the_filesystem | edge |

## `RECORD_FIELDS` `(constant)`

Source: `src/aoc_framework/users/store_core.py:46`.

| case | expected | tests | note |
| ---- | -------- | ----- | ---- |
| value | the three account fields every record must hold: `provider`, `account_name`, `account_id` | test_check_record_rejects_anything_that_is_not_a_well_formed_record | boundary |

## `OPTIONAL_RECORD_FIELDS` `(constant)`

Source: `src/aoc_framework/users/store_core.py:47`.

| case | expected | tests | note |
| ---- | -------- | ----- | ---- |
| value | the one optional record field: `wait_limit` | test_a_record_may_hold_a_wait_limit_of_any_json_type | boundary |

## `LockSettings (frozen dataclass)`

How long to wait for the exclusive lock and how to measure and wait; the clock and sleep functions can be replaced so tests never wait.

Source: docstring of `LockSettings`, `src/aoc_framework/users/store_core.py:84-94`.

| case | given | expected | tests | note |
| ---- | ----- | -------- | ----- | ---- |
| defaults | no arguments | timeout 5.0 seconds, poll interval 0.05, `time.monotonic` and `time.sleep` | test_the_default_lock_settings_wait_five_seconds | boundary |

## `exclusive_lock(path, settings)`

Holds an exclusive lock on the file `path` for the duration of a block; the lock file and its folder are created owner-only when missing.

Source: docstring of `exclusive_lock`, `src/aoc_framework/users/store_core.py:97-129`.

| case | path | settings | expected | effects | tests | note |
| ---- | ---- | -------- | -------- | ------- | ----- | ---- |
| free_lock | a missing lock file | defaults | the block runs | the folder and the lock file are created owner-only (mode 0600) | test_the_lock_file_is_owner_only | happy |
| released_after_exit | a lock file | defaults | after a normal exit the lock can be taken again | the descriptor is closed | test_the_lock_is_released_after_normal_exit_and_after_an_error | happy |
| released_after_error | a lock file | defaults | after an error in the block the lock can be taken again and the error propagates | the descriptor is closed | test_the_lock_is_released_after_normal_exit_and_after_an_error | error |
| held_lock_times_out | another holder keeps the lock | a fake clock and sleep, timeout 5.0 | raises `LockTimeoutError` naming the path and the seconds (message: see `errors.md`) | the sleep function is called with the poll interval until the clock passes the deadline; no real waiting | test_a_held_lock_times_out_with_a_clear_error_and_no_real_waiting | error |
| lock_taken_after_a_wait | the lock is released while polling | a fake clock | the block runs | the sleep function was called at least once | test_a_lock_that_becomes_free_while_waiting_is_taken | edge |
| dependency_ensure_private_dir_propagates | a lock file in a folder that cannot be made private | defaults | the `OSError` propagates and the block does not run | no lock file is created | test_a_folder_that_cannot_be_made_private_stops_the_lock_and_creates_no_file | error |

## `JsonStore.__init__(directory, filename, lock)`

Describes the store; nothing is created or read yet.

Source: docstring of `JsonStore.__init__`, `src/aoc_framework/users/store_core.py:140-152`.

| case | directory | lock | expected | tests | note |
| ---- | --------- | ---- | -------- | ----- | ---- |
| describe_only | a folder that does not exist yet | `None` | nothing is created; the lock settings are the defaults | test_a_missing_file_reads_as_empty | happy |
| given_lock | any folder | custom `LockSettings` | the custom settings are used by `locked` | test_a_held_lock_times_out_with_a_clear_error_and_no_real_waiting | edge |

## `JsonStore.path (property)`

The file the store reads and writes: the folder and the file name.

Source: docstring of `JsonStore.path`, `src/aoc_framework/users/store_core.py:209-212`.

| case | expected | tests | note |
| ---- | -------- | ----- | ---- |
| joined | `<directory>/<filename>` | test_write_creates_an_owner_only_sorted_newline_terminated_file | happy |

## `JsonStore.__repr__()`

Shows where the store lives, never what it contains.

Source: docstring of `JsonStore.__repr__`, `src/aoc_framework/users/store_core.py:242-244`.

| case | expected | tests | note |
| ---- | -------- | ----- | ---- |
| path_only | `<ClassName>(path='<path>')` without any content | test_repr_never_shows_the_contents | happy |

## `JsonStore.read()`

Reads the file; a missing file reads as empty and a damaged file is reported by path and left untouched.

Source: docstring of `JsonStore.read`, `src/aoc_framework/users/store_core.py:168-192`. `_damaged` is folded in (it builds `DamagedTokenFileError` for the file path; message: see `errors.md`).

| case | given | expected | effects | tests | note |
| ---- | ----- | -------- | ------- | ----- | ---- |
| missing_file | no file | `{}` | nothing is created | test_a_missing_file_reads_as_empty | boundary |
| empty_text | a file with only whitespace | raises `DamagedTokenFileError` | the file is unchanged | test_damaged_files_raise_and_stay_byte_for_byte_unchanged | error |
| not_json | text that is not JSON | raises `DamagedTokenFileError` | the file is unchanged | test_damaged_files_raise_and_stay_byte_for_byte_unchanged | error |
| not_an_object | a JSON list | raises `DamagedTokenFileError` | the file is unchanged | test_damaged_files_raise_and_stay_byte_for_byte_unchanged | error |
| directory_instead_of_file | a directory at the path | raises `DamagedTokenFileError` (the `OSError` is wrapped) | none | test_a_directory_in_place_of_the_file_counts_as_damaged | error |
| not_utf8 | bytes that are not UTF-8 | raises `DamagedTokenFileError` (the `UnicodeDecodeError` is wrapped) | none | test_a_file_that_is_not_utf8_is_damaged | error |
| valid_object | a JSON object | the validated contents | none | test_the_document_hook_changes_what_is_written_and_read_back | happy |

## `JsonStore.write(data)`

Replaces the file atomically with the new contents; the folder is created or tightened to owner-only.

Source: docstring of `JsonStore.write`, `src/aoc_framework/users/store_core.py:194-206`; `ensure_private_dir` and `write_private_atomic` of `private_files.py` are dependencies whose errors propagate.

| case | data | expected | effects | tests | note |
| ---- | ---- | -------- | ------- | ----- | ---- |
| first_write | a mapping | the file holds the mapping as JSON, indented by 2, keys sorted, ending in a newline | the folder (mode 0700) and file (mode 0600) are created owner-only | test_write_creates_an_owner_only_sorted_newline_terminated_file, test_written_json_is_valid_json | happy |
| loose_permissions | an existing file or folder with looser modes | the same | the next write tightens the modes | test_the_next_write_tightens_looser_permissions | edge |
| dependency_write_private_atomic_propagates | the replace fails | the error propagates | the original file stays; no temporary file is left | test_a_crash_before_the_replace_keeps_the_original_and_leaves_no_temp_file | error |
| dependency_ensure_private_dir_propagates | a data folder that cannot be made private | the `OSError` propagates | nothing is written and no folder is created | test_a_folder_that_cannot_be_made_private_stops_the_write_and_creates_no_file | error |

## `JsonStore.locked()`

Holds the shared exclusive lock `.tokens.lock` in the store's folder for a read-modify-write.

Source: docstring of `JsonStore.locked`, `src/aoc_framework/users/store_core.py:155-166`; delegates to `exclusive_lock`.

| case | given | expected | tests | note |
| ---- | ----- | -------- | ----- | ---- |
| free | no other holder | the block runs; the lock is released on exit | test_the_lock_is_released_after_normal_exit_and_after_an_error | happy |
| busy | another holder, a short timeout | raises `LockTimeoutError` | test_a_held_lock_times_out_with_a_clear_error_and_no_real_waiting | error |

## `describe_record(record)`

Returns a short description of an account, never a token: the provider, a slash and the account name.

Source: docstring of `describe_record`, `src/aoc_framework/users/store_core.py:257-266`.

| case | record | expected | tests | note |
| ---- | ------ | -------- | ----- | ---- |
| provider_and_name | `github` / `octocat` / `1001` | `github/octocat` | test_describe_names_the_provider_and_account | happy |

## `AccountRecord`

Source: `src/aoc_framework/users/store_core.py:247-253`.

A typed dictionary for what is recorded about an account, never a token: `provider`, `account_name`, `account_id` and an optional `wait_limit`, whose validity the site settings reader checks, so a bad value never makes the whole file damaged.

| case | given | expected | tests | note |
| ---- | ----- | -------- | ----- | ---- |
| wait_limit_unchecked | a record with a `wait_limit` of any type | the value is kept as given | test_check_record_keeps_the_wait_limit_unvalidated | edge |

## `check_record(record)`

Returns the record as an `AccountRecord`, or `None` when it is invalid; a `wait_limit` is kept without being checked.

Source: docstring of `check_record`, `src/aoc_framework/users/store_core.py:269-296`.

| case | record | expected | tests | note |
| ---- | ------ | -------- | ----- | ---- |
| not_a_dict | `"github"` or `None` | `None` | test_check_record_rejects_anything_that_is_not_a_well_formed_record | error |
| missing_fields | `{"provider": "github"}` | `None` | test_check_record_rejects_anything_that_is_not_a_well_formed_record | error |
| extra_field | the valid fields and `extra` | `None` | test_check_record_rejects_anything_that_is_not_a_well_formed_record | error |
| unsupported_provider | provider `myspace` | `None` | test_check_record_rejects_anything_that_is_not_a_well_formed_record | error |
| empty_account_name | account name empty | `None` | test_check_record_rejects_anything_that_is_not_a_well_formed_record | error |
| non_digit_id | account id `x1` | `None` | test_check_record_rejects_anything_that_is_not_a_well_formed_record | error |
| id_not_a_string | account id `5` | `None` | test_check_record_rejects_anything_that_is_not_a_well_formed_record | error |
| valid | `github` / `octocat` / `1001` | the same record | test_the_account_reader_reads_records | happy |
| wait_limit_kept | the valid fields and `wait_limit` `"soon"` | the record with `wait_limit` `"soon"` (not validated here) | test_check_record_keeps_the_wait_limit_unvalidated | edge |
| non_string_name_or_provider | provider or account name that is not a string | `None` | test_a_provider_or_account_name_that_is_not_text_is_invalid | error |

## `module level` (re-exports)

`store.py` re-exports every public name of this module as the same objects.

Source: module docstring.

| case | expected | tests | note |
| ---- | -------- | ----- | ---- |
| same_objects | each re-exported name is the same object in `store` and `store_core` and is in `store.__all__` | test_store_re_exports_the_shared_helpers_as_the_same_objects | boundary |

## Shared helpers (private)

### `JsonStore._validate(raw)`

Private; the hook a subclass overrides. The default returns the decoded object unchanged.

Source: docstring of `JsonStore._validate`, `src/aoc_framework/users/store_core.py:227-239`.

| case | raw | expected | tests | note |
| ---- | --- | -------- | ----- | ---- |
| default | any decoded object | the same object | test_written_json_is_valid_json | happy |

### `JsonStore._document(data)`

Private; what is written for `data`. The default is `data` itself; a subclass overrides it to wrap the entries.

Source: docstring of `JsonStore._document`, `src/aoc_framework/users/store_core.py:219-225`.

| case | data | expected | tests | note |
| ---- | ---- | -------- | ----- | ---- |
| default | any mapping | the same mapping | test_written_json_is_valid_json | happy |
| overridden | a subclass that wraps the entries in a format number | the wrapper is written and read back | test_the_document_hook_changes_what_is_written_and_read_back | edge |
