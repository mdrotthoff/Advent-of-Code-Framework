# `src/aoc_framework/users/accounts.py`

## `FILENAME` `(constant)`

The file name `accounts.json`, the format number `1`, the two top-level keys and the names of the two old files used in a damaged-file message.

Source: `src/aoc_framework/users/accounts.py:47`.

| case | expected | tests | note |
| ---- | -------- | ----- | ---- |
| value | `accounts.json` | test_the_content_is_the_wrapper_sorted_and_indented, test_a_damaged_old_token_file_stops_the_migration_and_creates_nothing | boundary |

## `FORMAT` `(constant)`

Source: `src/aoc_framework/users/accounts.py:48`.

| case | expected | tests | note |
| ---- | -------- | ----- | ---- |
| value | `1` | test_the_content_is_the_wrapper_sorted_and_indented, test_a_damaged_old_token_file_stops_the_migration_and_creates_nothing | boundary |

## `TOP_LEVEL_KEYS` `(constant)`

Source: `src/aoc_framework/users/accounts.py:49`.

| case | expected | tests | note |
| ---- | -------- | ----- | ---- |
| value | `{"format", "accounts"}` | test_the_content_is_the_wrapper_sorted_and_indented, test_a_damaged_old_token_file_stops_the_migration_and_creates_nothing | boundary |

## `LEGACY_FILES` `(constant)`

Source: `src/aoc_framework/users/accounts.py:50`.

| case | expected | tests | note |
| ---- | -------- | ----- | ---- |
| value | `tokens.json and users.json`, used in a damaged-file message | test_the_content_is_the_wrapper_sorted_and_indented, test_a_damaged_old_token_file_stops_the_migration_and_creates_nothing | boundary |

## `Entry`

Source: `src/aoc_framework/users/accounts.py:53-64`.

A typed dictionary for one stored account: the `token` and, once verified, the account fields `provider`, `account_name` and `account_id` (all three or none; none means the entry needs a sign-in) and an optional `wait_limit`. Any other key found in the file is kept unchanged when it is rewritten.

| case | given | expected | tests | note |
| ---- | ----- | -------- | ----- | ---- |
| account_fields_together | only some of the three account fields | raises `DamagedTokenFileError` | test_a_damaged_file_is_reported_by_name_without_contents | error |
| with_account | the token and the three account fields | the entry is verified | test_valid_entries_read_back_with_and_without_accounts | happy |
| unknown_keys | entries with extra keys | the keys survive a read and a write | test_unknown_entry_keys_survive_a_read_and_write | edge |

## `is_verified(entry)`

Returns whether the entry has a recorded Advent of Code account (the three record fields are all present).

Source: docstring of `is_verified`, `src/aoc_framework/users/accounts.py:67-69`.

| case | entry | expected | tests | note |
| ---- | ----- | -------- | ----- | ---- |
| with_account | token and the three account fields | `True` | test_valid_entries_read_back_with_and_without_accounts | happy |
| token_only | only a token | `False` | test_valid_entries_read_back_with_and_without_accounts | happy |

## `account_of(entry)`

Returns the entry's recorded account, with `wait_limit` if set, or `None`.

Source: docstring of `account_of`, `src/aoc_framework/users/accounts.py:72-83`.

| case | entry | expected | tests | note |
| ---- | ----- | -------- | ----- | ---- |
| not_verified | token only | `None` | test_valid_entries_read_back_with_and_without_accounts | happy |
| with_limit | the three fields and `wait_limit` | the record including `wait_limit` | test_valid_entries_read_back_with_and_without_accounts | happy |
| without_limit | the three fields | the record without a `wait_limit` key | test_account_of_leaves_out_wait_limit_when_none_is_set | boundary |

## `require_unused_token(entries, name, token)`

Refuses a non-empty token that another entry already holds.

Source: docstring of `require_unused_token`, `src/aoc_framework/users/accounts.py:86-96`.

