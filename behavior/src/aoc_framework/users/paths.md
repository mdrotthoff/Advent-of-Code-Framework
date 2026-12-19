# `src/aoc_framework/users/paths.py`

## `DATA_DIR_NAME` `(constant)`

Source: `src/aoc_framework/users/paths.py:42`.

| case | expected | tests | note |
| ---- | -------- | ----- | ---- |
| value | `aoc-data` and `pyproject.toml` | test_the_default_data_dir_is_aoc_data_in_the_checkout | boundary |

## `PROJECT_MARKER` `(constant)`

Source: `src/aoc_framework/users/paths.py:43`.

| case | expected | tests | note |
| ---- | -------- | ----- | ---- |
| value | `aoc-data` and `pyproject.toml` | test_the_default_data_dir_is_aoc_data_in_the_checkout | boundary |

## `ENV_FRAMEWORK_DATA_DIR` `(constant)`

Source: `src/aoc_framework/users/paths.py:44`.

| case | expected | tests | note |
| ---- | -------- | ----- | ---- |
| value | `AOC_FRAMEWORK_DATA_DIR`, the variable that is read | test_the_variable_wins_over_the_checkout_default | boundary |

## `ENV_DATA_DIR` `(constant)`

Source: `src/aoc_framework/users/paths.py:45`.

| case | expected | tests | note |
| ---- | -------- | ----- | ---- |
| value | `AOCD_DIR`, set for aocd and never read back | test_data_dir_ignores_a_raw_aocd_dir, test_a_raw_aocd_dir_does_not_count_as_a_choice | boundary |

## `ENV_CONFIG_DIR` `(constant)`

Source: `src/aoc_framework/users/paths.py:46`.

| case | expected | tests | note |
| ---- | -------- | ----- | ---- |
| value | `AOCD_CONFIG_DIR`, set for aocd | test_configure_aocd_creates_the_directory_and_sets_the_environment | boundary |

## `CONFIG_FILENAME` `(constant)`

Source: `src/aoc_framework/users/paths.py:47`.

| case | expected | tests | note |
| ---- | -------- | ----- | ---- |
| value | `config.json` and `token2id.json` | test_a_settings_file_made_by_the_framework_marks_a_data_folder | boundary |

## `MEMO_FILENAME` `(constant)`

Source: `src/aoc_framework/users/paths.py:48`.

| case | expected | tests | note |
| ---- | -------- | ----- | ---- |
| value | `config.json` and `token2id.json` | test_a_settings_file_made_by_the_framework_marks_a_data_folder | boundary |

## `MARKER_FILES` `(constant)`

Source: `src/aoc_framework/users/paths.py:49-58`.

| case | expected | tests | note |
| ---- | -------- | ----- | ---- |
| value | the files that mark a folder as a data folder | test_new_empty_and_framework_made_folders_are_accepted | boundary |

## `AOCD_MODULE_CONSTANTS` `(constant)`

Source: `src/aoc_framework/users/paths.py:59-63`.

| case | expected | tests | note |
| ---- | -------- | ----- | ---- |
| value | the aocd modules and constants to patch | test_configure_aocd_patches_every_imported_aocd_copy_of_the_constants | boundary |

## `PACKAGE_DIR` `(constant)`

Source: `src/aoc_framework/users/paths.py:64`.

| case | expected | tests | note |
| ---- | -------- | ----- | ---- |
| value | the package folder and the depth of the project root above this module | test_a_folder_inside_the_package_is_refused, test_a_very_short_path_is_not_a_checkout | boundary |

## `CHECKOUT_DEPTH` `(constant)`

Source: `src/aoc_framework/users/paths.py:65`.

| case | expected | tests | note |
| ---- | -------- | ----- | ---- |
| value | the package folder and the depth of the project root above this module | test_a_folder_inside_the_package_is_refused, test_a_very_short_path_is_not_a_checkout | boundary |

## `NOT_ABSOLUTE` `(constant)`

Source: `src/aoc_framework/users/paths.py:66-75`.

| case | expected | tests | note |
| ---- | -------- | ----- | ---- |
| value | reason 1 of `REJECTION_REASONS` | test_the_rejection_of_a_foreign_folder_points_to_the_repair | boundary |

## `INSIDE_PACKAGE` `(constant)`

Source: `src/aoc_framework/users/paths.py:66-75`.

| case | expected | tests | note |
| ---- | -------- | ----- | ---- |
| value | reason 2 of `REJECTION_REASONS` | test_the_rejection_of_a_foreign_folder_points_to_the_repair | boundary |

## `CANNOT_EXAMINE` `(constant)`

Source: `src/aoc_framework/users/paths.py:66-75`.

