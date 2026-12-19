# `src/aoc_framework/site/errors.py`

Every error derives from `SiteError`, itself a `UserError`, so its keyword arguments are kept and it survives pickling. Messages state the cause and the fix and never show a token or a submitted answer; a value that is passed in is shortened (see `behavior/src/aoc_framework/users/errors.md` for `shorten`).

## `SECONDS_PER_MINUTE` `(constant)`

Source: `src/aoc_framework/site/errors.py:21`.

| case | expected | tests | note |
| ---- | -------- | ----- | ---- |
| value | `60` seconds | test_the_remaining_time_is_shown_in_its_largest_units | boundary |

## `SECONDS_PER_HOUR` `(constant)`

Source: `src/aoc_framework/site/errors.py:22`.

| case | expected | tests | note |
| ---- | -------- | ----- | ---- |
| value | `3600` seconds | test_the_remaining_time_is_shown_in_its_largest_units | boundary |

## `SECONDS_PER_DAY` `(constant)`

Source: `src/aoc_framework/site/errors.py:23`.

| case | expected | tests | note |
| ---- | -------- | ----- | ---- |
| value | `86400` seconds | test_the_remaining_time_is_shown_in_its_largest_units | boundary |

## `NUMBER_RULE` `(constant)`

Source: `src/aoc_framework/site/errors.py:24-26`.

| case | expected | tests | note |
| ---- | -------- | ----- | ---- |
| value | "a finite number of seconds that is not negative (a boolean is not accepted)" | test_each_message_states_the_cause_and_the_fix | boundary |

## `CONTACT_RULE` `(constant)`

Source: `src/aoc_framework/site/errors.py:27-30`.

| case | expected | tests | note |
| ---- | -------- | ----- | ---- |
| value | the contact rule: an address with no space, parenthesis, quote or comma, or an empty text for none | test_each_message_states_the_cause_and_the_fix | boundary |

## `format_remaining(remaining)`

Shows a time in its largest units, rounded up to whole seconds, never negative.

Source: docstring of `format_remaining`, `src/aoc_framework/site/errors.py:33-53`.

| case | given | expected | tests | note |
| ---- | ----- | -------- | ----- | ---- |
| seconds | 45 seconds | `45 s` | test_the_remaining_time_is_shown_in_its_largest_units | happy |
| minutes | 90 seconds | `1 min 30 s` | test_the_remaining_time_is_shown_in_its_largest_units | happy |
| hours | 2 h 5 min | `2 h 05 min 00 s` | test_the_remaining_time_is_shown_in_its_largest_units | happy |
| days | 3 d 4 h 5 min 6 s | `3 d 04 h 05 min 06 s` | test_the_remaining_time_is_shown_in_its_largest_units | happy |
| below_a_minute | 59 seconds | `59 s` | test_the_remaining_time_is_shown_in_its_largest_units | boundary |
| exactly_a_minute | 60 seconds | `1 min 00 s` | test_the_remaining_time_is_shown_in_its_largest_units | boundary |
| below_an_hour | 3599 seconds | `59 min 59 s` | test_the_remaining_time_is_shown_in_its_largest_units | boundary |
| exactly_an_hour | 3600 seconds | `1 h 00 min 00 s` | test_the_remaining_time_is_shown_in_its_largest_units | boundary |
| below_a_day | 86399 seconds | `23 h 59 min 59 s` | test_the_remaining_time_is_shown_in_its_largest_units | boundary |
| exactly_a_day | 86400 seconds | `1 d 00 h 00 min 00 s` | test_the_remaining_time_is_shown_in_its_largest_units | boundary |
| rounded_up | a fraction of a second | rounded up to a whole second | test_the_remaining_time_is_shown_in_its_largest_units | edge |
| negative | a negative time | `0 s` | test_a_negative_remaining_time_is_shown_as_zero | boundary |

## `SiteError(message, details)`

The base class of all site errors.

Source: `src/aoc_framework/site/errors.py:56-57`.

| case | given | expected | tests | note |
| ---- | ----- | -------- | ----- | ---- |
| hierarchy | each error class | it is a `SiteError` and a `UserError` | test_each_error_is_a_site_error_and_a_user_error | boundary |
| pickle | each error | it survives pickling with its message | test_each_error_survives_pickling_with_its_message | edge |
| exports | the module | it exports every error | test_the_module_exports_every_error | boundary |

## `InvalidSettingError(setting, value)`

A setting was given an unacceptable value. The message names the setting, shows the value shortened and states the rule: the contact rule for `contact_email`, the number rule otherwise. Attributes: `setting`, `value`.

Source: docstring of `InvalidSettingError`, `src/aoc_framework/site/errors.py:60-79`.