| case | entries | name | token | expected | tests | note |
| ---- | ------- | ---- | ----- | -------- | ----- | ---- |
| empty_token | any | any | empty | returns `None` | test_two_entries_without_a_token_do_not_conflict | boundary |
| unused | other entries with other tokens | `alex` | a new token | returns `None` | test_a_token_that_no_other_entry_holds_is_unused | happy |
| held_by_other | entry `sam` holds the token | `alex` | that token | raises `DuplicateTokenError` naming `alex` and `sam` | test_a_token_held_by_another_entry_is_refused_naming_both | error |
| held_by_self | entry `alex` holds the token | `alex` | that token | returns `None` | test_a_token_held_by_the_same_entry_is_unused | edge |

## `require_free_account(entries, name, account_id)`

Refuses an account id that an entry other than `name` already holds; the entries are checked in name order.

Source: docstring of `require_free_account`, `src/aoc_framework/users/accounts.py:99-110`.

| case | entries | name | account_id | expected | tests | note |
| ---- | ------- | ---- | ---------- | -------- | ----- | ---- |
| free | no entry has the id | `alex` | `1001` | returns `None` | test_an_account_that_no_entry_records_is_free | happy |
| held_by_other | entry `sam` records `1001` | `alex` | `1001` | raises `AccountAlreadyRegisteredError` naming `alex` and the existing `sam` | test_an_account_recorded_by_another_entry_is_refused_naming_both | error |
| held_by_self | entry `alex` records `1001` | `alex` | `1001` | returns `None` | test_an_account_recorded_by_the_same_entry_is_free | edge |
| several_holders | two other entries record it (names in sorted order) | `alex` | the id | the error names the first in sorted order | test_with_two_other_holders_the_first_in_sorted_order_is_named | edge |

## `build_entries(tokens, records)`

Merges the old token map and account records into combined entries: every name in `tokens` becomes an entry (an empty token stays an entry that needs a sign-in) and its record supplies the account fields and `wait_limit`; a record with no token entry is not carried.

Source: docstring of `build_entries`, `src/aoc_framework/users/accounts.py:113-125`.

| case | tokens | records | expected | tests | note |
| ---- | ------ | ------- | -------- | ----- | ---- |
| merged | names with tokens | records for some of them | each entry holds its token and its record | test_build_entries_merges_tokens_with_their_records | happy |
| token_only | a name with a token | no record | the entry holds only the token | test_only_the_token_file_gives_entries_that_need_sign_in | edge |
| record_only | no tokens | a record | an empty result (the record is not carried) | test_only_the_account_file_gives_an_empty_combined_file | edge |

## `AccountsFile.__init__(directory, lock)`

Describes the file `accounts.json` in the private data folder; nothing is read or created yet.

Source: docstring of `AccountsFile.__init__`, `src/aoc_framework/users/accounts.py:136-144`.

| case | directory | lock | expected | tests | note |
| ---- | --------- | ---- | -------- | ----- | ---- |
| describe_only | a folder | `None` | nothing is created; `repr` shows the path and no content | test_repr_shows_the_path_and_no_content, test_a_missing_file_reads_as_empty_and_creates_nothing | happy |

## `AccountsFile.locked()`

Holds the shared lock for a block; a read inside the block migrates without trying to take it again.

Source: docstring of `AccountsFile.locked`, `src/aoc_framework/users/accounts.py:147-163`. Locking itself is `JsonStore.locked` (see `behavior/src/aoc_framework/users/store_core.md`).

| case | given | expected | effects | tests | note |
| ---- | ----- | -------- | ------- | ----- | ---- |
| shared_lock_file | a block | the lock file `.tokens.lock` is used | the shared lock file is created in the folder | test_locking_uses_the_shared_lock_file | happy |
| lock_held | another holder keeps the lock | raises `LockTimeoutError` with a clear message after the wait | nothing is written | test_a_held_lock_blocks_a_second_writer_with_a_clear_error | error |
| writers_take_turns | several writers one after the other | no entry is lost | the final file holds every entry | test_writers_taking_turns_under_the_lock_lose_no_entry | edge |
| read_inside_block | an old file and no combined file, lock held | the read migrates without waiting for the lock | the combined file is created | test_reading_inside_the_held_lock_migrates_without_waiting | edge |
| depth_restored | one block, left normally or by an error | the lock depth is 1 inside the block and 0 after it (a second `locked()` of the same file in one thread waits for the lock like any other holder) | none | test_the_lock_depth_is_one_inside_the_block_and_zero_after_it | edge |

