# `src/aoc_framework/private_files.py`

Owner-only folders and all-or-nothing file writes, shared by the user store and the page cache.

## `PRIVATE_DIR_MODE` `(constant)`

Source: `src/aoc_framework/private_files.py:31`.

| case | expected | tests | note |
| ---- | -------- | ----- | ---- |
| value | `0o700` for folders and `0o600` for files | test_the_modes_are_owner_only | boundary |

## `PRIVATE_FILE_MODE` `(constant)`

Source: `src/aoc_framework/private_files.py:32`.

| case | expected | tests | note |
| ---- | -------- | ----- | ---- |
| value | `0o700` for folders and `0o600` for files | test_the_modes_are_owner_only | boundary |

## `DEFAULT_ENCODING` `(constant)`

Source: `src/aoc_framework/private_files.py:33`.

| case | expected | tests | note |
| ---- | -------- | ----- | ---- |
| value | `utf-8` and `strict` | test_private_path_write_text_defaults_to_utf8 | boundary |

## `DEFAULT_ERRORS` `(constant)`

Source: `src/aoc_framework/private_files.py:34`.

| case | expected | tests | note |
| ---- | -------- | ----- | ---- |
| value | `utf-8` and `strict` | test_private_path_write_text_defaults_to_utf8 | boundary |

## `PLAIN_NEWLINES` `(constant)`

Source: `src/aoc_framework/private_files.py:35`.

| case | expected | tests | note |
| ---- | -------- | ----- | ---- |
| value | `None`, the empty string and `"\n"` leave newlines alone | test_private_path_write_text_applies_the_newline_rule | boundary |

## `ensure_private_dir(path)`

Creates a folder owner-only, or tightens it if it is looser; missing parents are created.

Source: docstring of `ensure_private_dir`, `src/aoc_framework/private_files.py:38-49`.

| case | given | expected | effects | tests | note |
| ---- | ----- | -------- | ------- | ----- | ---- |
| creates | a missing folder | the folder exists with mode `0700` and `path` is returned | folder created | test_ensure_private_dir_creates_an_owner_only_folder_and_returns_it | happy |
| tightens | an existing looser folder | its mode becomes `0700` | mode changed | test_ensure_private_dir_tightens_a_looser_folder | edge |

## `ensure_private_tree(root, path)`

Makes every folder from just below `root` down to `path` owner-only; `root` is not changed.

Source: docstring of `ensure_private_tree`, `src/aoc_framework/private_files.py:52-74`.

| case | given | expected | effects | tests | note |
| ---- | ----- | -------- | ------- | ----- | ---- |
| new_levels | a path several levels below `root` | each new level is owner-only; `path` is returned | folders created | test_every_new_level_below_the_root_is_owner_only | happy |
| looser_level | an existing looser level | it is tightened, `root` is left as it is | mode changed | test_an_existing_looser_level_is_tightened_but_the_root_is_left_alone | edge |
| root_itself | `path` equals `root` | accepted, nothing is changed | none | test_the_root_itself_is_accepted | boundary |
| outside_root | `path` is not inside `root` | raises `ValueError` with the message "`<path>` is not inside `<root>`" | nothing is created | test_a_path_outside_the_root_is_refused_and_nothing_is_created | error |

## `fsync_directory(path)`

Flushes a directory entry to disk so a rename survives a crash.

Source: docstring of `fsync_directory`, `src/aoc_framework/private_files.py:77-87`.

| case | given | expected | effects | tests | note |
| ---- | ----- | -------- | ------- | ----- | ---- |
| real_folder | an existing folder | returns after syncing it | none | test_fsync_directory_syncs_a_real_folder | happy |
| missing_folder | a missing folder | raises `FileNotFoundError` | none | test_fsync_directory_reports_a_missing_folder | error |

## `write_private_atomic(path, text, encoding, errors)`

Replaces a file all-or-nothing with owner-only permissions; the folder is created or tightened and synced after the rename.

