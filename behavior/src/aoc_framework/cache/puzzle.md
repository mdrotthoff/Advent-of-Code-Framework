# `src/aoc_framework/cache/puzzle.py`

`CachedPuzzle` is an aocd `Puzzle` whose per-puzzle files live in the account's year folder. It changes where aocd looks and writes, never another account's folder is read, and every private file is written all-or-nothing and owner-only.

## `LOCK_SETTINGS` `(constant)`

Source: `src/aoc_framework/cache/puzzle.py:100`.

| case | expected | tests | note |
| ---- | -------- | ----- | ---- |
| value | the lock settings used to record a judged reply; tests replace it to avoid real waiting | test_two_threads_submitting_different_values_both_land_in_the_memory | boundary |

## `FINAL_DAY_DONE` `(constant)`

Source: `src/aoc_framework/cache/puzzle.py:101`.

| case | expected | tests | note |
| ---- | -------- | ----- | ---- |
| value | `"done"`, the value sent as the last answer of the last day | test_the_last_day_submits_done_when_one_star_is_missing | boundary |

## `HTTP_OK` `(constant)`

Source: `src/aoc_framework/cache/puzzle.py:102`.

| case | expected | tests | note |
| ---- | -------- | ----- | ---- |
| value | `200`, any other status is a request error | test_an_http_error_status_raises_and_records_nothing | boundary |

## `FIRST_SHORT_YEAR` `(constant)`

Source: `src/aoc_framework/cache/puzzle.py:103`.

| case | expected | tests | note |
| ---- | -------- | ----- | ---- |
| value | from 2025 the last day completes at 24 stars, before 2025 at 50 | test_the_last_day_submits_done_when_one_star_is_missing | boundary |

## `LAST_DAY_STARS` `(constant)`

Source: `src/aoc_framework/cache/puzzle.py:104`.

| case | expected | tests | note |
| ---- | -------- | ----- | ---- |
| value | from 2025 the last day completes at 24 stars, before 2025 at 50 | test_the_last_day_submits_done_when_one_star_is_missing | boundary |

## `LAST_DAY_STARS_BEFORE_2025` `(constant)`

Source: `src/aoc_framework/cache/puzzle.py:105`.

| case | expected | tests | note |
| ---- | -------- | ----- | ---- |
| value | from 2025 the last day completes at 24 stars, before 2025 at 50 | test_the_last_day_submits_done_when_one_star_is_missing | boundary |

## `PRIVATE_FILE_ATTRIBUTES` `(constant)`

Source: `src/aoc_framework/cache/puzzle.py:107-114`.

| case | expected | tests | note |
| ---- | -------- | ----- | ---- |
| value | the six path attributes checked for damaged files | test_damaged_private_files_are_removed_with_a_warning_naming_only_the_file | boundary |

## `CachedPuzzle(year, day, user, layout, name=None)`

Validates the date, creates the account and year folders owner-only (an existing looser one is tightened, the data folder is left as it is), and points aocd's path attributes at the layout as private paths. Files in the old flat layout are never read, moved or deleted.

Source: docstring of `CachedPuzzle.__init__`, `src/aoc_framework/cache/puzzle.py:136-181`.

