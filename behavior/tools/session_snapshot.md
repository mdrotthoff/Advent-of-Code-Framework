# `tools/session_snapshot.py`

Writes the shutdown snapshot of `docs/session-handoff.md`. It is run from the project root on the owner's words "shut down", never on the assistant's own initiative. The snapshot is built aside in `<UTC timestamp>.partial`, scanned in full for token-like text, and renamed to `<UTC timestamp>` only when it is clean; then `LATEST` is replaced. It uses the standard library only, calls only `git`, never changes the repository, and never reads `aoc-data/`, the glab configuration, `.env*` files or conversation transcripts. Exit status: 0 success (the snapshot path is printed), 1 a finding, an existing folder or an unreadable file (one line names the problem), 2 a bad argument.

## `SESSION_STATE` `(constant)`

Source: `tools/session_snapshot.py:40`.

| case | expected | tests | note |
| ---- | -------- | ----- | ---- |
| value | snapshots go to `local/session-state/<YYYYMMDDTHHMMSSZ>` | test_the_folder_names_come_from_the_parsed_timestamp | boundary |

## `STAMP_FORMAT` `(constant)`

Source: `tools/session_snapshot.py:41`.

| case | expected | tests | note |
| ---- | -------- | ----- | ---- |
| value | snapshots go to `local/session-state/<YYYYMMDDTHHMMSSZ>` | test_the_folder_names_come_from_the_parsed_timestamp | boundary |

## `MAX_BYTES` `(constant)`

Source: `tools/session_snapshot.py:42`.

| case | expected | tests | note |
| ---- | -------- | ----- | ---- |
| value | a file over 1 MiB is not copied | test_a_file_that_is_too_big_or_not_text_is_not_readable | boundary |

## `NOT_SUPPLIED` `(constant)`

Source: `tools/session_snapshot.py:43`.

| case | expected | tests | note |
| ---- | -------- | ----- | ---- |
| value | the four sections `decisions`, `todo`, `gitlab`, `plans`; a missing one reads `not supplied` | test_a_missing_or_empty_section_is_not_supplied | boundary |

## `SECTIONS` `(constant)`

Source: `tools/session_snapshot.py:44`.

| case | expected | tests | note |
| ---- | -------- | ----- | ---- |
| value | the four sections `decisions`, `todo`, `gitlab`, `plans`; a missing one reads `not supplied` | test_a_missing_or_empty_section_is_not_supplied | boundary |

## `COPY_SUFFIXES` `(constant)`

Source: `tools/session_snapshot.py:45`.

| case | expected | tests | note |
| ---- | -------- | ----- | ---- |
| value | only `.py`, `.md`, `.toml`, `.feature`, `.yml`, `.yaml`, `.txt` untracked files are copied | test_only_the_listed_suffixes_of_untracked_files_are_copied | boundary |

## `REFUSED_NAMES` `(constant)`

Source: `tools/session_snapshot.py:46-56`.

| case | expected | tests | note |
| ---- | -------- | ----- | ---- |
| value | files named like the account files, config, token map, token lock or credentials file are never read or copied | test_a_forbidden_path_is_refused | boundary |

## `DATA_FOLDER_VARIABLE` `(constant)`

Source: `tools/session_snapshot.py:57`.

| case | expected | tests | note |
| ---- | -------- | ----- | ---- |
| value | the variable `AOC_FRAMEWORK_DATA_DIR` names a folder that is never read | test_the_data_folder_variable_is_read_resolved | boundary |

## `PRIVATE_DIR_MODE` `(constant)`

Source: `tools/session_snapshot.py:58`.

| case | expected | tests | note |
| ---- | -------- | ----- | ---- |
| value | folders 0700, files 0600 | test_the_modes_are_owner_only | boundary |

## `PRIVATE_FILE_MODE` `(constant)`

Source: `tools/session_snapshot.py:59`.

| case | expected | tests | note |
| ---- | -------- | ----- | ---- |
| value | folders 0700, files 0600 | test_the_modes_are_owner_only | boundary |

## `GIT_TIMEOUT` `(constant)`

Source: `tools/session_snapshot.py:60`.

| case | expected | tests | note |
| ---- | -------- | ----- | ---- |
| value | a single git command may run 120 s, a streamed one 300 s | test_a_hanging_git_command_is_reported_as_timed_out | boundary |

