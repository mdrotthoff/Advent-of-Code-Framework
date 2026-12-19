# `src/aoc_framework/site/settings.py`

`config.json` in the private data folder holds the request gap, the default wait limit and the contact address; an account record in `accounts.json` may hold its own `wait_limit`. A wait limit resolves in three layers: the account's own value, else the default in `config.json`, else the built-in default. A missing `config.json` is created with the defaults the first time the settings are read; an existing one (valid, empty, damaged or incomplete) is never created over, changed or completed by a read. A value that is not usable is ignored with a warning that names the file and the key or account and never quotes the value. The settings are read once per data folder and cached; the setters validate first, change one value under the shared lock, keep every other entry and apply the change at once.

## `DEFAULT_REQUEST_GAP` `(constant)`

Source: `src/aoc_framework/site/settings.py:55`.

| case | expected | tests | note |
| ---- | -------- | ----- | ---- |
| value | `2.0` seconds | test_the_built_in_defaults_are_the_documented_ones | boundary |

## `DEFAULT_WAIT_LIMIT` `(constant)`

Source: `src/aoc_framework/site/settings.py:56`.

| case | expected | tests | note |
| ---- | -------- | ----- | ---- |
| value | `120.0` seconds | test_the_built_in_defaults_are_the_documented_ones | boundary |

## `DEFAULTS` `(constant)`

Source: `src/aoc_framework/site/settings.py:76-80`.

| case | expected | tests | note |
| ---- | -------- | ----- | ---- |
| value | the built-in defaults, with the default contact | test_the_built_in_defaults_are_the_documented_ones | boundary |

## `CONFIG_FILENAME` `(constant)`

Source: `src/aoc_framework/site/settings.py:54`.

| case | expected | tests | note |
| ---- | -------- | ----- | ---- |
| value | the file name of the users paths module | test_the_first_settings_read_creates_the_combined_file | boundary |

## `LOCK_SETTINGS` `(constant)`

Source: `src/aoc_framework/site/settings.py:57`.

| case | expected | tests | note |
| ---- | -------- | ----- | ---- |
| value | the lock settings of the shared lock; tests replace it to avoid waiting | test_a_file_that_cannot_be_created_warns_and_uses_the_defaults | boundary |

## `SiteSettings(request_gap, default_wait_limit, contact_email)`

A frozen value holding the three program-level settings.

Source: docstring of `SiteSettings`, `src/aoc_framework/site/settings.py:61-73`.

| case | given | expected | tests | note |
| ---- | ----- | -------- | ----- | ---- |
| fields | three values | kept as given | test_a_valid_file_is_read_and_left_untouched | happy |

## `is_valid_seconds(value)`

True for a JSON number (not a boolean) that is finite and not negative.

Source: docstring of `is_valid_seconds`, `src/aoc_framework/site/settings.py:95-109`.

| case | given | expected | tests | note |
| ---- | ----- | -------- | ----- | ---- |
| valid | finite numbers, zero or more | `True` | test_numbers_that_are_finite_and_not_negative_are_valid, test_any_generated_non_negative_finite_float_is_valid | happy |
| invalid | everything else (negative, infinite, not-a-number, boolean, text, none) | `False` | test_everything_else_is_not_a_valid_number_of_seconds, test_any_generated_negative_float_is_not_valid | error |

## `default_values()`, `config_text(data)`, `defaults_text()`

The three defaults as a dictionary; the form in which `config.json` is always written (two-space indent, sorted keys, a final newline); the text of a fresh file.

Source: `src/aoc_framework/site/settings.py:112-128`.

| case | given | expected | tests | note |
| ---- | ----- | -------- | ----- | ---- |
| fresh_file | no file | the file holds the defaults text | test_a_missing_file_is_created_with_the_defaults_owner_only | happy |
| written_form | any setter | sorted, indented, final newline | test_a_setter_keeps_every_other_entry_and_writes_owner_only | edge |

## `current_settings()`

Returns the program-level settings of the current data folder; the first call reads `config.json` (creating it with the defaults when absent), later calls return the same values until the cache is dropped. The private `_pick_number`, `_pick_contact`, `_parse_config`, `_load_config`, `_create_defaults` and `_read_config` belong to this behavior.

