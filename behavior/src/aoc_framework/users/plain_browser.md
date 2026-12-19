# `src/aoc_framework/users/plain_browser.py`

## `SESSION_COOKIE` `(constant)`

Source: `src/aoc_framework/users/plain_browser.py:43`.

| case | expected | tests | note |
| ---- | -------- | ----- | ---- |
| value | `session`: the only cookie name that can be asked for | test_only_the_session_cookie_can_be_asked_for | boundary |

## `COOKIE_FILE` `(constant)`

Source: `src/aoc_framework/users/plain_browser.py:44`.

| case | expected | tests | note |
| ---- | -------- | ----- | ---- |
| value | `cookies.sqlite` | test_the_cookie_is_read_from_the_profile_it_created | boundary |

## `COOKIE_HOSTS` `(constant)`

Source: `src/aoc_framework/users/plain_browser.py:45`.

| case | expected | tests | note |
| ---- | -------- | ----- | ---- |
| value | `adventofcode.com` and `.adventofcode.com` | test_both_host_spellings_are_accepted | boundary |

## `COOKIE_QUERY` `(constant)`

Source: `src/aoc_framework/users/plain_browser.py:55-59`.

| case | expected | tests | note |
| ---- | -------- | ----- | ---- |
| value | one fixed statement that selects only the `value` of the newest matching cookie | test_cookies_of_other_names_and_other_sites_are_never_returned, test_the_most_recently_used_session_cookie_wins | boundary |

## `DEFAULT_GRACE_SECONDS` `(constant)`

Source: `src/aoc_framework/users/plain_browser.py:46`.

| case | expected | tests | note |
| ---- | -------- | ----- | ---- |
| value | `60.0` seconds for the owner to close the window | test_the_wait_is_bounded_and_the_profile_is_kept_owner_only | boundary |

## `TERMINATE_WAIT_SECONDS` `(constant)`

Source: `src/aoc_framework/users/plain_browser.py:47`.

| case | expected | tests | note |
| ---- | -------- | ----- | ---- |
| value | `3.0` seconds for Firefox to close before the owner is asked | test_the_owner_is_asked_only_after_the_quick_wait_fails | boundary |

## `START_FAILURE_SECONDS` `(constant)`

Source: `src/aoc_framework/users/plain_browser.py:48`.

| case | expected | tests | note |
| ---- | -------- | ----- | ---- |
| value | `2.0`: an exit sooner than this is a failed start | test_an_exit_just_inside_the_start_window_counts_as_a_start_failure, test_an_exit_at_the_start_window_limit_is_a_closed_window | boundary |

## `START_LOG` `(constant)`

Source: `src/aoc_framework/users/plain_browser.py:49`.

| case | expected | tests | note |
| ---- | -------- | ----- | ---- |
| value | `firefox-start.log`, kept inside the profile | test_the_start_log_is_given_to_firefox_and_deleted_with_the_profile | boundary |

## `CLOSE_POLL_SECONDS` `(constant)`

Source: `src/aoc_framework/users/plain_browser.py:50`.

| case | expected | tests | note |
| ---- | -------- | ----- | ---- |
| value | `1.0` second between exit checks | test_the_wait_is_bounded_and_the_profile_is_kept_owner_only | boundary |

## `SQLITE_TIMEOUT_SECONDS` `(constant)`

Source: `src/aoc_framework/users/plain_browser.py:51`.

| case | expected | tests | note |
| ---- | -------- | ----- | ---- |
| value | `0.5` second for the database connection | test_the_cookie_database_is_opened_with_the_half_second_timeout | boundary |

## `PROFILE_PREFIX` `(constant)`

Source: `src/aoc_framework/users/plain_browser.py:52`.

| case | expected | tests | note |
| ---- | -------- | ----- | ---- |
| value | the folder-name prefixes `aoc-firefox-` and `aoc-cookies-` | test_each_session_gets_its_own_profile, test_the_snapshot_is_private | boundary |

## `SNAPSHOT_PREFIX` `(constant)`

Source: `src/aoc_framework/users/plain_browser.py:53`.

| case | expected | tests | note |
| ---- | -------- | ----- | ---- |
| value | the folder-name prefixes `aoc-firefox-` and `aoc-cookies-` | test_each_session_gets_its_own_profile, test_the_snapshot_is_private | boundary |


## `read_session_cookie(profile)`

Reads the Advent of Code session cookie from a copy of the profile's cookie file (and its write-ahead log); the profile itself is only read. The private `_query_cookie` is folded in.

Source: docstring of `read_session_cookie`, `src/aoc_framework/users/plain_browser.py:64-107`.