| case | expected | tests | note |
| ---- | -------- | ----- | ---- |
| value | reason 3 of `REJECTION_REASONS` | test_the_rejection_of_a_foreign_folder_points_to_the_repair | boundary |

## `NOT_A_DIRECTORY` `(constant)`

Source: `src/aoc_framework/users/paths.py:66-75`.

| case | expected | tests | note |
| ---- | -------- | ----- | ---- |
| value | reason 4 of `REJECTION_REASONS` | test_the_rejection_of_a_foreign_folder_points_to_the_repair | boundary |

## `NOT_OWNED` `(constant)`

Source: `src/aoc_framework/users/paths.py:66-75`.

| case | expected | tests | note |
| ---- | -------- | ----- | ---- |
| value | reason 5 of `REJECTION_REASONS` | test_the_rejection_of_a_foreign_folder_points_to_the_repair | boundary |

## `NOT_WRITABLE` `(constant)`

Source: `src/aoc_framework/users/paths.py:66-75`.

| case | expected | tests | note |
| ---- | -------- | ----- | ---- |
| value | reason 6 of `REJECTION_REASONS` | test_the_rejection_of_a_foreign_folder_points_to_the_repair | boundary |

## `NOT_A_DATA_FOLDER` `(constant)`

Source: `src/aoc_framework/users/paths.py:66-75`.

| case | expected | tests | note |
| ---- | -------- | ----- | ---- |
| value | reason 7 of `REJECTION_REASONS` | test_the_rejection_of_a_foreign_folder_points_to_the_repair | boundary |

## `DIFFERENT_FOLDER` `(constant)`

Source: `src/aoc_framework/users/paths.py:66-75`.

| case | expected | tests | note |
| ---- | -------- | ----- | ---- |
| value | reason 8 of `REJECTION_REASONS` | test_the_rejection_of_a_foreign_folder_points_to_the_repair | boundary |

## `find_checkout_root(start)`

Returns the repository root when the source is a checkout, otherwise `None`.

Source: docstring of `find_checkout_root`, `src/aoc_framework/users/paths.py:81-109`.

| case | given | expected | tests | note |
| ---- | ----- | -------- | ----- | ---- |
| real_checkout | this module in the checkout | the root | test_the_real_source_is_a_checkout | happy |
| right_layout | `<root>/src/aoc_framework/users/paths.py` and a project file of this distribution | the root | test_a_checkout_layout_with_the_right_project_name_is_found | happy |
| installed | an installed layout | `None` | test_an_installed_layout_is_not_a_checkout | edge |
| other_project | the same layout but another project name | `None` | test_another_project_in_the_same_layout_is_not_a_checkout | edge |
| unusable_file | the project file is unreadable or not TOML | `None` | test_an_unusable_project_file_means_not_a_checkout | error |
| short_path | the path has too few parents | `None` | test_a_very_short_path_is_not_a_checkout | boundary |
| symlink | the module is a symlink | resolved first | test_a_symlink_to_the_module_is_resolved | edge |
| project_not_a_table | the `project` entry is not a table | `None` | test_a_project_entry_that_is_not_a_table_means_not_a_checkout | edge |

## `resolve_data_dir(data_dir, repairing)`

Returns the runtime data folder; nothing is created.

Source: docstring of `resolve_data_dir`, `src/aoc_framework/users/paths.py:206-234`.

| case | given | expected | tests | note |
| ---- | ----- | -------- | ----- | ---- |
| explicit | an explicit folder and the variable set | the explicit folder | test_an_explicit_data_dir_wins_over_the_variable | happy |
| variable | only the variable | the variable's folder; listing creates nothing | test_the_variable_chooses_a_real_folder_and_listing_creates_nothing | happy |
| blank_variable | an empty or blank variable | ignored | test_an_empty_or_blank_variable_is_ignored | edge |
| variable_over_checkout | the variable and a checkout | the variable | test_the_variable_wins_over_the_checkout_default | edge |
| checkout_default | neither | `<root>/aoc-data`, not checked | test_the_default_data_dir_is_aoc_data_in_the_checkout, test_the_checkout_default_is_not_checked | edge |
| nothing_chosen | none and no checkout | raises `DataFolderNotFoundError`; nothing is created | test_with_nothing_chosen_the_error_is_lazy_and_creates_nothing, test_with_nothing_chosen_every_entry_point_stops_and_creates_nothing | error |
| foreign_variable | the variable names a foreign folder | refused and nothing changes | test_a_variable_naming_a_foreign_folder_is_refused_and_nothing_changes | error |
| raw_aocd_dir | `AOCD_DIR` is set | not a choice | test_a_raw_aocd_dir_does_not_count_as_a_choice | edge |
| default_not_repair | no argument | repair mode is off | test_the_default_choice_is_not_repair_mode | boundary |

