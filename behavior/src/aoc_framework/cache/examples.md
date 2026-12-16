# `src/aoc_framework/cache/examples.py`

The shared example store: one JSON file per puzzle, shared by every account, holding only example inputs and expected answers for part `a` and part `b`. It never holds page text, an account's real input or answer, a name, an id or a token, and `Example.extra` is not stored. A file that does not have exactly the expected shape counts as missing.

## `VERSION`, `PARTS` `(constant)`

Source: `src/aoc_framework/cache/examples.py:31-32`.

| case | expected | tests | note |
| ---- | -------- | ----- | ---- |
| VERSION | `1`: any other version is not trusted | test_a_damaged_file_reads_as_none_with_a_warning_that_quotes_no_content | boundary |
| PARTS | `("a", "b")`: any other part name is not trusted | test_a_damaged_file_reads_as_none_with_a_warning_that_quotes_no_content | boundary |

## `Entry`, `SharedExamples` (typed dictionaries)

`Entry` holds `input_data` and `answer` (text or `None`); `SharedExamples` holds `version` and `parts`. No behavior of their own.

Source: `src/aoc_framework/cache/examples.py:35-46`.

| case | expected | tests | note |
| ---- | -------- | ----- | ---- |
| types_only | No behavior to document: typed dictionaries | test_what_is_written_reads_back_identically | boundary |

## `empty_examples()`

Returns a value with no part stored: `{"version": 1, "parts": {}}`.

Source: `src/aoc_framework/cache/examples.py:49-51`.

| case | given | expected | tests | note |
| ---- | ----- | -------- | ----- | ---- |
| empty | nothing | the version and an empty `parts` | test_from_no_examples_supplies_no_part | boundary |

## `read_shared_examples(path)`

Reads a shared example file; the private `_is_entry` and `_is_valid` decide whether the content has exactly the documented shape.

Source: docstring of `read_shared_examples`, `src/aoc_framework/cache/examples.py:81-100`.

| case | given | expected | effects | tests | note |
| ---- | ----- | -------- | ------- | ----- | ---- |
| valid_file | a well-formed file | the stored data | none | test_a_valid_file_reads_back | happy |
| missing_file | no file | `None` | no warning | test_a_missing_file_reads_as_none_without_a_warning | boundary |
| damaged_file | a file that is not JSON, not UTF-8, or has a wrong shape (version not 1 or not an int, no parts, parts not an object, an unknown part, a part not a list, an entry without text input, an answer that is neither text nor `None`, or no answer) | `None` | a warning that names the file and quotes no content | test_a_damaged_file_reads_as_none_with_a_warning_that_quotes_no_content | error |
| damaged_is_rebuilt | a damaged shared file and a later fetch | the file is rebuilt | file rewritten | test_a_damaged_shared_file_is_rebuilt | edge |
| unreadable_file | a file that exists but cannot be read (`OSError`) | `None` with the same warning | none | test_a_file_that_cannot_be_read_reads_as_none_with_a_warning | error |

## `from_examples(examples)`

Splits the example parser's output into stored parts: an example with an `answer_a` goes to `a`, one with an `answer_b` to `b` (both if both are set), one with neither is kept under `a` with a null answer; `extra` is dropped.

Source: docstring of `from_examples`, `src/aoc_framework/cache/examples.py:103-126`.

| case | given | expected | tests | note |
| ---- | ----- | -------- | ----- | ---- |
| split_by_part | examples with `answer_a`, `answer_b`, both and neither | the entries are split as above and `extra` is dropped | test_from_examples_splits_by_part_drops_extra_and_keeps_answerless_under_a | happy |
| none_given | an empty list | no part is present | test_from_no_examples_supplies_no_part | boundary |

## `merge_parts(stored, extracted)` and `replace_parts(stored, extracted)`

`merge_parts` adds the parts that are not stored yet and never replaces a stored part; `replace_parts` replaces exactly the parts that `extracted` supplies (an explicit refresh). Both return a new value and leave the arguments unchanged.

Source: docstrings of both functions, `src/aoc_framework/cache/examples.py:129-156`.

| case | given | expected | tests | note |
| ---- | ----- | -------- | ----- | ---- |
| merge_adds | `stored` lacks a part that `extracted` has | the part is added, a stored part stays as stored | test_merge_adds_a_part_that_is_not_stored_and_never_replaces_one | happy |
| replace_replaces | `extracted` supplies a part | exactly the supplied parts are replaced | test_replace_replaces_exactly_the_supplied_parts | happy |
| arguments_unchanged | any | the arguments are not changed | test_merging_and_replacing_leave_their_arguments_unchanged | edge |

## `to_examples(data)`

Rebuilds aocd `Example` tuples, joining entries with the same input, in first-seen order, with `extra=None`.

Source: docstring of `to_examples`, `src/aoc_framework/cache/examples.py:159-175`.

| case | given | expected | tests | note |
| ---- | ----- | -------- | ----- | ---- |
| joined | entries of both parts with the same input | one `Example` per distinct input, in first-seen order | test_to_examples_joins_the_same_input_in_first_seen_order | happy |
| nothing | no parts | an empty list | test_to_examples_of_nothing_is_empty | boundary |

## `write_shared_examples(root, path, data)`

Writes the shared file all-or-nothing, owner-only, with stable formatting (sorted keys, two-space indent, a final newline); every folder from below `root` down to the file is made owner-only.

Source: docstring of `write_shared_examples`, `src/aoc_framework/cache/examples.py:178-189`. `ensure_private_tree` and `write_private_atomic` are dependencies (see `behavior/src/aoc_framework/private_files.md`).

| case | given | expected | effects | tests | note |
| ---- | ----- | -------- | ------- | ----- | ---- |
| private_sorted_file | data | a private file with sorted keys, a final newline and private folders | file and folders written | test_write_makes_a_private_sorted_file_with_a_newline_and_private_folders | happy |
| round_trip | written data | reads back identically | none | test_what_is_written_reads_back_identically | edge |
| failed_write | the write fails | the old file stays | none | test_a_failed_write_leaves_the_old_file | error |
| two_threads | two threads write one file | one valid file is left | file written | test_two_threads_writing_one_file_leave_one_valid_file | edge |

## Sharing between accounts (module level)

How the store behaves when accounts of one owner use it through `CachedPuzzle`.

Source: `src/aoc_framework/cache/examples.py:1-11`.

| case | given | expected | effects | tests | note |
| ---- | ----- | -------- | ------- | ----- | ---- |
| first_writes_second_reuses | two accounts, one puzzle | the first writes the file, the second reuses it | one file | test_the_first_account_writes_the_file_and_the_second_reuses_it | happy |
| part_two_later | part one stored, part two found later | part two is added, part one stays as stored | file rewritten | test_part_two_is_added_later_and_part_one_stays_as_stored | edge |
| both_parts_stored | both parts stored | no page is read and no parser runs | none | test_with_both_parts_stored_no_page_is_read_and_no_parser_runs | edge |
| later_differs | a later extraction differs | nothing changes | none | test_a_later_differing_extraction_changes_nothing | edge |
| no_own_solved_page | an account has no solved page of its own | it never reparses for part two | none | test_an_account_without_its_own_solved_page_never_reparses_for_part_two | edge |
| no_examples | the parser finds no example | nothing is written | none | test_no_example_data_writes_nothing | boundary |
| nothing_private | any use | nothing account-specific reaches the shared folders | none | test_nothing_account_specific_reaches_the_shared_folders | boundary |