| case | given | expected | effects | tests | note |
| ---- | ----- | -------- | ------- | ----- | ---- |
| cookie_found | a cookie file with the session cookie for the site | the value | none | test_the_session_cookie_of_adventofcode_is_returned | happy |
| only_in_log | the cookie is only in the write-ahead log | the value | none | test_a_cookie_that_only_the_write_ahead_log_holds_is_found | edge |
| locked_database | Firefox holds the database locked | the value (the copy is read) | none | test_a_database_locked_exclusively_by_firefox_is_still_read | edge |
| newest_wins | several matching cookies | the most recently used one | none | test_the_most_recently_used_session_cookie_wins | edge |
| both_hosts | the host is either spelling | the value | none | test_both_host_spellings_are_accepted | edge |
| other_cookies | other names or other sites only | `None` | none | test_cookies_of_other_names_and_other_sites_are_never_returned, test_no_matching_cookie_gives_none | boundary |
| empty_value | the value is empty | `None` | none | test_an_empty_value_counts_as_no_cookie | boundary |
| missing_file | no cookie file | `None` | no scratch folder is made | test_a_missing_file_gives_none | boundary |
| damaged_file | the file is damaged | `None` | the scratch folder is removed | test_a_damaged_file_gives_none, test_the_snapshot_folder_is_removed_after_a_failed_read | error |
| no_table | the file has no cookie table | `None` | none | test_a_file_without_the_table_gives_none | error |
| snapshot | any read | the copy is private and is removed afterwards; the profile's files are unchanged | scratch folder created and removed | test_the_snapshot_is_private, test_the_snapshot_folder_is_removed_after_a_read, test_reading_never_changes_the_files | edge |
| other_folder | a cookie file in another folder | it is never read | none | test_a_cookie_in_another_folder_is_never_read | edge |

## `build_command(firefox, profile, url)`

Builds the plain Firefox command line.

Source: docstring of `build_command`, `src/aoc_framework/users/plain_browser.py:110-124`.

| case | firefox | profile | url | expected | tests | note |
| ---- | ------- | ------- | --- | -------- | ----- | ---- |
| plain_form | a program | a folder | a page | `[firefox, "--no-remote", "--profile", <profile>, <url>]` | test_the_command_is_exactly_the_plain_form | happy |
| no_automation | any | any | any | no automation or headless option is present | test_no_automation_flag_is_ever_passed | edge |

## `choose_profile_parent(firefox, home, snap_root, snapd, snap_binary)`

Chooses the folder for the temporary profile: under `~/snap/firefox/common` for a snap Firefox, otherwise `None` (the system temporary folder).

Source: docstring of `choose_profile_parent`, `src/aoc_framework/users/plain_browser.py:127-159`. `is_snap_executable` and `is_launcher_script` are dependencies (see `behavior/src/aoc_framework/users/browser.md`).

| case | given | expected | tests | note |
| ---- | ----- | -------- | ----- | ---- |
| snap_firefox | the program is the snap's own | `<home>/snap/firefox/common` | test_a_snap_firefox_gets_its_profile_under_the_snap_common_folder | happy |
| launcher_with_snap | a launcher script and the snap binary exists | the snap common folder | test_a_launcher_script_for_the_snap_gets_the_snap_common_folder | edge |
| launcher_without_snap | a launcher script and no snap binary | `None` | test_a_launcher_script_without_a_snap_firefox_uses_the_temporary_folder | edge |
| other_firefox | any other program | `None` | test_another_firefox_uses_the_default_temporary_folder, test_an_ordinary_program_ignores_an_installed_snap | edge |
| default_home | `home` is omitted | the current user's home is used | test_home_and_temp_are_throwaway_folders_in_these_tests | boundary |

## `PlainFirefoxSession.__init__(firefox, parent, grace_seconds, terminate_wait_seconds, popen, sleep, monotonic, start_failure_seconds)`

Remembers how to start Firefox; nothing is started.

Source: docstring of `PlainFirefoxSession.__init__`, `src/aoc_framework/users/plain_browser.py:171-207`.

| case | given | expected | tests | note |
| ---- | ----- | -------- | ----- | ---- |
| nothing_started | any arguments | no profile and no process exist yet | test_quit_without_get_does_nothing | happy |

## `PlainFirefoxSession.get(url)`

Creates the temporary profile and opens `url` in a plain Firefox window.

Source: docstring of `PlainFirefoxSession.get`, `src/aoc_framework/users/plain_browser.py:210-235`.

| case | given | expected | effects | tests | note |
| ---- | ----- | -------- | ------- | ----- | ---- |
| starts | a program that starts | Firefox runs with a new owner-only profile | profile created; Firefox's error output goes to the start log | test_get_starts_firefox_with_a_new_owner_only_profile, test_the_start_log_is_given_to_firefox_and_deleted_with_the_profile | happy |
| own_profile | two sessions | each gets its own profile | none | test_each_session_gets_its_own_profile | edge |
| parent_missing | the parent folder does not exist | it is created | folder created | test_the_profile_parent_is_created_when_missing | edge |
| cannot_start | the process cannot be started | raises `BrowserStartError` with the detail | the profile is removed | test_a_missing_firefox_is_a_start_error | error |

## `PlainFirefoxSession.get_cookie(name)`