## `STREAM_TIMEOUT` `(constant)`

Source: `tools/session_snapshot.py:61`.

| case | expected | tests | note |
| ---- | -------- | ----- | ---- |
| value | a single git command may run 120 s, a streamed one 300 s | test_a_hanging_git_command_is_reported_as_timed_out | boundary |

## `PATTERNS` `(constant)`

Source: `tools/session_snapshot.py:68-75`.

| case | expected | tests | note |
| ---- | -------- | ----- | ---- |
| value | the six scan patterns: session cookie, GitLab token, GitHub token, private key, URL credentials, long hex string | test_each_pattern_matches_its_case | boundary |

## `EXPIRING` `(constant)`

Source: `tools/session_snapshot.py:76-99`.

| case | expected | tests | note |
| ---- | -------- | ----- | ---- |
| value | the text of `expiring.md`: what expires and how to reload it, with no secret | test_a_run_writes_the_layout_of_the_handoff_document | boundary |

## `SnapshotError`

A problem that stops the snapshot (exit status 1); its text names the problem and never the matching text.

Source: `tools/session_snapshot.py:102-103`.

| case | given | expected | tests | note |
| ---- | ----- | -------- | ----- | ---- |
| stops | any refusal | one line `session_snapshot: …`, status 1 | test_an_existing_snapshot_folder_is_not_overwritten | error |

## `scan_text(text)` and `scan_folder(folder)`

`scan_text` returns the names of the patterns that match, in a fixed order. `scan_folder` scans every file under a folder and returns `(relative file, pattern name)` for each finding, never the text. A 64-character hash written `hash = "sha256:<hex>"` (as in `uv.lock`) is exempt; a secret behind a bare `sha256:` prefix still matches.

Source: docstrings of both, `tools/session_snapshot.py:109-131`.

| case | given | expected | tests | note |
| ---- | ----- | -------- | ----- | ---- |
| each_pattern | a case for each pattern | its name | test_each_pattern_matches_its_case | happy |
| not_a_token | text that is not a token | no match | test_text_that_is_not_a_token_does_not_match | edge |
| lock_hash | a bare hash and a lock-file entry | the bare hash matches, the entry does not | test_a_bare_hash_matches_while_a_lock_file_entry_does_not | edge |
| bare_prefix | a secret behind a bare `sha256:` | still found | test_a_bare_sha256_prefix_no_longer_hides_a_secret | edge |
| order | several patterns | reported in the fixed order | test_every_pattern_is_reported_in_its_fixed_order, test_several_patterns_are_reported_in_order | edge |
| folder_findings | a folder with a token | the file and pattern, not the text | test_scanning_a_folder_names_the_file_and_the_pattern_not_the_text | happy |
| clean_folder | a clean folder | no finding | test_scanning_a_clean_folder_finds_nothing | happy |

## `parse_now(text)` and `folder_names(now)`

`parse_now` parses an ISO timestamp as UTC (an offset is converted, a time without a zone is taken as UTC); a bad text raises `argparse.ArgumentTypeError`. `folder_names` returns the final folder name and its `.partial` sibling.

Source: `tools/session_snapshot.py:137-162`.

| case | given | expected | tests | note |
| ---- | ----- | -------- | ----- | ---- |
| names | a parsed timestamp | `<stamp>` and `<stamp>.partial` | test_the_folder_names_come_from_the_parsed_timestamp | happy |
| offset | a timestamp with an offset | converted to UTC | test_a_timestamp_with_an_offset_is_converted_to_utc | edge |
| no_zone | a timestamp without a zone | taken as UTC | test_a_timestamp_without_a_zone_is_taken_as_utc | edge |
| bad | a text that is not a timestamp | argument error | test_a_bad_timestamp_is_an_argument_error | error |

## `parse_notes(text)` and `plan_paths(body)`

`parse_notes` splits the notes (`## decisions`, `## todo`, `## gitlab`, `## plans`, case-insensitive, other sections ignored); a missing or empty section is `not supplied`. `plan_paths` lists the plan file paths in the plans section, one per line, ignoring bullets and backticks.

Source: docstrings of both, `tools/session_snapshot.py:165-201`.