| case | given | params | expected | effects | tests | note |
| ---- | ----- | ------ | -------- | ------- | ----- | ---- |
| is_aocd_puzzle | a built puzzle | valid date | it is an aocd `Puzzle` | none | test_it_is_an_aocd_puzzle | happy |
| year_folder_private | a built puzzle | valid date | the year folder exists and is owner-only | folder created | test_building_a_puzzle_creates_the_year_folder_owner_only | happy |
| new_account | a new account | valid date | account and year folder are owner-only | folders created | test_a_new_account_gets_an_owner_only_account_folder_and_year_folder | happy |
| looser_folders | looser existing folders | valid date | both are tightened | modes changed | test_existing_looser_account_and_year_folders_are_tightened | edge |
| data_folder_left | any | valid date | the data folder keeps its mode | none | test_the_data_folder_itself_is_left_as_it_was | boundary |
| path_attributes | any | valid date | the path attributes are the layout paths as private paths | none | test_the_path_attributes_are_the_layout_paths_as_private_paths | happy |
| staged_privately | any | valid date | the initial page is staged in the private folder, not the shared one | none | test_the_initial_page_is_staged_privately_not_in_the_shared_folder | boundary |
| invalid_date | an invalid year or day | invalid date | `InvalidPuzzleDateError`, before anything exists | none | test_an_invalid_date_is_refused_before_anything_exists | error |
| dependency_data_dir_propagates | no data folder can be chosen | valid date | `DataFolderNotFoundError` from `paths.data_dir()` propagates, before anything exists | none | test_building_a_puzzle_with_no_data_folder_raises_before_anything_exists | error |
| dependency_ensure_private_tree_wrapped | the year folder cannot be created | valid date | `CacheDirectoryError` naming the folder; nothing is left | none | test_an_uncreatable_year_folder_names_the_folder_and_leaves_nothing | error |
| damaged_files | an empty or non-UTF-8 private file | valid date | the file is removed with a warning that names only the file | file removed | test_damaged_private_files_are_removed_with_a_warning_naming_only_the_file | edge |
| unreadable_file | a private file that cannot be read | valid date | the file is left alone | none | test_an_unreadable_private_file_is_left_alone | edge |
| old_layout | files in the old flat layout | valid date | never read, moved or deleted | none | test_files_in_the_old_flat_layout_are_never_read_moved_or_deleted | boundary |
| no_token_in_paths | any | valid date | no token appears in a path or log record | none | test_a_token_never_appears_in_a_path_or_a_log_record | boundary |

## Files in aocd's flow

How the files land when aocd runs on a `CachedPuzzle`, because `__init__` points aocd's path attributes at the layout.

Source: `src/aoc_framework/cache/puzzle.py:136-181`.

| case | given | expected | effects | tests | note |
| ---- | ----- | -------- | ------- | ----- | ---- |
| input_in_year_folder | an input is fetched | it lands in the year folder only | file written | test_an_input_lands_in_the_year_folder_and_nowhere_else | happy |
| records_beside_input | answers, the submit record and solved pages | they sit beside the input | files written | test_answers_the_submit_record_and_solved_pages_sit_beside_the_input | happy |
| failed_write | aocd's write fails | the previous file is kept | none | test_a_failed_write_by_aocd_keeps_the_previous_file | error |
| cached_page_no_request | a cached page | no further request | none | test_a_cached_page_means_no_further_request | happy |
| solved_account_page | a solved account | it uses its own sanitised page | none | test_a_solved_account_uses_its_own_sanitised_page | edge |

## `CachedPuzzle.user_name`

The user's local name, or `None` when the puzzle was built without one.

Source: `src/aoc_framework/cache/puzzle.py:329-332`.

| case | given | expected | tests | note |
| ---- | ----- | -------- | ----- | ---- |
| named | built with a name | the name | test_a_puzzle_built_with_a_name_reports_it | happy |
| unnamed | built without a name | `None` | test_a_puzzle_built_without_a_name_reports_none | boundary |

## `CachedPuzzle.is_unlocked()`

Delegates to `site.unlock` with this puzzle's year and day.

Source: `src/aoc_framework/cache/puzzle.py:184-190`.

| case | given | expected | tests | note |
| ---- | ----- | -------- | ----- | ---- |
| dependency_unlock_is_unlocked_delegates | any clock | the open flag is that of `site.unlock.is_unlocked` for this year and day | test_the_remaining_time_and_the_open_flag_agree | happy |

## `CachedPuzzle.time_until_unlock()`

Delegates to `site.unlock` with this puzzle's year and day.

Source: `src/aoc_framework/cache/puzzle.py:302-308`.

| case | given | expected | tests | note |
| ---- | ----- | -------- | ----- | ---- |
| dependency_unlock_time_until_unlock_delegates | any clock | the remaining time is that of `site.unlock.time_until_unlock`, and agrees with the open flag | test_the_remaining_time_and_the_open_flag_agree | happy |

## `CachedPuzzle.input_data`

The input from the cache or, if absent, from the site; the site is asked only once the puzzle has opened, and a cached input is returned whatever the clock says.

Source: docstring of `input_data`, `src/aoc_framework/cache/puzzle.py:311-327`.