Source: docstring of `current_settings`, `src/aoc_framework/site/settings.py:265-274`.

| case | given | expected | effects | tests | note |
| ---- | ----- | -------- | ------- | ----- | ---- |
| missing_file | no file | the file is created with the defaults, owner-only | file written | test_a_missing_file_is_created_with_the_defaults_owner_only | happy |
| valid_file | a valid file | read and left untouched | none | test_a_valid_file_is_read_and_left_untouched | happy |
| unusable_file | an empty, damaged or unreadable file | never changed, the defaults apply | none | test_an_unusable_file_is_never_changed_and_gives_the_defaults | error |
| incomplete_file | missing keys | not completed, the defaults apply to them | none | test_an_incomplete_file_is_not_completed_and_missing_keys_use_the_defaults | edge |
| bad_value | an unusable value | falls back for that key only, with a warning that has no content | log | test_a_bad_value_falls_back_for_that_key_only_with_a_content_free_warning | edge |
| dependency_write_private_atomic_swallowed | a file that cannot be created | warns and uses the defaults | log | test_a_file_that_cannot_be_created_warns_and_uses_the_defaults | error |
| dependency_exclusive_lock_swallowed | the lock cannot be taken while the file is created | warns and uses the defaults, no file is created | log | test_a_held_lock_while_creating_the_defaults_warns_and_uses_them | error |
| dependency_data_dir_propagates | no data folder can be chosen | `DataFolderNotFoundError`, nothing is created | none | test_reading_the_settings_with_no_data_folder_raises_and_creates_nothing | error |
| not_overwritten | a file that appeared meanwhile | never written over | none | test_creating_the_defaults_never_writes_over_a_file_that_appeared_meanwhile | edge |
| read_once | repeated calls | the files are read once until the cache is dropped | none | test_the_settings_are_read_once_until_the_cache_is_dropped | edge |
| per_folder | two data folders | each has its own cached settings | none | test_each_data_folder_has_its_own_cached_settings | edge |
| threads | two threads reading a missing file | one complete file is left | file | test_two_threads_reading_from_a_missing_file_leave_one_complete_file | edge |
| configured_folder | a configured data folder | the settings come from it | none | test_the_settings_come_from_the_configured_data_folder | happy |
| combined_file | the first read | creates the combined file | file | test_the_first_settings_read_creates_the_combined_file | happy |
| damaged_old_file | a damaged old file | the defaults, nothing created | none | test_a_damaged_old_file_gives_the_defaults_and_creates_nothing | error |

## `wait_limit_for(name)`

The account's own limit, else the default in `config.json`, else 120 seconds. An unusable account limit falls to the next layer for that account only; a damaged accounts file gives the defaults with a warning (`_read_account_limits`).

Source: docstring of `wait_limit_for`, `src/aoc_framework/site/settings.py:277-287`.

| case | given | expected | tests | note |
| ---- | ----- | -------- | ----- | ---- |
| layers | own, default, none | account, then default, then built-in | test_the_wait_limit_resolves_account_then_default_then_built_in | happy |
| built_in_last | no default in the file | the built-in limit | test_with_no_default_in_the_file_the_built_in_limit_is_last | edge |
| bad_account_limit | an unusable account limit | the next layer for that account only | test_a_bad_account_limit_falls_to_the_next_layer_for_that_account_only, test_a_bad_wait_limit_in_the_accounts_file_affects_only_that_account | edge |
| dependency_account_store_read_swallowed | a damaged accounts file | the defaults and a warning | test_a_damaged_accounts_file_gives_the_defaults_and_a_warning | error |

## `reset_settings_cache()` and `reload_settings()`

`reset_settings_cache` drops the cached settings; `reload_settings` also reads both files again and returns the settings now in force.

Source: `src/aoc_framework/site/settings.py:290-303`.