## `AccountsFile.read()`

Reads the entries; the first read creates the combined file from the old files when only those exist.

Source: docstring of `AccountsFile.read`, `src/aoc_framework/users/accounts.py:165-182`; the private `_old_files_exist`, `_old_entries`, `_migrate`, `_require_combinable`, `_use_old_files` and `_warn_and_use` are folded into the rows. Old files are read by `LegacyTokens` and `LegacyAccounts` (see `behavior/src/aoc_framework/users/legacy.md`); writing is `JsonStore.write`.

| case | given | expected | effects | tests | note |
| ---- | ----- | -------- | ------- | ----- | ---- |
| no_file_no_old_files | nothing in the folder | `{}` | nothing is created | test_a_missing_file_reads_as_empty_and_creates_nothing, test_no_old_file_reads_as_empty_and_creates_nothing | boundary |
| valid_entries | a valid combined file with and without accounts | the entries | none | test_valid_entries_read_back_with_and_without_accounts | happy |
| damaged | a damaged file | raises `DamagedTokenFileError` naming the path, never the content | none | test_a_damaged_file_is_reported_by_name_without_contents | error |
| not_utf8 | a file that is not UTF-8 | raises `DamagedTokenFileError` | none | test_a_file_that_is_not_utf8_is_damaged | error |
| unknown_keys | entries with extra keys | the keys survive a read and a write | none | test_unknown_entry_keys_survive_a_read_and_write | edge |
| tokens_registered | entries with tokens | every non-empty token is registered with the redaction filter | `TOKEN_FILTER.register` per token | test_every_token_read_is_registered_for_redaction | edge |
| migrates_both_old_files | `tokens.json` and `users.json`, no combined file | the merged entries | `accounts.json` is created, private; the old files are unchanged | test_both_old_files_become_the_combined_file, test_the_new_file_is_private_and_the_old_files_are_left_alone, test_the_old_files_are_unchanged_by_the_migration | happy |
| only_tokens | only `tokens.json` | entries that need a sign-in | the combined file is created | test_only_the_token_file_gives_entries_that_need_sign_in | edge |
| only_accounts | only `users.json` | `{}` | an empty combined file is created | test_only_the_account_file_gives_an_empty_combined_file | edge |
| second_read | already migrated | the same entries | nothing changes | test_a_second_read_changes_nothing | edge |
| combined_wins | the combined file and different old files | the combined file's entries | the old files are ignored | test_an_existing_combined_file_wins_over_different_old_files, test_later_reads_ignore_changes_to_the_old_files | edge |
| dependency_legacy_read_propagates | a damaged `tokens.json` or `users.json` | raises `DamagedTokenFileError` | no combined file is created | test_a_damaged_old_token_file_stops_the_migration_and_creates_nothing, test_a_damaged_old_account_file_stops_the_migration_and_creates_nothing | error |
| dependency_require_combinable_converted | two old entries hold one account | raises `DamagedTokenFileError` naming `tokens.json and users.json` (from `_require_combinable`) | no combined file is created | test_two_old_entries_holding_one_account_stop_the_migration | error |
| dependency_read_back_swallowed | the written file reads back different | the old entries are served and one warning is logged naming `accounts.json` and no value | the new file is removed | test_a_read_back_that_differs_removes_the_new_file_and_uses_the_old_ones | error |
| dependency_lock_swallowed | the lock is held by another | the old entries are served; the next read migrates | none | test_a_busy_lock_uses_the_old_files_and_the_next_read_migrates | edge |
| dependency_write_swallowed | the folder cannot be written | the old entries are served and one warning is logged | no file is created | test_an_unwritable_folder_uses_the_old_files_and_warns_once | error |
| first_reads_at_once | two first reads at the same time | each returns the entries | one complete file is left | test_two_first_reads_at_once_leave_one_complete_file | edge |
| other_program_migrated | another program creates the file while this one waits | the existing file is read | no second migration | test_a_file_made_by_another_program_meanwhile_is_read_not_migrated | edge |

