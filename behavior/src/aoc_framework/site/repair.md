# `src/aoc_framework/site/repair.py`

`repair_settings` is explicit and owner-invoked: nothing in the framework calls it (a test guards that). It brings a missing, incomplete, unusable or damaged `config.json` to a good state under the shared lock, owner-only and all at once, keeps a new backup of a whole file that was damaged, and reports key and file names, never a value. A dry run only reads: it takes no lock and creates nothing.

## `CONFIG_FILENAME` `(constant)`

Source: `src/aoc_framework/site/repair.py:36`.

| case | expected | tests | note |
| ---- | -------- | ----- | ---- |
| value | the settings module's file name | test_the_repair_module_is_the_one_that_holds_the_names | boundary |

## `BACKUP_INFIX` `(constant)`

Source: `src/aoc_framework/site/repair.py:37`.

| case | expected | tests | note |
| ---- | -------- | ----- | ---- |
| value | a backup is named `config.json.damaged-<UTC stamp>` | test_a_backup_is_named_with_the_utc_time | boundary |

## `STAMP_FORMAT` `(constant)`

Source: `src/aoc_framework/site/repair.py:38`.

| case | expected | tests | note |
| ---- | -------- | ----- | ---- |
| value | a backup is named `config.json.damaged-<UTC stamp>` | test_a_backup_is_named_with_the_utc_time | boundary |

## `CREATED` `(constant)`

Source: `src/aoc_framework/site/repair.py:39`.

| case | expected | tests | note |
| ---- | -------- | ----- | ---- |
| value | `created` | test_the_action_and_the_report_are_values_that_also_take_positions | boundary |

## `ADDED` `(constant)`

Source: `src/aoc_framework/site/repair.py:40`.

| case | expected | tests | note |
| ---- | -------- | ----- | ---- |
| value | `added` | test_the_action_and_the_report_are_values_that_also_take_positions | boundary |

## `REPLACED` `(constant)`

Source: `src/aoc_framework/site/repair.py:41`.

| case | expected | tests | note |
| ---- | -------- | ----- | ---- |
| value | `replaced` | test_the_action_and_the_report_are_values_that_also_take_positions | boundary |

## `BACKED_UP` `(constant)`

Source: `src/aoc_framework/site/repair.py:42`.

| case | expected | tests | note |
| ---- | -------- | ----- | ---- |
| value | `backed_up` | test_the_action_and_the_report_are_values_that_also_take_positions | boundary |

## `CHECKS` `(constant)`

Source: `src/aoc_framework/site/repair.py:98-102`.

| case | expected | tests | note |
| ---- | -------- | ----- | ---- |
| value | exactly the three settings keys are checked | test_several_problems_are_reported_in_key_order | boundary |

## `RepairAction(kind, subject)`

One thing a repair did, or would do. The subject is a key name, the settings file name or the backup file name, never a value.

Source: docstring of `RepairAction`, `src/aoc_framework/site/repair.py:45-56`.

| case | given | expected | tests | note |
| ---- | ----- | -------- | ----- | ---- |
| value_type | kind and subject | a frozen value that also takes positions | test_the_action_and_the_report_are_values_that_also_take_positions | happy |
| no_values | any report, log or error | holds no value | test_the_report_log_and_errors_never_hold_a_value | boundary |

## `RepairReport(dry_run, actions)` and `RepairReport.changed`

What a repair or a dry run found or did; `changed` tells whether the file was (or would be) changed, that is whether there are actions.

Source: docstring of `RepairReport`, `src/aoc_framework/site/repair.py:59-75`.

| case | given | expected | tests | note |
| ---- | ----- | -------- | ----- | ---- |
| changed | actions | `changed` is true | test_a_dry_run_reports_the_same_actions_as_the_repair | happy |
| good_file | no actions | `changed` is false | test_a_complete_good_file_is_not_rewritten | boundary |
| value_type | a report | a frozen value that also takes positions | test_the_action_and_the_report_are_values_that_also_take_positions | happy |

## `repair_settings(dry_run=False)`

A missing file is created with the defaults; a whole file that is damaged (empty, not UTF-8, not JSON, not an object) is kept as a new backup next to it and replaced by the defaults; in an object a missing key is added and an unusable value is replaced by its default (without a backup). Valid values and unknown keys are kept. Backups are never overwritten or deleted. With `dry_run` only the reading is done: no lock, no folder, no lock file, no backup, no write, no reload. The helpers `_plan`, `_decode`, `_read`, `_backup_names`, `_free_backup_name`, `_write_backup` and `_report` belong to this behavior.

Source: docstring of `repair_settings`, `src/aoc_framework/site/repair.py:204-251`.