| case | given | expected | tests | note |
| ---- | ----- | -------- | ----- | ---- |
| number_setting | a number setting and a bad value | "Invalid value `<value, shortened>` for the setting `<setting>`: it must be a finite number of seconds that is not negative (a boolean is not accepted). Give a valid value, or remove the entry to use the default." | test_each_message_states_the_cause_and_the_fix | error |
| contact_setting | `contact_email` and a bad value | "Invalid value `<value, shortened>` for the setting contact_email: it must be an email address such as name@example.org with no space, parenthesis, quote or comma, or an empty text for no contact. Give a valid value, or remove the entry to use the default." | test_each_message_states_the_cause_and_the_fix | error |
| token_like_value | a token-like value | it is never shown in full | test_a_token_like_setting_value_is_never_shown_in_full | boundary |

## `SettingsFileDamagedError(path)`

A settings file is damaged and was not changed; the message names the file and the fix (`repair_settings`, or delete the file). Attribute: `path`.

Source: docstring of `SettingsFileDamagedError`, `src/aoc_framework/site/errors.py:82-99`.

| case | given | expected | tests | note |
| ---- | ----- | -------- | ----- | ---- |
| message | a path | "The settings file `<path>` is damaged (empty, not valid JSON, or not a JSON object), so it was not changed. Run repair_settings to repair it (a backup of the damaged file is kept), or delete the file so that it is created again with the defaults." | test_each_message_states_the_cause_and_the_fix | error |

## `PuzzleNotUnlockedError(year, day, remaining)`

A puzzle that has not opened was requested; the message names the puzzle and the time left, and says no request was made. Attributes: `year`, `day`, `remaining`.

Source: docstring of `PuzzleNotUnlockedError`, `src/aoc_framework/site/errors.py:102-122`.

| case | given | expected | tests | note |
| ---- | ----- | -------- | ----- | ---- |
| message | year, day, time | "Puzzle `<year>` day `<day, two digits>` has not opened yet; it opens in `<remaining, as format_remaining shows it>` (midnight New York time). No request was made; try again after that." | test_each_message_states_the_cause_and_the_fix | error |
| attributes | the error | `remaining` is exposed | test_the_wait_errors_expose_their_remaining_time | happy |

## `SubmissionTooSoonError(remaining, limit)`

The site asks for a wait that does not fit in the limit. Attributes: `remaining`, `limit`.

Source: docstring of `SubmissionTooSoonError`, `src/aoc_framework/site/errors.py:125-144`.

| case | given | expected | tests | note |
| ---- | ----- | -------- | ----- | ---- |
| message | remaining and limit | "The site asks for `<remaining>` seconds before the next answer, which does not fit in the wait limit of `<limit>` seconds; no more waiting was done. Wait that long and submit again, or raise the limit with set_wait_limit." (numbers written with `:g`) | test_each_message_states_the_cause_and_the_fix | error |
| attributes | the error | both are exposed | test_the_wait_errors_expose_their_remaining_time | happy |

## `SubmissionRejectedError(reason)`

A value was refused before anything was sent; the message never holds the value. Attribute: `reason`.

Source: docstring of `SubmissionRejectedError`, `src/aoc_framework/site/errors.py:147-161`.

| case | given | expected | tests | note |
| ---- | ----- | -------- | ----- | ---- |
| message | a reason | "Answer not submitted: `<reason>`; nothing was sent to the site." | test_each_message_states_the_cause_and_the_fix | error |
| long_reason | a long reason | it stays out of the attributes message | test_a_long_rejection_reason_value_is_kept_out_of_the_attributes_message | edge |

## `SubmissionRequestError(status, reason="")`

A submission failed before the site could judge it. With no status the connection failed and the reason (or "no reply") is named; otherwise the HTTP status is. Attributes: `status`, `reason`.

Source: docstring of `SubmissionRequestError`, `src/aoc_framework/site/errors.py:164-186`.

| case | given | expected | tests | note |
| ---- | ----- | -------- | ----- | ---- |
| status | an HTTP status | "The site answered the submission with HTTP status `<status>`; the answer was not judged and nothing was recorded. Try again later." | test_the_request_error_exposes_status_and_reason | error |
| connection_failed | no status and a reason | "The submission could not reach the site (`<reason>`); the answer was not judged and nothing was recorded. Try again later." | test_the_request_error_exposes_status_and_reason | error |
| no_reply | no status, no reason | "The submission could not reach the site (no reply); the answer was not judged and nothing was recorded. Try again later." | test_a_failed_connection_without_a_reason_says_no_reply | edge |

## `ProjectIdentityError(source, reason)`

The package name or version cannot be used in the identification. Attributes: `source`, `reason`.

Source: docstring of `ProjectIdentityError`, `src/aoc_framework/site/errors.py:189-206`.

| case | given | expected | tests | note |
| ---- | ----- | -------- | ----- | ---- |
| message | source and reason | "The name or version carried by `<source>` cannot be used in the identification sent to the site: `<reason>`." | test_each_message_states_the_cause_and_the_fix | error |
| raised_for_bad_version | an unusable version | the identity error | test_an_unusable_package_version_gives_the_identity_error | happy |
