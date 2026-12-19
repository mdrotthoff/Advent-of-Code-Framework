# `tools/release.py`

Bumps the package version and adds the change-log entry in one step. It is run from the project root, in the close-out merge request of a feature, never on the assistant's own initiative. Each feature is one MINOR release (`minor` is the default, `patch` is for a fix-only release, `major` must be named). Without `--apply` it is a dry run: it prints the plan and the new entry and writes nothing. With `--apply` it writes four files all or nothing: `src/aoc_framework/_about.py` (`VERSION`, the one source of the version), `pyproject.toml` (`[project].version`), `CHANGELOG.md` (a new `## [X.Y.Z] - YYYY-MM-DD` entry above the newest) and `uv.lock` (the project's own `version` line, then `uv lock --check --offline`). Each write is atomic and a failing step restores every file already written. It only reads git state; it never commits, tags, pushes or switches branches. It refuses on `main` or a detached head, with uncommitted changes to tracked files, when the three versions disagree (guard V1), when the change log's newest entry is not the current version (guard V2), and when the date is not an ISO date or is before the newest entry. Exit status: 0 success, 1 a refusal or a failure (one line names the problem), 2 a bad argument.

## `ABOUT` `(constant)`

Source: `tools/release.py:51`.

| case | expected | tests | note |
| ---- | -------- | ----- | ---- |
| value | one of the four files a bump edits | test_apply_edits_exactly_the_four_files | boundary |

## `PROJECT_FILE` `(constant)`

Source: `tools/release.py:52`.

| case | expected | tests | note |
| ---- | -------- | ----- | ---- |
| value | one of the four files a bump edits | test_apply_edits_exactly_the_four_files | boundary |

## `LOCK_FILE` `(constant)`

Source: `tools/release.py:53`.

| case | expected | tests | note |
| ---- | -------- | ----- | ---- |
| value | one of the four files a bump edits | test_apply_edits_exactly_the_four_files | boundary |

## `CHANGELOG` `(constant)`

Source: `tools/release.py:54`.

| case | expected | tests | note |
| ---- | -------- | ----- | ---- |
| value | one of the four files a bump edits | test_apply_edits_exactly_the_four_files | boundary |

## `ABOUT_LINE` `(constant)`

Source: `tools/release.py:61`.

| case | expected | tests | note |
| ---- | -------- | ----- | ---- |
| value | matches the line `VERSION = "<x>"` of the about module | test_the_version_is_read_from_the_about_module, test_only_the_version_line_of_the_about_module_changes | boundary |

## `PROJECT_LINE` `(constant)`

Source: `tools/release.py:62`.

| case | expected | tests | note |
| ---- | -------- | ----- | ---- |
| value | matches the line `version = "<x>"` of the project table | test_only_the_project_table_version_changes | boundary |

## `LOCK_NAME_LINE` `(constant)`

Source: `tools/release.py:63`.

| case | expected | tests | note |
| ---- | -------- | ----- | ---- |
| value | matches the line `name = "<x>"` of a lock-file entry | test_only_the_project_entry_of_the_lock_file_changes | boundary |

## `BUMPS` `(constant)`

Source: `tools/release.py:55`.

| case | expected | tests | note |
| ---- | -------- | ----- | ---- |
| value | `major`, `minor`, `patch` | test_each_bump_kind_is_applied | boundary |

## `LOCK_TIMEOUT` `(constant)`

Source: `tools/release.py:56`.

| case | expected | tests | note |
| ---- | -------- | ----- | ---- |
| value | `120.0` seconds: a `uv lock --check` still running after that is given up and reported as timed out | test_a_hanging_lock_check_is_reported_as_timed_out | boundary |

## `HEADINGS` `(constant)`

Source: `tools/release.py:57`.

| case | expected | tests | note |
| ---- | -------- | ----- | ---- |
| value | the Keep a Changelog headings `Added`, `Changed`, `Deprecated`, `Removed`, `Fixed`, `Security` | test_a_summary_that_breaks_the_layout_is_refused | boundary |

## `VERSION_TEXT` `(constant)`

Source: `tools/release.py:58`.

| case | expected | tests | note |
| ---- | -------- | ----- | ---- |
| value | a version is three numbers without leading zeros | test_a_malformed_entry_heading_is_refused | boundary |