| case | given | expected | tests | note |
| ---- | ----- | -------- | ----- | ---- |
| four_sections | notes with all sections | each section's text | test_the_notes_are_split_into_their_four_sections | happy |
| missing_section | a missing or empty section | `not supplied` | test_a_missing_or_empty_section_is_not_supplied | edge |
| no_notes | no notes at all | four `not supplied` | test_no_notes_at_all_gives_four_not_supplied | boundary |
| unknown_sections | an unknown section, mixed case names | ignored, case-insensitive | test_unknown_sections_are_ignored_and_names_are_case_insensitive | edge |
| plan_lines | a plans body | one path per line | test_the_plan_paths_are_listed_one_per_line | happy |

## `configured_data_dir()` and `refusal(path, data_dir)`

`configured_data_dir` returns the data folder named by the environment variable, resolved, or `None`. `refusal` tells why a path must never be read or written, or `None`: it is inside an `aoc-data` folder, the glab configuration folder, an `.env` file or folder, a transcript (`.jsonl`), a refused name, or the configured data folder; symlinks are resolved first.

Source: docstrings of both, `tools/session_snapshot.py:207-238`.

| case | given | expected | tests | note |
| ---- | ----- | -------- | ----- | ---- |
| forbidden | a forbidden path | the reason | test_a_forbidden_path_is_refused | error |
| ordinary | an ordinary path | `None` | test_an_ordinary_path_is_accepted | happy |
| data_folder | a path under the data folder | refused | test_a_path_under_the_configured_data_folder_is_refused | error |
| variable_resolved | the variable set | read resolved | test_the_data_folder_variable_is_read_resolved | happy |
| no_variable | the variable unset or blank | `None` | test_the_data_folder_variable_is_read_resolved | edge |

## `readable_file(path, label)`, `copyable_suffix(name)`, `memory_folder(claude_dir, repo)`

`readable_file` tells why a file cannot be copied without following a symlink: does not exist, is a symlink, is not a regular file, is over 1 MiB, is not UTF-8 text; or `None`; a file that cannot be opened raises `SnapshotError` naming the file. `copyable_suffix` tells whether an untracked file's suffix is listed. `memory_folder` is the project memory folder: the repository path with dashes under `projects/` in the Claude folder.

Source: docstrings of the three functions, `tools/session_snapshot.py:241-284`.

| case | given | expected | tests | note |
| ---- | ----- | -------- | ----- | ---- |
| symlink | a symlink | refused even when its target is fine | test_a_symlink_is_refused_even_when_its_target_is_fine | error |
| too_big_or_not_text | a file over 1 MiB or not UTF-8 | refused | test_a_file_that_is_too_big_or_not_text_is_not_readable | error |
| unreadable | a file that cannot be opened | `SnapshotError` naming the file | test_an_unreadable_input_stops_the_run_naming_the_file | error |
| suffixes | an untracked file | copied only for the listed suffixes | test_only_the_listed_suffixes_of_untracked_files_are_copied | happy |
| memory_path | a repository path | its dashed name under the Claude folder | test_the_memory_folder_is_the_repository_path_with_dashes | happy |
| missing_file | a file that does not exist | "does not exist" | test_a_file_that_is_too_big_or_not_text_is_not_readable | edge |
| not_regular | a directory or other special file | "is not a regular file" | test_a_file_that_is_too_big_or_not_text_is_not_readable | edge |

## `make_private_dir(path)`, `write_private(path, text)`, `replace_latest(out_root, name)`

`make_private_dir` creates the folder and its missing parents owner-only (0700) whatever the umask. `write_private` creates a file owner-only (0600) and never overwrites one (it fails if the file exists or is a symlink). `replace_latest` points `LATEST` at a name by an atomic replace through a temporary file.

Source: docstrings of the three functions, `tools/session_snapshot.py:290-318`.

| case | given | expected | tests | note |
| ---- | ----- | -------- | ----- | ---- |
| owner_only | new files and folders | owner-only | test_files_and_folders_are_created_owner_only | happy |
| no_overwrite | an existing file | never overwritten | test_a_private_file_is_never_overwritten | error |
| latest | a new snapshot name | `LATEST` is replaced atomically | test_the_latest_marker_is_replaced_atomically | happy |

## `git_environment(isolate_config=False)`, `git_command(repo)`