## `AccountsFile.write(data)`

Writes the entries as one atomic replace of `accounts.json` (inherited `JsonStore.write`; the wrapper is added by `_document`).

Source: `AccountsFile._document`, `src/aoc_framework/users/accounts.py:205-207`; `JsonStore.write` in `behavior/src/aoc_framework/users/store_core.md`.

| case | given | expected | effects | tests | note |
| ---- | ----- | -------- | ------- | ----- | ---- |
| first_write | no file | the entries are stored | a private folder and a private file are created | test_the_first_write_creates_a_private_folder_and_file | happy |
| content | entries | the text is `{"format": 1, "accounts": {...}}`, sorted and indented | none | test_the_content_is_the_wrapper_sorted_and_indented | happy |
| failed_replace | the replace fails | the error propagates | the old file is kept; no temporary file is left | test_a_failed_replace_keeps_the_old_file_and_leaves_no_temporary_file | error |
| failed_first_write | the first write fails | the error propagates | no file is left | test_a_failed_first_write_leaves_no_file | error |

## `module level` (boundaries of the file)

Only this module and `legacy.py` name the stored files; only this module reads the old files.

Source: guard tests of feature 004.

| case | given | expected | tests | note |
| ---- | ----- | -------- | ----- | ---- |
| file_names_in_two_modules | the framework source | the stored file names appear only in the two owning modules | test_the_stored_file_names_appear_only_in_the_two_owning_modules, test_the_scanner_sees_a_string_in_code_but_not_in_a_docstring | boundary |
| only_one_reader | the framework source | only the combined-file module reads the old files | test_only_the_combined_file_module_reads_the_old_files | boundary |
| readers_never_write | `legacy.py` | no write call | test_the_old_file_readers_never_write | boundary |
| no_ambient_user | the framework source | no code uses an ambient user | test_no_code_uses_an_ambient_user | boundary |

## Shared helpers (private)

### `AccountsFile._validate(raw)`

Private; called by `JsonStore.read` with the decoded document. Checks the top-level keys, the format number and every entry, and keeps unknown keys.

Source: `src/aoc_framework/users/accounts.py:276-296`; `_check_entry` and `_require_unique` are folded into the rows.

| case | raw | expected | tests | note |
| ---- | --- | -------- | ----- | ---- |
| valid | `{"format": 1, "accounts": {...}}` with valid entries | the entries | test_valid_entries_read_back_with_and_without_accounts | happy |
| wrong_top_keys | keys other than `format` and `accounts` | raises `DamagedTokenFileError` | test_a_damaged_file_is_reported_by_name_without_contents | error |
| wrong_format_number | `format` is `2`, or `true` | raises `DamagedTokenFileError` | test_a_damaged_file_is_reported_by_name_without_contents | error |
| accounts_not_an_object | `accounts` is a list | raises `DamagedTokenFileError` | test_a_damaged_file_is_reported_by_name_without_contents | error |
| bad_name | an entry name that does not match the name pattern | raises `DamagedTokenFileError` | test_a_damaged_file_is_reported_by_name_without_contents | error |
| entry_not_an_object | an entry that is not an object | raises `DamagedTokenFileError` | test_a_damaged_file_is_reported_by_name_without_contents | error |
| token_not_a_string | `token` missing or not a string | raises `DamagedTokenFileError` | test_a_damaged_file_is_reported_by_name_without_contents | error |
| partial_account | only some of the three account fields | raises `DamagedTokenFileError` | test_a_damaged_file_is_reported_by_name_without_contents | error |
| invalid_record | account fields that `check_record` rejects | raises `DamagedTokenFileError` | test_a_damaged_file_is_reported_by_name_without_contents | error |
| duplicate_token | two entries with the same non-empty token | raises `DamagedTokenFileError` | test_a_damaged_file_is_reported_by_name_without_contents | error |
| duplicate_account | two entries with the same account id | raises `DamagedTokenFileError` | test_a_damaged_file_is_reported_by_name_without_contents | error |
| empty_tokens_allowed | two entries with an empty token | accepted | test_two_entries_without_a_token_do_not_conflict | boundary |