## `DATE_TEXT` `(constant)`

Source: `tools/release.py:59`.

| case | expected | tests | note |
| ---- | -------- | ----- | ---- |
| value | a date is `YYYY-MM-DD` | test_a_malformed_entry_heading_is_refused | boundary |

## `ENTRY_HEADING` `(constant)`

Source: `tools/release.py:60`.

| case | expected | tests | note |
| ---- | -------- | ----- | ---- |
| value | an entry heading is `## [X.Y.Z] - date` | test_a_malformed_entry_heading_is_refused | boundary |

## `ReleaseError`

A problem that stops the release (exit status 1); its text names the problem.

Source: `tools/release.py:66-67`.

| case | given | expected | tests | note |
| ---- | ----- | -------- | ----- | ---- |
| refusal | any refusal | one line `release: …`, status 1, nothing written | test_a_release_on_main_is_refused | error |

## `Release`

What one run would do: `old`, `new`, `bump`, `date`, `entry` and the new text of each file; a frozen value.

Source: docstring of `Release`, `tools/release.py:70-79`.

| case | given | expected | tests | note |
| ---- | ----- | -------- | ----- | ---- |
| plan | a prepared run | the old and new version, the entry and the files | test_a_dry_run_reports_the_plan_and_writes_nothing | happy |

## `next_version(current, bump)`

The version after `current`: the numbers below the bumped one are reset to zero; a current version that is not three numbers or an unknown bump raises `ReleaseError`.

Source: docstring of `next_version`, `tools/release.py:85-110`.

| case | given | expected | tests | note |
| ---- | ----- | -------- | ----- | ---- |
| each_kind | major, minor, patch | the next version with lower numbers reset | test_each_bump_kind_resets_the_lower_numbers | happy |
| bad_current | a version that is not three numbers | `ReleaseError` | test_a_current_version_that_is_not_three_numbers_is_refused | error |
| bad_kind | an unknown bump | `ReleaseError` | test_an_unknown_bump_kind_is_refused | error |

## `today()` and `check_date(date, previous)`

`today` is the UTC date as `YYYY-MM-DD`. `check_date` refuses a date that is not an ISO date (also a well-formed but impossible one) or is before `previous`; the same date is accepted.

Source: `tools/release.py:113-135`.

| case | given | expected | tests | note |
| ---- | ----- | -------- | ----- | ---- |
| default_date | no `--date` | today in UTC | test_the_default_date_is_today_in_utc | happy |
| on_or_after | a date on or after the previous entry | accepted | test_a_date_on_or_after_the_previous_entry_is_accepted | happy |
| before | a date before the previous entry | `ReleaseError` | test_a_date_before_the_previous_entry_is_refused | error |
| not_iso | text that is not an ISO date | `ReleaseError` | test_a_date_that_is_not_an_iso_date_is_refused | error |

## `read_summary(text)`

Checks the summary's layout and returns it without outer blank lines: one or more `### <heading>` lines (a Keep a Changelog heading), each followed by `- ` bullets that may continue on indented lines. An empty summary, a layout break (unknown heading, a heading without a bullet, a bullet before any heading, an empty bullet, any other heading level, a plain line) or token-like text raises `ReleaseError`; token-like text is named by pattern only, never shown. The helpers `_line_problem` and `_require_bullet` belong to this behavior.

Source: docstring of `read_summary`, `tools/release.py:141-178`.

| case | given | expected | tests | note |
| ---- | ----- | -------- | ----- | ---- |
| good | a good summary | returned without outer blank lines | test_a_good_summary_is_accepted_and_returned_without_outer_blank_lines | happy |
| continued_bullet | a bullet continued on an indented line | accepted | test_a_bullet_may_continue_on_an_indented_line | edge |
| broken_layout | a layout break | `ReleaseError` naming the line | test_a_summary_that_breaks_the_layout_is_refused | error |
| token_like | token-like text | refused, the pattern named, the text never shown | test_a_summary_with_token_like_text_is_refused_naming_the_pattern_only | error |
| invalid_run | an invalid summary in a run | refused | test_an_invalid_summary_is_refused | error |

## `render_entry(version, date, body)`, `insert_entry(changelog, entry)`, `entries(changelog)`