`git_environment` returns a copy of the environment without any `GIT_*` variable; with `isolate_config` it also sets `GIT_CONFIG_NOSYSTEM`. `git_command` returns the fixed start of every git command: `git -C <repo> -c core.fsmonitor=false --no-pager`.

Source: docstrings of both, `tools/session_snapshot.py:324-344`.

| case | given | expected | tests | note |
| ---- | ----- | -------- | ----- | ---- |
| scrubbed | an environment with `GIT_*` variables | they are dropped, the rest kept | test_the_environment_drops_every_git_variable_and_keeps_the_rest | happy |
| isolated | `isolate_config=True` | adds only the no-system variable | test_isolating_the_configuration_adds_only_the_no_system_variable | edge |
| base_command | a repository | names it and pins the pager | test_the_base_command_names_the_repository_and_pins_the_pager | happy |

## `stream_git(repo, args, isolate_config=False)`

A context manager that runs git and yields its standard output line by line as bytes, never held whole in memory; standard error is discarded (never a pipe, so it cannot fill and block). A non-zero exit raises `SnapshotError` when the block ends; leaving early or with an error terminates and reaps the child. A command that runs longer than `STREAM_TIMEOUT` is killed by a timer, its stream ends, and the block ends with `SnapshotError` "timed out"; the timer is cancelled and joined when the block ends.

Source: docstring of `stream_git`, `tools/session_snapshot.py:347-406`.

| case | given | expected | tests | note |
| ---- | ----- | -------- | ----- | ---- |
| lines | a command with output | lines in order with their newlines | test_lines_arrive_in_order_with_their_newlines | happy |
| command | any call | the base command then the arguments | test_the_child_gets_the_base_command_then_the_arguments | happy |
| environment | any call | no git variables unless isolating | test_the_child_environment_has_no_git_variables_unless_isolating | edge |
| big_stderr | a large standard error | does not block the stream | test_a_large_standard_error_does_not_block_the_stream | edge |
| failing | a failing command | `SnapshotError` when the block ends | test_a_failing_command_raises_when_the_context_ends | error |
| early_exit | leaving the block early | the child is terminated and reaped | test_leaving_the_context_early_terminates_and_reaps_the_child | edge |
| hanging | a command that outlives `STREAM_TIMEOUT` | killed; `SnapshotError` "timed out" when the block ends | test_a_hanging_git_stream_is_killed_and_reported_as_timed_out | error |
| timer_cleanup | a command that finishes in time | the timer thread has ended when the block ends | test_a_finished_git_stream_leaves_no_timer_thread_alive | edge |

## `run_git(repo, args, check=True)`, `git_text(repo, args)`, `diff(repo, staged)`, `split_names(raw)`

`run_git` runs git with fixed arguments and no `GIT_*` variables and returns the output; a failure raises `SnapshotError` ("git <command> failed") when `check` is true, else gives `None`; a command that runs longer than `GIT_TIMEOUT` raises `SnapshotError` ("timed out") whatever `check` is. `git_text` returns the output as text with undecodable bytes replaced. `diff` returns the staged or unstaged patch without the data folder and `.env*` files. `split_names` splits NUL-separated output into names.

Source: docstrings of the four functions, `tools/session_snapshot.py:409-459`.

| case | given | expected | tests | note |
| ---- | ----- | -------- | ----- | ---- |
| fixed_arguments | any call | fixed arguments and a scrubbed environment | test_git_runs_with_fixed_arguments_and_a_scrubbed_environment | happy |
| failing_required | a failing command | `SnapshotError` | test_a_failing_git_command_is_a_snapshot_error | error |
| failing_optional | a failing command with `check=False` | `None` | test_a_failing_optional_git_command_gives_none | edge |
| hanging | a command that outlives `GIT_TIMEOUT`, checked or not | `SnapshotError` "timed out" | test_a_hanging_git_command_is_reported_as_timed_out | error |
| diff_excludes | any diff | the data folder and env files are excluded | test_every_diff_excludes_the_data_folder_and_env_files | boundary |
| nul_split | NUL-separated names | split into names | test_names_from_git_are_split_on_nul | happy |
| env_not_in_patch | a tracked env file | not in the patch | test_a_tracked_env_file_is_not_in_the_patch | boundary |