## `configure_aocd(data_dir, create)`

Chooses the data folder, records an explicit one and redirects aocd to it.

Source: docstring of `configure_aocd`, `src/aoc_framework/users/paths.py:303-341`; `_same_folder` is folded in.

| case | given | expected | effects | tests | note |
| ---- | ----- | -------- | ------- | ----- | ---- |
| explicit | an explicit folder | returned, recorded, created, aocd redirected | environment set | test_configure_aocd_creates_the_directory_and_sets_the_environment, test_only_an_explicit_configuration_sets_the_record | happy |
| no_argument | no folder given | the record, then the variable | none | test_configure_without_an_argument_uses_the_record_then_the_variable | edge |
| no_create | `create` false | the folder is not made | none | test_configure_aocd_without_create_does_not_make_the_directory | edge |
| same_folder_again | the same folder twice (also by link) | harmless | none | test_an_explicit_folder_after_the_variable_was_used_is_allowed | edge |
| different_folder | a second different folder | refused as a different folder | none | test_a_second_different_explicit_folder_is_refused | error |
| refusal_first | a refused folder | the check runs before anything is written | none | test_the_refusal_is_checked_before_anything_is_written | error |
| nothing_chosen | no choice | raises `DataFolderNotFoundError` | none | test_with_nothing_chosen_every_entry_point_stops_and_creates_nothing | error |
| real_aocd | aocd really reads and writes | inside the configured folder | files in the folder | test_the_real_aocd_reads_and_writes_inside_the_configured_directory | edge |

## `_configure_if_chosen()`

Quietly points aocd at the folder that is already determined (import time); never raises.

Source: docstring of `_configure_if_chosen`, `src/aoc_framework/users/paths.py:354-365`.

| case | given | expected | tests | note |
| ---- | ----- | -------- | ----- | ---- |
| valid_choice | a valid choice | aocd is pointed at it; nothing is created | test_the_import_time_helper_points_aocd_at_a_valid_choice_and_creates_nothing | happy |
| nothing_chosen | no choice | nothing changes | test_the_import_time_helper_changes_nothing_when_nothing_is_chosen | edge |
| refused_variable | the variable is refused | it is ignored, nothing changes | test_the_import_time_helper_ignores_a_variable_that_the_check_refuses | error |

## `data_dir(repairing)`

Returns the runtime data folder and makes sure aocd points at it.

Source: docstring of `data_dir`, `src/aoc_framework/users/paths.py:368-390`.

| case | given | expected | tests | note |
| ---- | ----- | -------- | ----- | ---- |
| explicit_record | a folder was configured | that folder | test_data_dir_returns_the_explicit_record | happy |
| variable_each_call | the variable is set after import | it is followed on every call | test_data_dir_follows_a_variable_set_after_import_on_every_call | edge |
| raw_aocd_dir | `AOCD_DIR` is set | ignored | test_data_dir_ignores_a_raw_aocd_dir | edge |
| nothing_chosen | none | raises `DataFolderNotFoundError` | test_with_nothing_chosen_every_entry_point_stops_and_creates_nothing | error |
| refused_variable | the variable is refused | raises `DataFolderRejectedError` | test_a_variable_naming_a_foreign_folder_is_refused_and_nothing_changes | error |

## Shared helpers (private)

### `_reject`, `_absolute`, `_is_data_folder`, `_is_json_object`, `_check_folder`, `_chosen`

Checks of a chosen folder. Each refusal is a `DataFolderRejectedError` with the source, the value and a fixed reason; nothing is created or changed.

Source: `src/aoc_framework/users/paths.py:112-226`.