`render_entry` returns `## [version] - date`, a blank line and the body. `insert_entry` puts the entry above the newest entry with one blank line between (or at the end when there is none). `entries` returns `(version, date)` of every entry, newest first; a `## ` line that is not `## [X.Y.Z] - YYYY-MM-DD` raises `ReleaseError`.

Source: `tools/release.py:204-232`.

| case | given | expected | tests | note |
| ---- | ----- | -------- | ----- | ---- |
| rendered | a version, date and body | the dated heading, a blank line and the body | test_the_entry_has_a_dated_heading_a_blank_line_and_the_body | happy |
| above_newest | a change log with entries | the entry above the newest, one blank line between | test_the_entry_goes_above_the_newest_entry_with_one_blank_line_between | happy |
| no_entry_yet | a change log without entries | the entry is appended | test_the_entry_is_appended_when_the_log_has_no_entry_yet | edge |
| read_order | several entries | newest first | test_the_entries_are_read_newest_first | happy |
| malformed | a malformed heading | `ReleaseError` | test_a_malformed_entry_heading_is_refused | error |

## `about_version(text)` and `set_about_version(text, new)`

Read `VERSION` from the text of `_about.py`; set it, changing only that line. A text without the line raises `ReleaseError`.

Source: `tools/release.py:238-254`.

| case | given | expected | tests | note |
| ---- | ----- | -------- | ----- | ---- |
| read | `_about.py` text | its version | test_the_version_is_read_from_the_about_module | happy |
| missing | no `VERSION` line | `ReleaseError` | test_an_about_module_without_a_version_is_refused | error |
| set | a new version | only the version line changes | test_only_the_version_line_of_the_about_module_changes | happy |

## `project_version(text)`, `project_name(text)`, `set_project_version(text, new)`

Read `[project].version` and `[project].name` from the project file; set the version changing only the `[project]` table (a `version` line in another table stays, line endings are kept). Text that is not readable or lacks the key raises `ReleaseError`.

Source: `tools/release.py:257-303`.

| case | given | expected | tests | note |
| ---- | ----- | -------- | ----- | ---- |
| read_version | a project file | its version | test_the_project_version_is_read_from_the_project_table | happy |
| read_name | a project file | its name | test_the_project_name_is_read_from_the_project_table | happy |
| unreadable | no readable version or name | `ReleaseError` | test_a_project_file_without_a_readable_version_or_name_is_refused | error |
| set_only_project | a new version | only the `[project]` version changes | test_only_the_project_table_version_changes | happy |
| set_missing | no `[project]` version line | `ReleaseError` | test_a_project_file_without_a_project_version_is_refused | error |

## `lock_version(text, name)`

Returns the version of the package in the text of `uv.lock`, found by normalised name; `"not found"` when the lock has no such package or no packages; text that is not TOML raises `ReleaseError`.

Source: docstring of `lock_version`, `tools/release.py:306-321`.

| case | given | expected | tests | note |
| ---- | ----- | -------- | ----- | ---- |
| found | the package under another spelling | its version | test_the_lock_version_is_found_by_normalised_name | happy |
| no_packages | a lock without packages | a note "not found" | test_a_lock_file_without_packages_gives_a_note | edge |
| not_toml | invalid TOML | `ReleaseError` | test_a_lock_file_that_is_not_toml_is_refused | error |

## `set_lock_version(text, name, new)`

Returns the lock text with the `version` line of the entry for `name` (compared by normalised name) set to `new`; no other line changes, because a release changes the project's own version and no dependency, so the lock needs no new resolution. Text that is not TOML, no entry for the name, two entries, or an entry whose `version` line does not follow its `name` line raise `ReleaseError` naming `uv.lock`.

Source: docstring of `set_lock_version`, `tools/release.py:329-364`.

