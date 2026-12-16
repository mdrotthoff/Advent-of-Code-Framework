# `src/aoc_framework/site/errors.py`

Every error derives from `SiteError`, itself a `UserError`, so its keyword arguments are kept and it survives pickling. Messages state the cause and the fix and never show a token or a submitted answer; a value that is passed in is shortened (see `behavior/src/aoc_framework/users/errors.md` for `shorten`).

## `SECONDS_PER_MINUTE`, `SECONDS_PER_HOUR`, `SECONDS_PER_DAY`, `NUMBER_RULE`, `CONTACT_RULE` `(constant)`

Source: `src/aoc_framework/site/errors.py:19-28`.

| case | expected | tests | note |
| ---- | -------- | ----- | ---- |
| time_units | 60, 3600 and 86400 seconds | test_the_remaining_time_is_shown_in_its_largest_units | boundary |
| NUMBER_RULE | "a finite number of seconds that is not negative (a boolean is not accepted)" | test_each_message_states_the_cause_and_the_fix | boundary |
| CONTACT_RULE | the contact rule: an address with no space, parenthesis, quote or comma, or an empty text for none | test_each_message_states_the_cause_and_the_fix | boundary |

## `format_remaining(remaining)`

Shows a time in its largest units, rounded up to whole seconds, never negative.

Source: docstring of `format_remaining`, `src/aoc_framework/site/errors.py:31-51`.

| case | given | expected | tests | note |
| ---- | ----- | -------- | ----- | ---- |
| seconds | 45 seconds | `45 s` | test_the_remaining_time_is_shown_in_its_largest_units | happy |
| minutes | 90 seconds | `1 min 30 s` | test_the_remaining_time_is_shown_in_its_largest_units | happy |
| hours | 2 h 5 min | `2 h 05 min 00 s` | test_the_remaining_time_is_shown_in_its_largest_units | happy |
| days | 3 d 4 h 5 min 6 s | `3 d 04 h 05 min 06 s` | test_the_remaining_time_is_shown_in_its_largest_units | happy |
| rounded_up | a fraction of a second | rounded up to a whole second | test_the_remaining_time_is_shown_in_its_largest_units | edge |
| negative | a negative time | `0 s` | test_a_negative_remaining_time_is_shown_as_zero | boundary |

## `SiteError(message, details)`

The base class of all site errors.

Source: `src/aoc_framework/site/errors.py:54-55`.

| case | given | expected | tests | note |
| ---- | ----- | -------- | ----- | ---- |
| hierarchy | each error class | it is a `SiteError` and a `UserError` | test_each_error_is_a_site_error_and_a_user_error | boundary |
| pickle | each error | it survives pickling with its message | test_each_error_survives_pickling_with_its_message | edge |
| exports | the module | it exports every error | test_the_module_exports_every_error | boundary |

## `InvalidSettingError(setting, value)`

A setting was given an unacceptable value. The message names the setting, shows the value shortened and states the rule: the contact rule for `contact_email`, the number rule otherwise. Attributes: `setting`, `value`.

Source: docstring of `InvalidSettingError`, `src/aoc_framework/site/errors.py:58-77`.

| case | given | expected | tests | note |
| ---- | ----- | -------- | ----- | ---- |
| number_setting | a number setting and a bad value | message names the setting and the number rule | test_each_message_states_the_cause_and_the_fix | error |
| contact_setting | `contact_email` and a bad value | message states the contact rule | test_each_message_states_the_cause_and_the_fix | error |
| token_like_value | a token-like value | it is never shown in full | test_a_token_like_setting_value_is_never_shown_in_full | boundary |
| raised_by_setter | a setter | it raises this error | test_an_invalid_setting_comes_from_a_setter | happy |

## `SettingsFileDamagedError(path)`

A settings file is damaged and was not changed; the message names the file and the fix (`repair_settings`, or delete the file). Attribute: `path`.

Source: docstring of `SettingsFileDamagedError`, `src/aoc_framework/site/errors.py:80-97`.