Returns the `session` cookie once the owner has signed in; the start-failure helpers `_start_failure_detail` and `_last_log_line` are folded in.

Source: docstring of `PlainFirefoxSession.get_cookie`, `src/aoc_framework/users/plain_browser.py:237-260`.

| case | given | expected | tests | note |
| ---- | ----- | -------- | ----- | ---- |
| cookie_present | the cookie is in the profile | `{"name": "session", "value": <value>}` | test_the_cookie_is_read_from_the_profile_it_created | happy |
| other_name | a name other than `session` | `None` | test_only_the_session_cookie_can_be_asked_for | boundary |
| not_started | nothing was started | `None` | test_quit_without_get_does_nothing | boundary |
| not_yet | running, no cookie yet | `None` | test_the_cookie_is_read_from_the_profile_it_created | edge |
| exited_with_cookie | Firefox has exited and wrote the cookie | the cookie is still delivered | test_an_exited_browser_that_wrote_the_cookie_still_delivers_it | edge |
| exited_without_cookie | exited after the start window | raises `BrowserGoneError` | test_an_exited_browser_without_a_cookie_is_gone, test_an_exit_at_the_start_window_limit_is_a_closed_window | error |
| exit_at_start | exited inside the start window | raises `BrowserStartError` with the status and the last log message | test_firefox_exiting_at_once_is_a_start_failure_with_its_last_message, test_an_exit_just_inside_the_start_window_counts_as_a_start_failure | error |
| no_log_text | exit at start, no log text | the detail has the status only | test_a_start_failure_without_any_log_text_gives_the_status_only | edge |
| no_log_file | exit at start, no log file | not an error; the status only | test_a_missing_log_file_is_not_an_error | edge |

## `PlainFirefoxSession.quit()`

Closes the window and deletes the profile; never raises. The private `_wait_for_exit` and `_report_kept` are folded in.

Source: docstring of `PlainFirefoxSession.quit`, `src/aoc_framework/users/plain_browser.py:262-294`.

| case | given | expected | effects | tests | note |
| ---- | ----- | -------- | ------- | ----- | ---- |
| never_started | no `get` | nothing happens | none | test_quit_without_get_does_nothing | boundary |
| already_exited | Firefox already exited | the profile is deleted | folder removed | test_quit_after_firefox_already_exited_just_deletes_the_profile, test_quit_removes_the_profile_once_firefox_has_exited | happy |
| terminate_works | Firefox closes after the request | the owner is not asked | profile deleted | test_a_terminate_that_works_closes_the_window_without_asking_the_owner, test_firefox_that_exits_during_the_quick_wait_is_not_a_reason_to_ask | edge |
| terminate_refused | the signal is refused | the error is ignored and the owner is asked to close the window | message on standard error | test_a_refused_terminate_is_ignored_and_the_owner_is_asked_to_close_the_window, test_the_owner_is_asked_only_after_the_quick_wait_fails | edge |
| still_running | Firefox runs after the grace period | the profile is kept and its path printed | message on standard error | test_the_wait_is_bounded_and_the_profile_is_kept_owner_only | error |
| delete_fails | the profile cannot be deleted | not raised; the path is reported | message on standard error | test_a_profile_that_cannot_be_deleted_is_reported_not_raised | error |
| real_process | a real process signs in | the cookie is read and the profile is removed | folder removed | test_a_real_process_signs_in_and_the_profile_is_removed, test_a_locked_database_is_read_and_the_window_is_closed_by_the_tool | happy |
| real_exit | a real process exits unsigned | the window counts as gone | none | test_a_real_process_that_exits_without_signing_in_is_gone | error |

## `plain_firefox_factory(firefox, profile_parent, grace_seconds, terminate_wait_seconds, popen, sleep, which, monotonic, start_failure_seconds)`

Prepares a plain Firefox sign-in; the default `driver_factory`. The private `_default_parent` is folded in.

Source: docstring of `plain_firefox_factory` and `_default_parent`, `src/aoc_framework/users/plain_browser.py:332-383`.

| case | given | expected | tests | note |
| ---- | ----- | -------- | ----- | ---- |
| path_firefox | no program given | the `firefox` on the `PATH` is used | test_the_firefox_on_the_path_is_used_by_default | happy |
| not_found | none on the `PATH` | raises `BrowserStartError` | test_no_firefox_on_the_path_is_a_start_error | error |
| explicit_parent | `profile_parent` given | it is used | test_the_profile_parent_is_created_when_missing | edge |
| explicit_name | a bare program name | it is looked up on the `PATH` for the profile folder | test_an_explicit_firefox_name_is_looked_up_for_the_profile_folder | edge |
| not_on_path | the program is not found on the `PATH` | the system temporary folder is used | test_a_firefox_that_is_not_on_the_path_still_gets_a_temporary_profile | edge |
| launcher_on_path | the path program is a snap launcher | the snap folder is used | test_a_launcher_script_on_the_path_puts_the_profile_in_the_snap_folder | edge |
