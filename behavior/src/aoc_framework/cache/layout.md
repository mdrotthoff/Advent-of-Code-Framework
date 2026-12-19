# `src/aoc_framework/cache/layout.py`

Pure functions and values: nothing here reads, creates or resolves a path. The error messages belong to `behavior/src/aoc_framework/cache/errors.md`.

## `MIN_YEAR` `(constant)`

Source: `src/aoc_framework/cache/layout.py:20`.

| case | expected | tests | note |
| ---- | -------- | ----- | ---- |
| value | `2015` | test_the_bounds_are_accepted | boundary |

## `FIRST_DAY` `(constant)`

Source: `src/aoc_framework/cache/layout.py:21`.

| case | expected | tests | note |
| ---- | -------- | ----- | ---- |
| value | `1` and `25` | test_the_bounds_are_accepted | boundary |

## `LAST_DAY` `(constant)`

Source: `src/aoc_framework/cache/layout.py:22`.

| case | expected | tests | note |
| ---- | -------- | ----- | ---- |
| value | `1` and `25` | test_the_bounds_are_accepted | boundary |

## `PROSE_FOLDER` `(constant)`

Source: `src/aoc_framework/cache/layout.py:23`.

| case | expected | tests | note |
| ---- | -------- | ----- | ---- |
| value | `prose` and `examples`, the two shared folders | test_the_shared_paths_need_no_account | boundary |

## `EXAMPLES_FOLDER` `(constant)`

Source: `src/aoc_framework/cache/layout.py:24`.

| case | expected | tests | note |
| ---- | -------- | ----- | ---- |
| value | `prose` and `examples`, the two shared folders | test_the_shared_paths_need_no_account | boundary |

## `validate_puzzle_date(year, day)`

Checks a puzzle's year and day, the year first.

Source: docstring of `validate_puzzle_date`, `src/aoc_framework/cache/layout.py:27-51`.

| case | year | day | expected | tests | note |
| ---- | ---- | --- | -------- | ----- | ---- |
| valid | `2025` | `1` | returns `(2025, 1)` | test_validate_puzzle_date_returns_the_integers | happy |
| bounds | `2015` | `1` and `25` | accepted | test_the_bounds_are_accepted | boundary |
| bad_year | below 2015, not an int, or a bool | `1` | raises `InvalidPuzzleDateError` for the year | test_an_invalid_year_is_rejected | error |
| bad_day | `2025` | 0, 26, not an int, or a bool | raises `InvalidPuzzleDateError` for the day | test_an_invalid_day_is_rejected | error |
| year_first | both invalid | both invalid | the year error is raised | test_the_year_is_checked_before_the_day | edge |

## `shared_initial_page_path(root, year, day)` and `shared_examples_path(root, year, day)`

Where the shared cleaned initial page (`<root>/prose/<year>/<year>_<DD>_prose.0.html`) and the shared example data (`<root>/examples/<year>/<year>_<DD>_examples.json`) are kept. The private `_stem` (`<year>_<DD>`) is folded in.

Source: docstrings of both functions, `src/aoc_framework/cache/layout.py:59-91`.

| case | given | expected | tests | note |
| ---- | ----- | -------- | ----- | ---- |
| documented_paths | a root and a valid date | the documented path, with the day zero-padded to two digits | test_every_valid_puzzle_has_the_documented_paths, test_the_shared_paths_need_no_account | happy |
| validated | an invalid year or day | raises `InvalidPuzzleDateError` | test_the_shared_helpers_validate_too | error |
| pure | any | nothing is created | test_nothing_is_created_by_building_or_validating | edge |

## `PuzzlePaths`

A frozen record of the ten paths the cache uses for one puzzle of one account: `year_dir`, `input`, `answer_a`, `answer_b`, `submit_result`, `solved_page_1`, `solved_page_2`, `initial_page_staging`, `shared_initial_page`, `shared_examples`.

Source: docstring of `PuzzlePaths`, `src/aoc_framework/cache/layout.py:94-120`.

| case | given | expected | tests | note |
| ---- | ----- | -------- | ----- | ---- |
| frozen | an attempt to change a field | the dataclass is frozen | test_the_layout_and_the_paths_are_frozen | boundary |
| positional | the ten fields by position | accepted, in the order above | test_the_parameters_accept_positional_arguments | boundary |

## `CacheLayout(root, account_id)`

The cache layout of one account under one data folder; the account id is checked when the object is built.

Source: docstring of `CacheLayout`, `src/aoc_framework/cache/layout.py:123-176`.

| case | account_id | expected | tests | note |
| ---- | ---------- | -------- | ----- | ---- |
| digits | ASCII digits only | accepted | test_ascii_digits_are_accepted_as_an_account_id | happy |
| not_digits | anything else (a path part, a letter, a non-ASCII digit) | raises `InvalidAccountIdError` | test_an_account_id_that_is_not_ascii_digits_is_rejected | error |
| frozen | an attempt to change a field | the dataclass is frozen | test_the_layout_and_the_paths_are_frozen | boundary |
| positional | `root` and `account_id` by position | accepted | test_the_parameters_accept_positional_arguments | boundary |

## `CacheLayout.for_puzzle(year, day)`

Returns the paths of one puzzle; nothing is created.

Source: docstring of `CacheLayout.for_puzzle`, `src/aoc_framework/cache/layout.py:147-176`.

| case | given | expected | effects | tests | note |
| ---- | ----- | -------- | ------- | ----- | ---- |
| private_paths | a valid date | the private files are directly in `<root>/<account id>/<year>/` under aocd's names (with the prefix `<year>_<DD>`: `<year>_<DD>_input.txt`, `<year>_<DD>a_answer.txt`, `<year>_<DD>b_answer.txt`, `<year>_<DD>_post.json`, `<year>_<DD>_prose.1.html`, `<year>_<DD>_prose.2.html`, and `<year>_<DD>_prose.0.html` for the staging page) | none | test_every_valid_puzzle_has_the_documented_paths, test_the_private_paths_are_directly_in_the_account_year_folder | happy |
| inside_root | any valid account and date | every path stays inside the root and never climbs | none | test_every_path_stays_inside_the_root_and_never_climbs | boundary |
| on_disk | files written at each path | exactly the documented tree appears | files written by the test | test_writing_at_every_path_makes_exactly_the_documented_tree | edge |
| invalid_date | an invalid year or day | raises `InvalidPuzzleDateError` | none | test_an_invalid_year_is_rejected, test_an_invalid_day_is_rejected | error |
| pure | any | nothing is created | none | test_nothing_is_created_by_building_or_validating | edge |