| case | given | expected | tests | note |
| ---- | ----- | -------- | ----- | ---- |
| project_entry | a lock with another package at the same version | only the project's `version` line changes | test_only_the_project_entry_of_the_lock_file_changes | happy |
| spellings | the name as `Demo_Framework` or `demo.framework` | the same entry is found | test_only_the_project_entry_of_the_lock_file_changes | edge |
| no_entry | no entry for the name | `ReleaseError` | test_a_lock_file_without_one_project_entry_is_refused | error |
| two_entries | two entries for the name | `ReleaseError` | test_a_lock_file_without_one_project_entry_is_refused | error |
| no_version | an entry without a `version` line | `ReleaseError` | test_a_lock_file_without_one_project_entry_is_refused | error |
| not_toml | invalid TOML | `ReleaseError` | test_a_lock_file_without_one_project_entry_is_refused | error |
| one_line | an applied release | exactly one line of `uv.lock` differs | test_apply_changes_one_line_of_the_lock_file_and_never_resolves | happy |

## `check_versions(about, project, lock, top)`

Guards V1 and V2: the three versions must be equal, and the change log's newest entry must be that version; otherwise `ReleaseError` naming the values (V1) or the entry (V2).

Source: docstring of `check_versions`, `tools/release.py:367-386`.

| case | given | expected | tests | note |
| ---- | ----- | -------- | ----- | ---- |
| all_agree | equal versions and a matching top entry | passes | test_matching_versions_and_change_log_pass_the_check | happy |
| versions_differ | different versions | `ReleaseError` with all three values | test_differing_versions_are_refused_with_all_three_values | error |
| top_not_version | a newest entry that is not the version | `ReleaseError` | test_a_change_log_whose_newest_entry_is_not_the_version_is_refused | error |
| no_entries | a change log without entries | `ReleaseError` | test_a_change_log_without_entries_is_refused | error |

## `read_file(repo, name)`, `write_atomic(path, text)`

`read_file` returns a file's text, or raises `ReleaseError` naming the file. `write_atomic` writes through a temporary file and keeps the file's mode; a failure leaves the file and no temporary file.

Source: docstrings of both, `tools/release.py:392-413`.

| case | given | expected | tests | note |
| ---- | ----- | -------- | ----- | ---- |
| missing_file | a file that is missing | `ReleaseError` | test_a_missing_project_file_is_refused | error |
| atomic_write | a write | the text replaced, the mode kept | test_an_atomic_write_replaces_the_text_and_keeps_the_mode | happy |
| failed_write | a write that fails | the file and no temporary file are left | test_a_failed_atomic_write_leaves_the_file_and_no_temporary_file | error |
| modes | a whole run | the edited files keep their modes | test_the_modes_of_the_edited_files_do_not_change | edge |

## `check_lock(repo)`

Confirms with `uv lock --check --offline` that `uv.lock` matches the project file; the check needs no package metadata, so it works without a network. A missing `uv`, a failing check (with its last output line) or a check that runs longer than `LOCK_TIMEOUT` (120 s) raises `ReleaseError`.

Source: docstring of `check_lock`, `tools/release.py:416-444`.

| case | given | expected | tests | note |
| ---- | ----- | -------- | ----- | ---- |
| no_uv | `uv` not on the path | `ReleaseError` | test_a_missing_uv_is_reported | error |
| failing | `uv lock --check` fails | `ReleaseError` with its last line | test_a_failing_lock_check_is_reported_with_its_last_line | error |
| hanging | `uv lock --check` runs past `LOCK_TIMEOUT` | `ReleaseError` "uv lock --check timed out", without waiting for it to end | test_a_hanging_lock_check_is_reported_as_timed_out | error |
| consistent_lock | an applied release | the lock file is consistent | test_apply_leaves_the_lock_file_consistent | happy |
| offline_only | an applied release | the only `uv` call is `lock --check --offline`; nothing is resolved | test_apply_changes_one_line_of_the_lock_file_and_never_resolves | boundary |

## `check_git(repo)`

Refuses a folder that is not a git repository, `main` or a detached head, and modified tracked files (staged changes included); untracked files do not stop a release.

Source: docstring of `check_git`, `tools/release.py:447-468`.

| case | given | expected | tests | note |
| ---- | ----- | -------- | ----- | ---- |
| not_repository | a folder that is not a repository | `ReleaseError` | test_a_folder_that_is_not_a_repository_is_refused | error |
| on_main | the branch is `main` | `ReleaseError` | test_a_release_on_main_is_refused | error |
| uncommitted | modified tracked files | `ReleaseError` | test_uncommitted_changes_to_tracked_files_are_refused | error |
| staged | staged changes | `ReleaseError` | test_staged_changes_are_refused | error |
| untracked | untracked files | do not stop a release | test_untracked_files_do_not_stop_a_release | edge |
| detached | a detached head | `ReleaseError` | test_a_release_on_a_detached_head_is_refused | error |