| case | given | expected | tests | note |
| ---- | ----- | -------- | ----- | ---- |
| hand_edit | a hand edit of the file | seen only after a reload | test_a_hand_edit_is_seen_only_after_a_reload | happy |
| reload_fallback | unusable values | the fallback applies after a reload | test_a_reload_applies_the_fallback_to_unusable_values | edge |

## `set_request_gap(seconds)`

Change one value of `config.json` under the shared lock, keeping every other entry, and apply it in the running program at once. A missing file is created from the defaults first; a damaged one is refused and left as it was. `_read_raw_config`, `_set_config_key`, `_change_program_setting` and `_checked_seconds` belong to this behavior.

Source: docstring of `set_request_gap`, `src/aoc_framework/site/settings.py:361-377`.

| case | given | seconds | expected | effects | tests | note |
| ---- | ----- | ------- | -------- | ------- | ----- | ---- |
| keeps_entries | a file with other entries | a valid number | the other entries are kept, owner-only | file written | test_a_setter_keeps_every_other_entry_and_writes_owner_only | happy |
| applies_at_once | any | a valid number | applies without a reload | cache updated | test_a_setter_applies_at_once_without_a_reload | happy |
| creates_file | no file | a valid number | the file is created from the defaults | file written | test_a_setter_creates_the_file_from_the_defaults_when_absent | edge |
| invalid_number | an invalid number | not usable | `InvalidSettingError`, nothing touched | none | test_an_invalid_number_is_refused_and_nothing_is_touched | error |
| damaged_config | a damaged file | any | `SettingsFileDamagedError`, left as it was | none | test_a_damaged_config_is_refused_and_left_as_it_was | error |
| dependency_exclusive_lock_propagates | the lock cannot be taken | any | `LockTimeoutError`, the file is left as it was | none | test_a_setter_that_cannot_get_the_lock_raises_and_changes_nothing | error |
| dependency_ensure_private_dir_propagates | the folder cannot be made private | any | the `OSError` propagates and the file is left as it was | none | test_a_setter_whose_folder_cannot_be_made_private_raises_and_changes_nothing | error |
| round_trip | any valid number | any | round-trips | file | test_any_valid_number_round_trips | edge |
| invalid_leaves_bytes | any invalid value | any | the file bytes are identical | none | test_any_invalid_value_leaves_the_file_bytes_identical | boundary |
| two_keys_threads | two threads, different keys | any | both land | file | test_two_threads_setting_different_keys_both_land | edge |

## `set_default_wait_limit(seconds)`

Change one value of `config.json` under the shared lock, keeping every other entry, and apply it in the running program at once. A missing file is created from the defaults first; a damaged one is refused and left as it was. `_read_raw_config`, `_set_config_key`, `_change_program_setting` and `_checked_seconds` belong to this behavior.

Source: docstring of `set_default_wait_limit`, `src/aoc_framework/site/settings.py:380-396`.

| case | given | seconds | expected | effects | tests | note |
| ---- | ----- | ------- | -------- | ------- | ----- | ---- |
| keeps_entries | a file with other entries | a valid number | the other entries are kept, owner-only | file written | test_a_setter_keeps_every_other_entry_and_writes_owner_only | happy |
| applies_at_once | any | a valid number | applies without a reload | cache updated | test_a_setter_applies_at_once_without_a_reload | happy |
| creates_file | no file | a valid number | the file is created from the defaults | file written | test_a_setter_creates_the_file_from_the_defaults_when_absent | edge |
| invalid_number | an invalid number | not usable | `InvalidSettingError`, nothing touched | none | test_an_invalid_number_is_refused_and_nothing_is_touched | error |
| damaged_config | a damaged file | any | `SettingsFileDamagedError`, left as it was | none | test_a_damaged_config_is_refused_and_left_as_it_was | error |
| dependency_exclusive_lock_propagates | the lock cannot be taken | any | `LockTimeoutError`, the file is left as it was | none | test_a_setter_that_cannot_get_the_lock_raises_and_changes_nothing | error |
| dependency_ensure_private_dir_propagates | the folder cannot be made private | any | the `OSError` propagates and the file is left as it was | none | test_a_setter_whose_folder_cannot_be_made_private_raises_and_changes_nothing | error |
| round_trip | any valid number | any | round-trips | file | test_any_valid_number_round_trips | edge |
| invalid_leaves_bytes | any invalid value | any | the file bytes are identical | none | test_any_invalid_value_leaves_the_file_bytes_identical | boundary |
| two_keys_threads | two threads, different keys | any | both land | file | test_two_threads_setting_different_keys_both_land | edge |