| case | given | expected | tests | note |
| ---- | ----- | -------- | ----- | ---- |
| message | a path | names the file, says it was not changed, names `repair_settings` | test_each_message_states_the_cause_and_the_fix | error |
| raised_by_setter | a damaged file and a setter | the error is raised and the file is left alone | test_a_damaged_settings_file_comes_from_a_setter_and_is_left_alone | happy |

## `PuzzleNotUnlockedError(year, day, remaining)`

A puzzle that has not opened was requested; the message names the puzzle and the time left, and says no request was made. Attributes: `year`, `day`, `remaining`.

Source: docstring of `PuzzleNotUnlockedError`, `src/aoc_framework/site/errors.py:100-120`.

| case | given | expected | tests | note |
| ---- | ----- | -------- | ----- | ---- |
| message | year, day, time | "Puzzle YYYY day DD has not opened yet; it opens in …" | test_each_message_states_the_cause_and_the_fix | error |
| attributes | the error | `remaining` is exposed | test_the_wait_errors_expose_their_remaining_time | happy |
| raised_by_guard | the guard | it names the time left | test_a_locked_puzzle_comes_from_the_guard_naming_the_time_left | happy |

## `SubmissionTooSoonError(remaining, limit)`

The site asks for a wait that does not fit in the limit. Attributes: `remaining`, `limit`.

Source: docstring of `SubmissionTooSoonError`, `src/aoc_framework/site/errors.py:123-142`.

| case | given | expected | tests | note |
| ---- | ----- | -------- | ----- | ---- |
| message | remaining and limit | states both and the fix `set_wait_limit` | test_each_message_states_the_cause_and_the_fix | error |
| attributes | the error | both are exposed | test_the_wait_errors_expose_their_remaining_time | happy |
| raised_by_flow | a too-soon reply | it carries the wait and the limit | test_too_soon_comes_from_the_flow_with_the_wait_and_the_limit | happy |

## `SubmissionRejectedError(reason)`

A value was refused before anything was sent; the message never holds the value. Attribute: `reason`.

Source: docstring of `SubmissionRejectedError`, `src/aoc_framework/site/errors.py:145-159`.

| case | given | expected | tests | note |
| ---- | ----- | -------- | ----- | ---- |
| message | a reason | "Answer not submitted: …; nothing was sent to the site." | test_each_message_states_the_cause_and_the_fix | error |
| long_reason | a long reason | it stays out of the attributes message | test_a_long_rejection_reason_value_is_kept_out_of_the_attributes_message | edge |
| raised_by_flow | a bad value | raised before any request | test_a_rejected_value_comes_from_the_flow_before_any_request | happy |

## `SubmissionRequestError(status, reason="")`

A submission failed before the site could judge it. With no status the connection failed and the reason (or "no reply") is named; otherwise the HTTP status is. Attributes: `status`, `reason`.

Source: docstring of `SubmissionRequestError`, `src/aoc_framework/site/errors.py:162-184`.

| case | given | expected | tests | note |
| ---- | ----- | -------- | ----- | ---- |
| status | an HTTP status | the message names it | test_the_request_error_exposes_status_and_reason | error |
| connection_failed | no status and a reason | the message names the reason | test_the_request_error_exposes_status_and_reason | error |
| no_reply | no status, no reason | "no reply" | test_a_failed_connection_without_a_reason_says_no_reply | edge |
| raised_by_flow | a failed request | nothing is recorded | test_a_failed_request_comes_from_the_flow_and_records_nothing | happy |

## `ProjectIdentityError(source, reason)`

The package name or version cannot be used in the identification. Attributes: `source`, `reason`.

Source: docstring of `ProjectIdentityError`, `src/aoc_framework/site/errors.py:187-204`.

| case | given | expected | tests | note |
| ---- | ----- | -------- | ----- | ---- |
| message | source and reason | names the source and the problem | test_each_message_states_the_cause_and_the_fix | error |
| raised_for_bad_version | an unusable version | the identity error | test_an_unusable_package_version_gives_the_identity_error | happy |