| case | given | expected | effects | tests | note |
| ---- | ----- | -------- | ------- | ----- | ---- |
| locked_not_cached | locked, no cached input | `PuzzleNotUnlockedError`, no request, no file | none | test_a_locked_puzzle_costs_no_request_and_leaves_no_file | error |
| locked_cached | locked, cached input and page | still works offline | none | test_a_cached_input_and_a_cached_page_still_work_offline_while_locked | edge |
| after_opening | the opening moment has passed | the same calls make requests | request | test_after_the_opening_moment_the_same_calls_make_requests | happy |
| site_authoritative | our clock says open, the site says not | the site's reply stays authoritative | none | test_the_sites_own_reply_stays_authoritative_when_our_clock_says_open | edge |

## `CachedPuzzle.submit_answer(part, value, sleep=None)`

Submits an answer and returns a typed result without printing anything. Order: refuse a non-answer, a bad part or a part-two repeat of part one; refuse a puzzle that has not opened; decide from the local memory when it can (no request); post through the gate; classify the reply; record judged replies; save a correct answer; on the last day, after a correct part one, finish the second star when exactly one is missing. No browser is opened and neither the answer nor the token is logged.

Source: docstring of `submit_answer`, `src/aoc_framework/cache/puzzle.py:240-300`; the private `_judge` (462-501), `_post_answer` (503-525), `_record_judgement` (556-573), `_recorded_answer` (575-578), `_wait_limit` (608-612) and `_with_last_day_stars` (614-629) are part of this behavior.