## `set_contact_email(address)`

Change one value of `config.json` under the shared lock, keeping every other entry, and apply it in the running program at once. A missing file is created from the defaults first; a damaged one is refused and left as it was. `_read_raw_config`, `_set_config_key`, `_change_program_setting` and `_checked_seconds` belong to this behavior.

Source: docstring of `set_contact_email`, `src/aoc_framework/site/settings.py:399-416`.

| case | given | address | expected | effects | tests | note |
| ---- | ----- | ------- | -------- | ------- | ----- | ---- |
| keeps_entries | a file with other entries | a valid address | the other entries are kept, owner-only | file written | test_a_setter_keeps_every_other_entry_and_writes_owner_only | happy |
| applies_at_once | any | a valid address | applies without a reload | cache updated | test_a_setter_applies_at_once_without_a_reload | happy |
| creates_file | no file | a valid address | the file is created from the defaults | file written | test_a_setter_creates_the_file_from_the_defaults_when_absent | edge |
| invalid_contact | an invalid contact | not usable | `InvalidSettingError`, no file created | none | test_an_invalid_contact_is_refused_and_creates_no_file | error |
| damaged_config | a damaged file | any | `SettingsFileDamagedError`, left as it was | none | test_a_damaged_config_is_refused_and_left_as_it_was | error |
| dependency_exclusive_lock_propagates | the lock cannot be taken | any | `LockTimeoutError`, the file is left as it was | none | test_a_setter_that_cannot_get_the_lock_raises_and_changes_nothing | error |
| dependency_ensure_private_dir_propagates | the folder cannot be made private | any | the `OSError` propagates and the file is left as it was | none | test_a_setter_whose_folder_cannot_be_made_private_raises_and_changes_nothing | error |
| invalid_leaves_bytes | any invalid value | any | the file bytes are identical | none | test_any_invalid_value_leaves_the_file_bytes_identical | boundary |
| two_keys_threads | two threads, different keys | any | both land | file | test_two_threads_setting_different_keys_both_land | edge |

## `set_wait_limit(name, seconds)` and `clear_wait_limit(name)`

Give one account its own wait limit in `accounts.json` and apply it at once, or remove it so the default applies. The value is checked before the user.

Source: docstrings of both functions, `src/aoc_framework/site/settings.py:426-456`; `_change_account_limit` belongs to this behavior.

| case | given | params | expected | effects | tests | note |
| ---- | ----- | ------ | -------- | ------- | ----- | ---- |
| sets_one | a registered account | a valid value | changes that account and applies at once | file written | test_set_wait_limit_changes_one_account_and_applies_at_once | happy |
| clear | an account with a limit | none | falls back to the default and the field is removed | file written | test_clear_wait_limit_falls_back_to_the_default_and_removes_the_field | happy |
| invalid_first | an invalid value and an unknown user | not usable | refused before the user is checked | none | test_an_invalid_account_limit_is_refused_before_the_user_is_checked | error |
| unregistered | an unregistered user | any | `UnknownUserError` | none | test_an_unregistered_user_is_refused | error |
| dependency_account_store_set_wait_limit_propagates | a registered user with no recorded account | any | `AccountNotRecordedError` | none | test_a_registered_user_with_no_recorded_account_is_refused | error |
| dependency_token_store_names_propagates | a damaged accounts file | any | `DamagedTokenFileError`, left as it was | none | test_a_damaged_accounts_file_is_refused_and_left_as_it_was | error |
| two_accounts_threads | two threads, two accounts | any | both land | file | test_two_threads_setting_two_accounts_both_land | edge |
| kept_after_verify | a later verified account record | none | keeps the limit | none | test_a_later_verified_account_record_keeps_the_limit | edge |
