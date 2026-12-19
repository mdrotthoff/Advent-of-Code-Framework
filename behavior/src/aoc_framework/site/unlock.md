# `src/aoc_framework/site/unlock.py`

A puzzle opens at midnight New York time of its December day. A locked puzzle is never requested: `require_unlocked` fails first. The site's own reply stays authoritative; the owner's clock is never corrected.

## `NO_TIME` `(constant)`

Source: `src/aoc_framework/site/unlock.py:19`.

| case | expected | tests | note |
| ---- | -------- | ----- | ---- |
| value | a zero time difference | test_the_exact_opening_instant_counts_as_open | boundary |

## `opening_moment(year, day)`

Source: docstring of `opening_moment`, `src/aoc_framework/site/unlock.py:30-44`.

| case | given | expected | tests | note |
| ---- | ----- | -------- | ----- | ---- |
| midnight_new_york | a valid date | midnight of the December day in America/New_York, timezone-aware | test_a_puzzle_opens_at_midnight_new_york_time_of_its_december_day | happy |
| dependency_validate_puzzle_date_propagates | an invalid year or day | `InvalidPuzzleDateError` from the cache layout propagates, the year checked first | test_an_invalid_year_is_refused_before_anything_else, test_an_invalid_day_is_refused | error |

## `time_until_unlock(year, day, now=None)`

Source: docstring of `time_until_unlock`, `src/aoc_framework/site/unlock.py:47-70`.

| case | given | expected | tests | note |
| ---- | ----- | -------- | ----- | ---- |
| exact_difference | a moment before opening | the exact difference | test_the_remaining_time_is_the_exact_difference | happy |
| at_opening | the opening instant | zero | test_the_exact_opening_instant_counts_as_open | boundary |
| long_open | long after opening | zero | test_a_long_open_puzzle_has_nothing_remaining | edge |
| other_zone | `now` in another zone | compared as the same instant | test_a_moment_given_in_another_zone_is_compared_as_the_same_instant | edge |
| default_now | no `now` | the current time | test_by_default_now_is_the_current_time | edge |
| naive_now | a naive `now` | `ValueError` with the message "now must be timezone-aware" | test_a_naive_now_is_refused | error |
| never_negative | any | never negative and matches `is_unlocked` | test_the_remaining_time_is_never_negative_and_matches_is_unlocked | boundary |

## `is_unlocked(year, day, now=None)`

Source: docstring of `is_unlocked`, `src/aoc_framework/site/unlock.py:73-84`.

| case | given | expected | tests | note |
| ---- | ----- | -------- | ----- | ---- |
| opening_instant | the opening instant | `True` | test_the_exact_opening_instant_counts_as_open | boundary |
| around_opening | one second before, at, after | agrees with the puzzle | test_the_puzzle_agrees_with_the_module_one_second_before_at_and_after_opening | edge |
| agrees | any | agrees with `time_until_unlock` | test_the_remaining_time_is_never_negative_and_matches_is_unlocked | boundary |

## `require_unlocked(year, day, now=None)`

Source: docstring of `require_unlocked`, `src/aoc_framework/site/unlock.py:87-102`.

| case | given | expected | tests | note |
| ---- | ----- | -------- | ----- | ---- |
| locked | a puzzle that has not opened | `PuzzleNotUnlockedError` naming the puzzle and the time left | test_require_unlocked_names_the_puzzle_and_the_remaining_time | error |
| open | an open puzzle | silent | test_require_unlocked_is_silent_for_an_open_puzzle | happy |