| case | given | params | expected | effects | tests | note |
| ---- | ----- | ------ | -------- | ------- | ----- | ---- |
| judged_reply | a judged reply | any | its kind, recorded once | memory written | test_a_judged_reply_gives_its_kind_and_is_recorded_once | happy |
| post_address | any | part, value | the post goes to the submit address with the level and the answer | one request | test_the_post_goes_to_the_submit_address_with_the_level_and_the_answer | happy |
| normalised | part `1`/`A`, numeric value | any | part and value are normalised | none | test_the_part_and_the_value_are_normalised | edge |
| correct_saved | a correct answer | any | saved privately, never through aocd's saver | answer file written | test_a_correct_answer_is_saved_privately_and_never_through_aocds_saver | happy |
| wrong_not_saved | a wrong answer | any | no answer file | memory only | test_a_wrong_answer_writes_no_answer_file | edge |
| unrecognised | an unrecognised reply | any | returned, not recorded | none | test_an_unrecognised_reply_is_returned_but_not_recorded | edge |
| part_two_first | part two before part one is known | `b` | not open, not recorded | none | test_part_two_before_part_one_is_known_is_not_open_and_not_recorded | edge |
| part_two_solved | part one known, the level reply | `b` | already solved | none | test_part_two_with_part_one_known_and_the_level_reply_is_already_solved | edge |
| dependency_refuse_part_one_repeat_propagates | a part-two answer equal to part one | `b` | `SubmissionRejectedError` from `refuse_part_one_repeat` propagates, before any request | none | test_a_part_two_answer_equal_to_part_one_is_refused_before_any_request | error |
| dependency_normalise_value_propagates | a non-answer | any | `SubmissionRejectedError` from `normalise_value` propagates, before any request | none | test_a_non_answer_is_refused_before_any_request | error |
| dependency_normalise_part_propagates | a bad part | `c`, `3`, empty or `None` | `SubmissionRejectedError` from `normalise_part` propagates, before any request | none | test_a_bad_part_is_refused_before_any_request | error |
| memory_decides | the value was judged before | any | decided from the memory, no request | none | test_the_memory_decides_without_a_request | happy |
| answer_file_decides | a recorded answer file | any | decided without a request | none | test_a_recorded_answer_file_decides_without_a_request | happy |
| error_status | an error status | any | `SubmissionRequestError`, nothing recorded | none | test_an_http_error_status_raises_and_records_nothing | error |
| dependency_http_post_wrapped | the connection fails | any | `SubmissionRequestError`, nothing recorded | none | test_a_failed_connection_raises_and_records_nothing | error |
| dependency_get_soup_dead_token | the log-in page is shown | any | aocd's `DeadTokenError`, nothing recorded | none | test_a_dead_token_raises_the_aocd_error_unchanged_and_records_nothing | error |
| dependency_require_unlocked_propagates | the puzzle has not opened | any | `PuzzleNotUnlockedError` from `require_unlocked` propagates, before any request | none | test_the_unlock_guard_runs_before_any_request | error |
| dependency_exclusive_lock_propagates | a judged reply while the lock is held | any | `LockTimeoutError` propagates and nothing is recorded or saved | none | test_a_held_lock_ends_a_judged_submission_with_a_timeout | error |
| dependency_current_settings_propagates | a too-soon reply while the settings file is damaged | any | `SettingsFileDamagedError` propagates and nothing sleeps | none | test_a_damaged_settings_file_stops_a_too_soon_wait_without_sleeping | error |
| too_soon_no_wait | a too-soon reply without a wait | any | unrecognised, not recorded | none | test_a_too_soon_reply_without_a_wait_is_unrecognised_and_not_recorded | edge |
| wait_within_limit | a wait within the limit | any | slept once with a margin and one log line | sleep, log | test_a_wait_within_the_limit_is_slept_once_with_a_margin_and_one_log_line | happy |
| repeated_waits | repeated waits | any | stop when the total would pass the limit | sleeps | test_repeated_waits_stop_when_the_total_would_pass_the_limit | edge |
| wait_beyond_limit | a wait beyond the limit | any | `SubmissionTooSoonError` at once, no sleep | none | test_a_wait_beyond_the_limit_raises_at_once_without_sleeping | error |
| limit_zero | a limit of zero | any | raises on the first too-soon reply | none | test_a_limit_of_zero_raises_on_the_first_too_soon_reply | boundary |
| limit_source | an account limit, the default, none | any | the account's own, then the default, then 120 | none | test_the_limit_is_the_accounts_own_then_the_default_then_120 | edge |
| default_sleeper | no `sleep` argument | any | `time.sleep`, replaced by the argument | none | test_the_default_sleeper_is_time_sleep_and_the_argument_replaces_it | edge |
| no_settings_read | no too-soon reply | any | no settings file is read | none | test_a_call_without_a_too_soon_reply_reads_no_settings_file | boundary |
| last_day_done | the last day, part one correct, one star missing | `a` | `done` is submitted for part two through the same sleeper | one more submit | test_the_last_day_submits_done_when_one_star_is_missing | edge |
| last_day_same_sleeper | the same case | `a` | the wait goes through the same sleeper | sleeps | test_the_last_day_done_submission_waits_through_the_same_sleeper | edge |
| other_days | any other day | any | no statistics are requested | none | test_on_other_days_no_statistics_are_requested | boundary |
| last_day_missing | the last day, part one correct, a star besides the last is missing | `a` | `stars_missing` is set on the result | none | test_the_last_day_submits_done_when_one_star_is_missing | edge |
| last_day_nothing_missing | the last day, part one correct, every other star found | `a` | the result is returned unchanged: no `second_star` and no `stars_missing` | none | test_the_last_day_with_every_other_star_found_returns_the_result_unchanged | boundary |
| second_star_result | the last day, one star missing | `a` | `second_star` holds the typed result of the `done` submission | one more submit | test_the_last_day_submits_done_when_one_star_is_missing | happy |
| last_day_part_b_no_answer_file | the last day, part two judged correct | `b` | no answer file is kept, as in aocd | none | test_the_last_day_submits_done_when_one_star_is_missing | edge |
| fifty_stars_before_2025 | the last day of a year before 2025 | `a` | the last day completes at 50 stars: `done` is sent at 49 | one more submit | test_the_last_day_submits_done_when_one_star_is_missing | boundary |
| reply_without_article | a reply page with no `<article>` | any | the message is empty and the kind is `unrecognised`, not recorded | none | test_a_reply_page_without_an_article_gives_an_empty_message_and_is_unrecognised | edge |
| submission_logged | any judged submission | any | one INFO record `submitted <year>/<day> part <part>: <kind>`, never the answer or the token | one log record | test_a_submission_logs_one_info_record_with_the_kind_and_never_the_answer | edge |
| two_threads | two threads, different values | any | both land in the memory | memory | test_two_threads_submitting_different_values_both_land_in_the_memory | edge |

## Shared helpers (private)

The page and example readers that aocd's hooks override; they are not called by name from outside.

### `CachedPuzzle._get_prose(force_precheck=False)`

Returns the puzzle page without ever reading another account's files: the order is this account's part-two page, its part-one page (both sanitised), then the shared initial page; the site is asked only when none exists. `force_precheck` is accepted and ignored. The private staging file is never read.

Source: docstring of `_get_prose` and `_first_page`, `src/aoc_framework/cache/puzzle.py:431-460, 431-460`.