## `default_repo()` and `parse_arguments(argv)`

`default_repo` is the repository root found from this file's own path. Options: `--notes`, `--repo` (default the repository), `--out-root` (default `<repo>/local/session-state`), `--claude-dir` (default `~/.claude`), `--now` (an ISO timestamp, for tests). A bad argument exits with status 2.

Source: `tools/session_snapshot.py:465-488`.

| case | given | expected | tests | note |
| ---- | ----- | -------- | ----- | ---- |
| defaults | no options | the script's repository and the home Claude folder | test_the_defaults_come_from_the_script_and_the_home_folder | happy |
| unknown | an unknown argument | exit status 2 | test_an_unknown_argument_exits_with_two | error |

## `copy_text_file(source, target)`

Copies one small text file, already checked by the caller, into the partial folder: the target's folder is made owner-only, then the text is written owner-only. Used by `copy_plans` and `copy_memory`.

Source: `tools/session_snapshot.py:539-542`.

| case | given | expected | tests | note |
| ---- | ----- | -------- | ----- | ---- |
| copied_owner_only | a readable text file and a new target folder | the target holds the text, the file is `0600` and its folder `0700` | test_a_copied_text_file_lands_owner_only_in_a_new_folder | happy |
| dependency_make_private_dir_propagates | the target's folder cannot be made | the `OSError` reaches the caller and no file is written | test_a_copy_whose_folder_cannot_be_made_raises_and_writes_no_file | error |
| dependency_write_private_propagates | the target already exists | the `FileExistsError` reaches the caller and the old file is kept | test_a_copy_onto_an_existing_file_raises_and_keeps_that_file | error |

## `check_inputs`, `read_notes`, `copy_plans`, `copy_memory`

Before anything is copied, `check_inputs` refuses any given path that must never be read or written (`--repo`, `--out-root`, `--claude-dir`, `--notes`); `read_notes` refuses an unusable notes file or one that holds token-like text (named by pattern) before any copy; `copy_plans` copies the plan files listed in the notes, each of which must be below the Claude plans folder and readable; `copy_memory` copies the project's memory `*.md` files, none may be refused or unreadable. Every refusal is a `SnapshotError` naming the file.

Source: docstrings of the four functions, `tools/session_snapshot.py:494-593`.

| case | given | expected | tests | note |
| ---- | ----- | -------- | ----- | ---- |
| refused_folder | a refused input folder | the run stops | test_a_refused_input_folder_stops_the_run | error |
| token_in_notes | a token in the notes | stops before any copy | test_a_token_in_the_notes_stops_the_run_before_any_copy | error |
| unusable_notes | a notes file that cannot be used | stops | test_a_notes_file_that_cannot_be_used_stops_the_run | error |
| plan_outside | a plan outside the plans folder | refused | test_a_plan_outside_the_plans_folder_is_refused | error |
| plan_credentials | a credentials file listed as a plan | refused | test_a_credentials_file_listed_as_a_plan_is_refused | error |
| token_in_plan | a token in a plan file | stops | test_a_token_in_a_plan_file_stops_the_run | error |
| memory_unreadable | a memory file that cannot be read | stops | test_a_memory_file_that_cannot_be_read_stops_the_run | error |
| memory_refused | a memory file that must not be copied | stops | test_a_memory_file_that_must_not_be_copied_stops_the_run | error |
| no_notes_or_memory | no notes and no memory | a snapshot is still written | test_a_run_without_notes_or_memory_still_writes_a_snapshot | edge |
| fake_folders | fake data and glab folders | neither read nor copied | test_the_fake_data_and_glab_folders_are_neither_read_nor_copied | boundary |
| plain_copy | a plain readable plan file | copied under `plan/` | test_a_run_writes_the_layout_of_the_handoff_document | happy |

## `write_git_state` and `copy_untracked`

`write_git_state` writes `git/branch.txt` (branch, HEAD, upstream or none), `status.txt`, `stash.txt`, `unpushed.txt` (or `none`), `staged.patch` and `unstaged.patch`. `copy_untracked` writes `untracked.txt` and copies the small, safe untracked text files: an earlier snapshot below the output root is never copied, a symlink is not followed, and an unsuitable file (suffix, refused name, size or encoding) is listed as skipped with its reason.