| case | given | params | expected | effects | tests | note |
| ---- | ----- | ------ | -------- | ------- | ----- | ---- |
| missing_file | no `config.json` | none | created with the three defaults | file written, reload | test_a_missing_file_is_created_with_the_three_defaults | happy |
| damaged_file | a damaged whole file | none | backed up, then replaced by the defaults | backup and file written | test_a_damaged_file_is_backed_up_and_replaced | error |
| incomplete | an object lacking keys | none | only the missing keys are added | file written | test_an_incomplete_file_gets_only_the_missing_keys | edge |
| unusable_value | an unusable value | none | replaced by its default, no backup | file written | test_an_unusable_value_gets_its_default_without_a_backup | edge |
| key_order | several problems | none | reported in key order | none | test_several_problems_are_reported_in_key_order | edge |
| good_file | a complete good file | none | not rewritten, no actions | none | test_a_complete_good_file_is_not_rewritten | boundary |
| kept | valid values and unknown keys | none | kept | none | test_valid_values_and_unknown_keys_are_kept | edge |
| idempotent | a second repair | none | finds nothing to do | none | test_a_second_repair_finds_nothing_to_do | edge |
| unreadable | a file that cannot be read | none | the `OSError` propagates, nothing changes | none | test_a_file_that_cannot_be_read_propagates_and_changes_nothing | error |
| dry_run | any | `dry_run=True` | writes nothing, reports what would happen | none | test_a_dry_run_writes_nothing_and_reports_what_would_happen | happy |
| dry_run_same | any | `dry_run=True` | the same actions as the repair | none | test_a_dry_run_reports_the_same_actions_as_the_repair | happy |
| dry_run_backup_name | a damaged file | `dry_run=True` | names the backup the repair would use | none | test_a_dry_run_names_the_backup_the_repair_would_use | edge |
| dry_run_no_folder | no folder yet | `dry_run=True` | creates no folder and no lock file | none | test_a_dry_run_creates_no_folder_and_no_lock_file | boundary |
| dry_run_no_lock | any | `dry_run=True` | takes no lock | none | test_a_dry_run_takes_no_lock_and_makes_no_lock_file | boundary |
| dry_run_unlockable | a folder that cannot be locked | `dry_run=True` | still works | none | test_a_dry_run_works_on_a_folder_it_cannot_lock | edge |
| dependency_exclusive_lock_propagates | the lock cannot be taken | none | `LockTimeoutError`, nothing changes | none | test_a_repair_that_cannot_get_the_lock_changes_nothing | error |
| dependency_ensure_private_dir_propagates | the folder cannot be made private | none | the `OSError` propagates before the lock is taken and nothing changes | none | test_a_folder_that_cannot_be_made_private_stops_the_repair_before_the_lock | error |
| dependency_fsync_directory_propagates | the backup's folder cannot be synced | none | the `OSError` propagates | none | test_a_failed_directory_sync_of_the_backup_reaches_the_caller | error |
| dependency_reload_settings_propagates | the reload after a repair fails | none | the error propagates; the repaired file is already written | none | test_a_failed_reload_after_the_repair_reaches_the_caller | error |
| logged | a repair that changed the file | none | the actions are returned | one INFO record `repaired config.json: <kind> <subject>, ...` on the repair logger, then the settings reload; none for a dry run or a good file | test_a_repair_logs_one_info_record_naming_the_actions_and_a_dry_run_logs_none | edge |
| reload | a repair or a dry run | both | a dry run does not reload, a repair does | reload | test_a_dry_run_does_not_reload_and_a_repair_does | edge |
| reload_only_after_repair | process settings | none | reloaded after a repair only | reload | test_the_settings_of_the_process_are_reloaded_after_a_repair_only | edge |
| backup_name | a backup | none | named with the UTC time | file | test_a_backup_is_named_with_the_utc_time | happy |
| backup_taken | a taken name | none | gets a number and is never overwritten | file | test_a_taken_backup_name_gets_a_number_and_is_never_overwritten | edge |
| lock_error_text | a lock error | none | its text holds no value | none | test_the_lock_error_text_holds_no_value | boundary |
| owner_only | the files | none | owner-only | files | test_the_files_are_owner_only | boundary |
| missing_folder | a missing folder | none | created owner-only | folder | test_a_missing_folder_is_created_owner_only | edge |
| dependency_data_dir_propagates | no folder can be chosen | none | raises and creates nothing | none | test_no_folder_to_choose_raises_and_creates_nothing | error |
| concurrent | two repairs started together | none | one file and every backup are left | files | test_two_repairs_started_together_leave_one_file_and_every_backup | edge |
| dependency_write_private_atomic_propagates | a failure while writing | none | the old file is left | none | test_a_failure_while_writing_leaves_the_old_file | error |
| variable_folder | a folder chosen by the variable, damaged file | none | repaired | file | test_a_folder_chosen_by_the_variable_with_a_damaged_file_is_repaired | edge |
| configured_folder | a configured folder damaged afterwards | none | repaired | file | test_a_configured_folder_damaged_afterwards_is_repaired | edge |
| dependency_data_dir_rejected_propagates | a folder that is not a data folder | none | not accepted | none | test_repair_mode_does_not_accept_a_folder_that_is_not_a_data_folder | error |
| reads_leave_file | reads of a damaged file | none | leave it byte for byte | none | test_reads_leave_a_damaged_file_byte_for_byte | boundary |
| setter_leaves_file | a setter on a damaged file | none | raises and leaves it byte for byte | none | test_a_setter_raises_and_leaves_a_damaged_file_byte_for_byte | error |
| setter_points_to_repair | a setter on a damaged folder | none | the error points to the repair | none | test_a_setter_on_a_damaged_folder_points_to_the_repair | error |
| message_points | the damaged-file message | none | points to the repair | none | test_the_damaged_file_message_points_to_the_repair | error |