| case | given | params | expected | effects | tests | note |
| ---- | ----- | ------ | -------- | ------- | ----- | ---- |
| part_two_first | all pages | none | the own part-two page | none | test_the_own_part_two_page_comes_before_every_other_source | happy |
| sanitised | a solved page | none | it comes back without the account's answers | none | test_a_solved_page_comes_back_without_the_account_s_answers | happy |
| part_one_next | only part one | none | its page, sanitised | none | test_the_own_part_one_page_comes_next_sanitised | happy |
| shared_initial | only the shared page | none | it is returned and a staged page is never read | none | test_the_shared_initial_page_is_returned_and_a_staged_page_is_never_read | happy |
| nothing_cached | no page | none | requested once, then looked up again | one request | test_with_nothing_cached_the_page_is_requested_once_and_looked_up_again | edge |
| nothing_found | the request yields nothing | none | `AocdError` | none | test_a_request_that_yields_nothing_raises_an_aocd_error | error |
| precheck_ignored | `force_precheck=True` | flag | nothing changes | none | test_force_precheck_changes_nothing | edge |
| unreadable | an unreadable cached page | none | `PageNotRecognisedError` | none | test_an_unreadable_page_raises_page_not_recognised | error |
| only_own_folders | any | none | nothing outside the account and shared folders is opened | none | test_nothing_outside_the_account_and_shared_folders_is_opened | boundary |

### `CachedPuzzle._request_puzzle_page()` and publishing the initial page

Fetches the page as aocd does, then cleans the staged initial page, shares it (only if no shared copy exists) and deletes the staging file; a page that cannot be cleaned publishes nothing and leaves the staging file; a solved page is not staged, so nothing is published for it. A leftover staging file of a crash is removed first.

Source: docstrings of `_publish_initial_page` and `_request_puzzle_page`, `src/aoc_framework/cache/puzzle.py:527-597`.

| case | given | expected | effects | tests | note |
| ---- | ----- | -------- | ------- | ----- | ---- |
| publishes | an initial page is fetched | the cleaned page is shared and no staging file remains | files | test_a_fetch_publishes_the_cleaned_page_and_leaves_no_staging_file | happy |
| keeps_shared | a shared page exists | it is not overwritten | none | test_an_existing_shared_page_is_not_overwritten | edge |
| dependency_clean_initial_page_propagates | a page that cannot be cleaned | nothing is published and the staging file stays | none | test_a_page_that_cannot_be_cleaned_publishes_nothing_and_keeps_the_staging_file | error |
| dependency_write_private_atomic_propagates | the shared page cannot be written | the `OSError` propagates and the staging file stays | none | test_a_failed_shared_write_raises_and_keeps_the_staging_file | error |
| not_used | the same page | it is not used as prose | none | test_a_page_that_cannot_be_cleaned_is_not_used_as_prose | error |
| solved_page | a solved page | nothing is published | none | test_a_solved_page_publishes_nothing | edge |
| stale_staging | a stale staging file | replaced by the fresh request | file | test_a_stale_staging_file_is_replaced_by_the_fresh_request | edge |
| raw_never_shared | any | the raw page never reaches a shared path | none | test_the_raw_page_never_reaches_a_shared_path | boundary |
| locked | the puzzle has not opened | `PuzzleNotUnlockedError`, no request | none | test_the_unlock_guard_runs_before_any_request | error |

### `CachedPuzzle._get_examples(parser_name="reference")`

Returns the shared example data, extracting only the parts not stored yet (see `cache/examples.md` for the sharing rules). Extraction runs the parser on the sanitised page with no real input; a failure gives an empty list and a warning naming only the kind of error, except that a puzzle that has not opened raises.

Source: docstrings of `_extract_examples` and `_get_examples`, `src/aoc_framework/cache/puzzle.py:396-429, 396-429`.

