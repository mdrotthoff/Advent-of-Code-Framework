# `src/aoc_framework/cache/errors.py`

Every error derives from `CacheError`, itself a `UserError`, so its keyword arguments are kept and it survives pickling. Messages state the cause and the fix, quote no page text and never show a token; an account id is shortened first (see `behavior/src/aoc_framework/users/errors.md` for `shorten`).

## `YEAR_RULE`, `DAY_RULE` `(constant)`

Source: `src/aoc_framework/cache/errors.py:18-19`.

| case | expected | tests | note |
| ---- | -------- | ----- | ---- |
| YEAR_RULE | "a year is an integer of 2015 or later (a bool is not accepted)" | test_each_error_states_the_cause_and_the_fix | boundary |
| DAY_RULE | "a day is an integer from 1 to 25 (a bool is not accepted)" | test_each_error_states_the_cause_and_the_fix | boundary |

## `CacheError(message, details)`

The base class of all page-cache errors.

Source: `src/aoc_framework/cache/errors.py:22-23`.

| case | given | expected | tests | note |
| ---- | ----- | -------- | ----- | ---- |
| message_and_details | a message and details | `str(error)` is the message; it is an `Exception` | test_the_base_class_takes_a_message_and_details | happy |
| pickle | any subclass | it survives a pickle round trip, also in a child process | test_every_error_survives_a_pickle_round_trip, test_errors_pickled_in_a_child_process_arrive_with_the_same_text | edge |
| subclasses | each of the six error classes | it is a `CacheError` | test_every_error_is_a_cache_error | boundary |
| exports | the module | the six error names exist | test_the_module_exports_exactly_the_documented_names | boundary |

## `InvalidPuzzleDateError(field, value)`

A year or day outside the range Advent of Code uses.

Source: docstring of `InvalidPuzzleDateError`, `src/aoc_framework/cache/errors.py:26-42`.

| case | field | value | expected message | tests | note |
| ---- | ----- | ----- | ---------------- | ----- | ---- |
| year_too_early | `year` | `2014` | names the field, the value, "integer" and "2015 or later" | test_each_error_states_the_cause_and_the_fix | error |
| day_too_large | `day` | `26` | names the field, the value, "integer" and "1 to 25" | test_each_error_states_the_cause_and_the_fix | error |
| bool_value | `year` | `True` | names "True" and says a bool is not accepted | test_each_error_states_the_cause_and_the_fix | edge |
| long_value | any | a value whose representation is over 24 characters | the value is shown shortened | test_a_long_rejected_value_is_shown_shortened | edge |

## `InvalidAccountIdError(account_id)`

An account id that is not digits only.

Source: docstring of `InvalidAccountIdError`, `src/aoc_framework/cache/errors.py:45-59`.

| case | account_id | expected message | tests | note |
| ---- | ---------- | ---------------- | ----- | ---- |
| not_digits | `../x` | shows it, says "digits only" and points to `list_users` | test_each_error_states_the_cause_and_the_fix | error |
| short_id | `12a` | shown whole | test_a_short_account_id_is_shown_whole | boundary |
| long_id | a 32-character made-up value | only the first 24 characters and `...` are shown, never the whole value | test_a_long_account_id_is_shortened_so_a_token_never_appears_in_full | edge |

## `CacheDirectoryError(folder, reason)`

A cache folder that could not be created.

Source: docstring of `CacheDirectoryError`, `src/aoc_framework/cache/errors.py:62-79`.

| case | folder | reason | expected message | tests | note |
| ---- | ------ | ------ | ---------------- | ----- | ---- |
| text_folder | `/data/111/2025` | `Permission denied` | names the folder and the reason, says "nothing was changed" and that the parent must be writable | test_each_error_states_the_cause_and_the_fix | error |
| path_folder | a `Path` | any | the path is stored as text in the details | test_a_folder_given_as_a_path_is_kept_as_text_in_the_details | edge |

## `PageNotRecognisedError(year, day)`

A puzzle page with no readable title or puzzle text.

Source: docstring of `PageNotRecognisedError`, `src/aoc_framework/cache/errors.py:82-98`.

| case | year | day | expected message | tests | note |
| ---- | ---- | --- | ---------------- | ----- | ---- |
| unreadable_page | `2025` | `1` | names the year and "day 01", says nothing was cached and that the page cleaning needs an update; never quotes page text | test_each_error_states_the_cause_and_the_fix | error |

## `InitialPageUnavailableError(year, day)`

The initial page cannot be refreshed because the account already solved part one.

Source: docstring of `InitialPageUnavailableError`, `src/aoc_framework/cache/errors.py:101-118`.

| case | year | day | expected message | tests | note |
| ---- | ---- | --- | ---------------- | ----- | ---- |
| already_solved | `2025` | `1` | names the year and "day 01", says the account "already solved part one" and the shared page "was not changed" | test_each_error_states_the_cause_and_the_fix | error |