## `prepare(arguments)`

Checks everything and computes the new text of each file without writing: git state, the three versions and the change log (V1, V2), the summary, the date, the new version and the entry.

Source: docstring of `prepare`, `tools/release.py:474-514`.

| case | given | expected | tests | note |
| ---- | ----- | -------- | ----- | ---- |
| plan | a good state | a `Release` with the four new texts (the lock's own version line included) | test_a_dry_run_reports_the_plan_and_writes_nothing | happy |
| versions_disagree | disagreeing versions | refused | test_versions_that_disagree_are_refused | error |
| changelog_behind | a change log behind the version | refused | test_a_change_log_that_is_behind_the_version_is_refused | error |
| date_before | a date before the previous entry | refused | test_a_date_before_the_previous_entry_is_refused | error |
| missing_summary | a summary file that is missing | refused naming the file | test_a_missing_summary_file_is_refused | error |

## `apply(release, repo)`

Writes the four files (the lock's own version line included), then checks the lock with `check_lock`; if any step fails every file already written, including a lock that was changed before the failure, is restored and the error is raised.

Source: docstring of `apply`, `tools/release.py:517-534`.

| case | given | expected | effects | tests | note |
| ---- | ----- | -------- | ------- | ----- | ---- |
| four_files | a release | exactly the four files change | files written | test_apply_edits_exactly_the_four_files | happy |
| lock_fails | a failing lock check | every file is restored | files restored | test_a_failing_lock_check_restores_every_file | error |
| write_fails | a failing write | the files already written are restored | files restored | test_a_failing_write_restores_the_files_already_written | error |
| lock_changed_then_fails | the lock changed before the check failed | the lock is restored | file restored | test_a_lock_check_that_changed_the_lock_file_before_failing_is_restored | error |
| nothing_vcs | any run | never commits, tags or changes the branch | none | test_the_script_never_commits_tags_or_changes_the_branch | boundary |

## `describe(release, applied)`

The report printed after a dry run ("release (dry run, nothing written)", "would change") or an applied release ("changed", plus a "next: review with git diff, then commit" line): the versions, the bump, the date, the files and the new entry.

Source: docstring of `describe`, `tools/release.py:537-551`.

| case | given | expected | tests | note |
| ---- | ----- | -------- | ----- | ---- |
| dry_run | not applied | says dry run and "would change" | test_a_dry_run_reports_the_plan_and_writes_nothing | happy |
| applied | applied | says "changed" and the review hint | test_apply_edits_exactly_the_four_files | happy |

## `parse_arguments(argv)`

Options: `--summary FILE` (required), `--bump` (`major`, `minor`, `patch`; default `minor`), `--date` (default today, UTC), `--repo` (default the project root), `--apply` (default a dry run). A bad argument exits with status 2.

Source: `tools/release.py:557-575`.

| case | given | expected | tests | note |
| ---- | ----- | -------- | ----- | ---- |
| defaults | only `--summary` | a minor bump and a dry run | test_the_defaults_are_a_minor_bump_and_a_dry_run | happy |
| all_options | every option | each is read | test_every_option_is_read | happy |
| bad_argument | a bad argument | status 2 | test_a_bad_argument_exits_with_status_two | error |
| default_bump | a run without `--bump` | a minor bump | test_the_default_bump_is_minor | happy |
| each_bump | each bump kind | applied | test_each_bump_kind_is_applied | happy |

## `main(argv=None)`

Runs the script and returns the exit status: a `ReleaseError`, a snapshot-tool error or an `OSError` prints one line `release: …` and gives status 1; otherwise the report is printed and the status is 0. Run as a script it exits with that status.

Source: docstring of `main`, `tools/release.py:578-592`.

| case | given | expected | tests | note |
| ---- | ----- | -------- | ----- | ---- |
| as_script | run as a script | uses `main` | test_running_the_module_as_a_script_uses_main | happy |
| refusal | any refusal | one line, status 1 | test_a_release_on_main_is_refused | error |