| case | given | expected | tests | note |
| ---- | ----- | -------- | ----- | ---- |
| relative_or_empty | an empty or relative value | refused as not absolute | test_a_relative_or_empty_argument_is_refused, test_a_relative_variable_is_refused_naming_the_variable | error |
| cannot_resolve | the value cannot be resolved | refused as not examinable | test_a_value_that_cannot_be_resolved_is_refused | error |
| inside_package | the folder is in the package | refused | test_a_folder_inside_the_package_is_refused | error |
| variable_padded | the variable holds the folder with spaces or tabs around it | the folder is used; the argument is never stripped (it is a `Path`) | test_a_variable_with_spaces_around_the_folder_is_stripped | edge |
| missing_folder | the folder does not exist | accepted; created owner-only when first needed | test_new_empty_and_framework_made_folders_are_accepted | edge |
| cannot_examine | the folder cannot be examined | refused | test_a_folder_that_cannot_be_examined_is_refused | error |
| not_a_directory | the path is a file | refused | test_a_file_instead_of_a_folder_is_refused | error |
| not_owned | the folder belongs to another user | refused | test_a_folder_of_another_user_is_refused | error |
| not_writable | the folder cannot be written | refused | test_a_folder_that_cannot_be_written_is_refused | error |
| cannot_list | the folder cannot be listed | refused | test_a_folder_that_cannot_be_listed_is_refused | error |
| foreign_content | a non-empty folder with no marker file | refused as not a data folder | test_a_non_empty_folder_that_is_not_a_data_folder_is_refused | error |
| marker_foreign_owner | a marker file owned by someone else | refused | test_a_marker_owned_by_someone_else_makes_the_folder_foreign | error |
| marker_symlink | a marker file that is a link | refused | test_a_marker_that_is_a_symlink_makes_the_folder_foreign | error |
| settings_not_object | `config.json` is not a JSON object | refused, unless chosen for repair | test_a_settings_file_that_is_not_a_json_object_makes_the_folder_foreign, test_a_damaged_settings_file_is_refused_unless_the_folder_is_chosen_for_repair | error |
| settings_object | `config.json` is a JSON object | accepted | test_a_settings_file_made_by_the_framework_marks_a_data_folder, test_a_folder_chosen_by_json_markers_survives_a_json_round_trip | happy |
| repair_mode | `repairing` is true | only the JSON check is skipped | test_repair_mode_keeps_every_other_check | edge |
| refusal_message | a foreign folder | the message points to the repair | test_the_rejection_of_a_foreign_folder_points_to_the_repair | edge |

### `_align_aocd` and `_point_aocd_at`

Point the imported aocd modules at the folder, changing only what differs; the token memo is reset only when a constant changed. `_point_aocd_at` also sets both environment variables and attaches the redaction filter.

Source: `src/aoc_framework/users/paths.py:229-255`.

| case | given | expected | tests | note |
| ---- | ----- | -------- | ----- | ---- |
| patches_all | several aocd modules imported | every copy of the constants is patched | test_configure_aocd_patches_every_imported_aocd_copy_of_the_constants | happy |
| config_only | only the config constant differs | it is corrected | test_a_difference_in_the_config_constant_alone_is_corrected | edge |
| memo_reset | a constant changed | aocd's account memo is reset | test_configure_aocd_resets_aocds_user_id_memo_when_the_folder_changes | edge |
| nothing_to_reset | aocd already points at the folder | the memo is kept | test_nothing_is_reset_when_aocd_already_points_at_the_folder | edge |
| not_imported | aocd is not imported yet | environment variables are set for a later import | test_configure_aocd_works_before_aocd_has_been_imported | edge |
| filter_once | repeated calls | the filter is attached once | test_configure_aocd_attaches_the_redaction_filter_once | edge |
| variable_changed | the variable changes | aocd is redirected again | test_a_changed_variable_redirects_aocd_again | edge |

### `_nearest_existing`, `_create_private`

Create the folder owner-only (or tighten an existing one) and verify it is a real directory owned by the user.

Source: `src/aoc_framework/users/paths.py:258-289`; `ensure_private_dir`, `ensure_private_tree` are dependencies (see `behavior/src/aoc_framework/private_files.md`, written with B019).

| case | given | expected | tests | note |
| ---- | ----- | -------- | ----- | ---- |
| creates | a missing folder | created owner-only | test_configure_aocd_creates_the_directory_and_sets_the_environment, test_ensure_private_dir_creates_an_owner_only_directory | happy |
| parents | missing parents | they are owner-only too | test_configure_aocd_makes_missing_parents_owner_only_too | edge |
| existing_loose | an existing looser folder | tightened | test_ensure_private_dir_tightens_a_looser_existing_directory | edge |
| dependency_ensure_private_dir_propagates | an existing folder that cannot be tightened | the error propagates; aocd is not redirected | test_a_folder_that_cannot_be_tightened_raises_and_redirects_nothing | error |
| dependency_ensure_private_tree_propagates | missing parents that cannot be made owner-only | the error propagates; the folder is not made and aocd is not redirected | test_parents_that_cannot_be_made_private_raise_and_leave_no_folder | error |
| leaf_symlink | the leaf turns out to be a link | refused with the reason "not a directory" followed by the error class in parentheses | test_configure_aocd_refuses_a_leaf_that_turns_out_to_be_a_symlink | error |
| foreign_owner | the new folder ends up owned by someone else | refused | test_a_new_folder_that_ends_up_owned_by_someone_else_is_refused | error |