Source: docstring of `write_private_atomic`, `src/aoc_framework/private_files.py:90-134`.

| case | given | expected | effects | tests | note |
| ---- | ----- | -------- | ------- | ----- | ---- |
| creates | a missing file | the file holds the text with mode `0600`; returns the number of characters | file created | test_write_private_atomic_creates_an_owner_only_file | happy |
| non_ascii | text with non-ASCII characters | it reads back unchanged | file written | test_write_private_atomic_round_trips_non_ascii_text | edge |
| replaces | an existing file | the file holds only the new text | file replaced | test_write_private_atomic_replaces_an_existing_file | happy |
| missing_parent | the folder does not exist | it is created owner-only | folder created | test_write_private_atomic_creates_a_missing_parent_owner_only | edge |
| empty_encoding | `encoding` or `errors` is the empty string | the defaults are used, as if omitted | file written | test_private_path_write_text_treats_an_empty_encoding_and_errors_as_omitted | boundary |
| encoding | `encoding` and `errors` given | they are used to encode the text | file written | test_write_private_atomic_honours_encoding_and_errors | edge |
| failed_rename | the rename fails | the old file is kept, no temporary file is left, the error is raised, the folder is not synced | none | test_a_failed_rename_keeps_the_old_file_and_leaves_no_temporary_file, test_the_folder_is_not_synced_when_the_rename_fails | error |
| failed_flush | the flush fails | the old file is kept and no temporary file is left | none | test_a_failed_flush_keeps_the_old_file_and_leaves_no_temporary_file | error |
| synced_once | a successful write | the folder is synced once, after the rename | folder synced | test_the_folder_is_synced_once_after_the_rename | edge |
| concurrent | several writers at once | the file is always one complete version | files replaced | test_concurrent_replacements_always_leave_one_complete_file | edge |

## `PrivatePath.write_text(data, encoding, errors, newline)`

A `Path` whose `write_text` is `write_private_atomic`; derived paths stay `PrivatePath`.

Source: docstring of `PrivatePath`, `src/aoc_framework/private_files.py:137-170`.

| case | given | expected | effects | tests | note |
| ---- | ----- | -------- | ------- | ----- | ---- |
| atomic_write | any text | an owner-only, all-or-nothing write; returns the number of characters | file written | test_private_path_write_text_is_an_atomic_owner_only_write | happy |
| failure_keeps_old | the write fails | the old file is kept | none | test_private_path_write_text_keeps_the_old_file_when_it_fails | error |
| default_encoding | no encoding or errors | UTF-8 and strict | file written | test_private_path_write_text_defaults_to_utf8 | boundary |
| encoding | `encoding` and `errors` given | they are used | file written | test_private_path_write_text_honours_encoding_and_errors | edge |
| newline | `newline` is `None`, empty or `"\n"` / any other value | the text is kept / each line feed is replaced by it | file written | test_private_path_write_text_applies_the_newline_rule | edge |
| path_behaviour | any use as a `Path` | it behaves like a path and `/`, `parent` and `with_name` give a `PrivatePath` | none | test_private_path_behaves_like_a_path_and_derived_paths_keep_the_type, test_a_path_derived_from_the_result_is_a_private_path_too | edge |

## `private_path(path)`

Returns a `PrivatePath` for the same location (a subclass of `Path` cannot take keyword arguments, so this is the keyword entry).

Source: docstring of `private_path`, `src/aoc_framework/private_files.py:173-186`.

| case | given | expected | effects | tests | note |
| ---- | ----- | -------- | ------- | ----- | ---- |
| same_location | a path | a `PrivatePath` for the same location | none | test_the_factory_returns_a_private_path_for_the_same_location | happy |
| writes_private | the result | its `write_text` is all-or-nothing and owner-only | file written | test_the_factory_result_writes_all_or_nothing_and_owner_only | edge |