| case | given | params | expected | effects | tests | note |
| ---- | ----- | ------ | -------- | ------- | ----- | ---- |
| from_page | a page | default parser | examples come from the page and no real input reaches the parser | none | test_examples_come_from_the_page_and_no_real_input_reaches_the_parser | happy |
| default_parser | the made-up example | default | it is found | none | test_the_default_parser_finds_the_made_up_example | happy |
| dependency_example_parser_swallowed | a failing parser | any | an empty list and a warning without page text | log | test_a_parser_failure_gives_an_empty_list_and_a_warning_without_page_text | error |
| dependency_page_from_raw_swallowed | an unreadable page | any | an empty list and a warning without page text | log | test_an_unreadable_page_gives_an_empty_list_and_a_warning_without_page_text | error |
| dependency_get_prose_propagates_not_unlocked | not cached and not open | any | `PuzzleNotUnlockedError` is raised, not an empty list | none | test_a_locked_puzzle_costs_no_request_and_leaves_no_file | error |
| both_stored | both parts stored | any | no page read, no parser run | none | test_with_both_parts_stored_no_page_is_read_and_no_parser_runs | edge |
| part_one_stored_no_own_page | part one stored, part two missing, and no solved page of this account | any | the stored data comes back; neither the parser nor the site is touched | none | test_part_one_stored_without_an_own_solved_page_touches_neither_parser_nor_site | edge |
| unchanged_not_rewritten | an extraction that adds nothing to the stored data | any | the stored data comes back and the file is not rewritten | none | test_an_extraction_that_changes_nothing_does_not_rewrite_the_stored_examples | edge |

## `CachedPuzzle.refresh_initial_page()`

Fetches the initial page again and replaces the shared copy only after the new one was fetched and cleaned.

Source: docstring of `refresh_initial_page`, `src/aoc_framework/cache/puzzle.py:222-238`.

| case | given | expected | effects | tests | note |
| ---- | ----- | -------- | ------- | ----- | ---- |
| replaces | a shared page exists | it is replaced by the cleaned one | file | test_refresh_initial_page_replaces_the_shared_page_with_the_cleaned_one | happy |
| creates | no shared page | it is created | file | test_refresh_initial_page_creates_the_shared_page_when_there_is_none | edge |
| solved_part_one | the account has solved part one | `InitialPageUnavailableError`, the shared page stays | none | test_an_account_that_solved_part_one_cannot_refresh_the_initial_page | error |
| dependency_request_page_propagates | the fetch fails | the old page stays | none | test_a_failed_fetch_keeps_the_old_shared_page | error |
| dependency_clean_initial_page_propagates | the page cannot be cleaned | the old page and the staging file stay | none | test_a_page_that_cannot_be_cleaned_keeps_the_old_page_and_the_staging_file | error |
| dependency_require_unlocked_propagates | the puzzle has not opened | `PuzzleNotUnlockedError` from `require_unlocked`, no request, the shared page stays | none | test_refresh_initial_page_on_a_locked_puzzle_raises_before_any_request | error |

## `CachedPuzzle.refresh_examples(parser_name="reference")`

Makes one authenticated request, then replaces the example parts the page supplies; parts the page does not supply stay; a failed request raises and leaves the stored data; a parser that fails or finds nothing does not raise (the failure is logged) and the stored data stays. Returns the examples now stored.

Source: docstring of `refresh_examples`, `src/aoc_framework/cache/puzzle.py:192-220`.

| case | given | expected | effects | tests | note |
| ---- | ----- | -------- | ------- | ----- | ---- |
| replaces_supplied | a page with some parts | exactly those parts are replaced | file | test_refresh_examples_replaces_exactly_the_parts_the_page_supplies | happy |
| returns_stored | any | the examples now stored are returned, including parts the page did not supply | none | test_refresh_examples_replaces_exactly_the_parts_the_page_supplies | happy |
| one_request | any | the page is requested once | one request | test_refresh_examples_requests_the_page_once | edge |
| adds_part_two | an account that solved part one | part two is added | file | test_refresh_examples_adds_part_two_for_an_account_that_solved_part_one | edge |
| other_files | any | other private files are left alone | none | test_refresh_examples_leaves_other_private_files_alone | boundary |
| dependency_request_page_propagates | the request fails | the stored examples stay | none | test_a_failed_request_leaves_the_stored_examples_untouched | error |
| dependency_write_shared_examples_propagates | the examples file cannot be written | the `OSError` propagates and the stored examples stay | none | test_a_failed_examples_write_raises_and_leaves_the_stored_examples | error |
| dependency_example_parser_swallowed | the parser fails | the stored examples stay | none | test_a_parser_failure_leaves_the_stored_examples_untouched | error |
| unchanged | an unchanged extraction | the file is not rewritten | none | test_an_unchanged_extraction_does_not_rewrite_the_file | edge |