Source: docstrings of both, `tools/session_snapshot.py:596-663`.

| case | given | expected | tests | note |
| ---- | ----- | -------- | ----- | ---- |
| patches_and_untracked | tracked changes and untracked files | patches and copies are captured | test_the_patches_and_untracked_files_are_captured | happy |
| lock_diff | a diff of the lock file | does not stop the run | test_a_lock_file_diff_does_not_stop_the_run | edge |
| bare_hash_secret | a bare `sha256:` secret in a diff | stops the run | test_a_bare_sha256_secret_in_a_diff_stops_the_run | error |
| token_in_untracked | a token in a copied untracked file | stops the run | test_a_token_in_a_copied_untracked_file_stops_the_run | error |
| symlinked | a symlinked untracked file | not followed | test_a_symlinked_untracked_file_is_not_followed | edge |
| out_root_inside | the output root inside the repository | not copied again | test_the_out_root_inside_the_repository_is_not_copied_again | edge |
| refused_name | an untracked file with a refused name | listed, not copied | test_an_untracked_file_with_a_refused_name_is_listed_but_not_copied | edge |
| decoy_index | a decoy index-file variable | not used or touched | test_a_decoy_index_file_variable_is_not_used_or_touched | boundary |

## `restore_text`, `build`

`restore_text` returns `RESTORE.md`: the git state when written, the steps for a fresh session, what was not copied and the transcript path by name only; it adds "No plan files were listed in the notes." when none were. `build` writes every file of the snapshot into the new partial folder: `plan/`, `memory/`, `git/`, `decisions.md`, `todo.md`, `gitlab.md`, `expiring.md` (dated) and `RESTORE.md`.

Source: docstrings of both, `tools/session_snapshot.py:666-720`.

| case | given | expected | tests | note |
| ---- | ----- | -------- | ----- | ---- |
| layout | a run | the layout of the handoff document | test_a_run_writes_the_layout_of_the_handoff_document | happy |
| owner_only | a run | folders and files owner-only | test_the_modes_are_owner_only | boundary |
| no_plans_line | no plan files listed | `RESTORE.md` says so | test_a_run_without_notes_or_memory_still_writes_a_snapshot | edge |

## `publish(partial, final)` and `snapshot(arguments)`

`publish` scans the finished partial folder and renames it to the final name when it is clean; token-like text raises `SnapshotError` naming the file and pattern (never the text) and no snapshot is kept; a final folder that appeared meanwhile is never overwritten. `snapshot` checks the inputs, reads the notes, refuses an existing final folder or a stale partial folder (left alone), builds, publishes and then replaces `LATEST`; on any failure the partial folder is removed.

Source: docstrings of both, `tools/session_snapshot.py:723-772`.

| case | given | expected | effects | tests | note |
| ---- | ----- | -------- | ------- | ----- | ---- |
| existing_final | a final folder that exists | refused, nothing changed | none | test_an_existing_snapshot_folder_is_not_overwritten | error |
| stale_partial | a stale partial folder | refused and left alone | none | test_a_stale_partial_folder_is_refused_and_left_alone | error |
| appears_late | a final folder that appears before the rename | not overwritten | partial removed | test_a_folder_that_appears_before_the_rename_is_not_overwritten | error |
| repo_unchanged | any run | the repository is unchanged | none | test_the_repository_is_unchanged_by_a_run | boundary |
| success | a clean run | the folder is renamed and `LATEST` points at it | folder created | test_a_run_writes_the_layout_of_the_handoff_document | happy |

## `main(argv=None)`

Runs the script and returns the exit status: a `SnapshotError` prints `session_snapshot: …` and gives 1; a bad argument gives 2; success prints the snapshot folder and gives 0. Run as a program it reports its exit status.

Source: docstring of `main`, `tools/session_snapshot.py:775-787`.

| case | given | expected | tests | note |
| ---- | ----- | -------- | ----- | ---- |
| as_program | run as a program | reports its exit status | test_the_script_runs_as_a_program_and_reports_its_exit_status | happy |
| as_script | run in this process as a script | exits with the status | test_the_module_runs_as_a_script_in_this_process | happy |
| bad_argument | an unknown argument | status 2 | test_an_unknown_argument_exits_with_two | error |
