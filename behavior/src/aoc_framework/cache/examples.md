# `src/aoc_framework/cache/examples.py`

The shared example store: one JSON file per puzzle, shared by every account, holding only example inputs and expected answers for part `a` and part `b`. It never holds page text, an account's real input or answer, a name, an id or a token, and `Example.extra` is not stored. A file that does not have exactly the expected shape counts as missing.

## `VERSION` `(constant)`

Source: `src/aoc_framework/cache/examples.py:31`.

| case | expected | tests | note |
| ---- | -------- | ----- | ---- |
| value | `1`: any other version is not trusted | test_a_damaged_file_reads_as_none_with_a_warning_that_quotes_no_content | boundary |

## `PARTS` `(constant)`

Source: `src/aoc_framework/cache/examples.py:32`.

| case | expected | tests | note |
| ---- | -------- | ----- | ---- |
| value | `("a", "b")`: any other part name is not trusted | test_a_damaged_file_reads_as_none_with_a_warning_that_quotes_no_content | boundary |

## `Entry`

Source: `src/aoc_framework/cache/examples.py:35-39`.

A typed dictionary for the stored part of one example: `input_data` and `answer` (text or `None`). No behavior of its own; `test_what_is_written_reads_back_identically` shows it round-tripping.

## `SharedExamples`

Source: `src/aoc_framework/cache/examples.py:42-46`.

A typed dictionary for the shared examples file: `version` and `parts`. No behavior of its own; the readers and writers in this file give its rules.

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
| dependency_read_unreadable_is_none | a file that exists but cannot be read (`OSError`) | `None` with the same warning, no error | none | test_a_file_that_cannot_be_read_reads_as_none_with_a_warning | error |

## `from_examples(examples)`

Splits the example parser's output into stored parts: an example with an `answer_a` goes to `a`, one with an `answer_b` to `b` (both if both are set), one with neither is kept under `a` with a null answer; `extra` is dropped.

Source: docstring of `from_examples`, `src/aoc_framework/cache/examples.py:103-126`.

| case | given | expected | tests | note |
| ---- | ----- | -------- | ----- | ---- |
| answer_a_only | an example with only `answer_a` | one entry under `a`, none under `b` | test_from_examples_splits_by_part_drops_extra_and_keeps_answerless_under_a | happy |
| answer_b_only | an example with only `answer_b` | one entry under `b`, none under `a` | test_from_examples_splits_by_part_drops_extra_and_keeps_answerless_under_a | happy |
| both_answers | an example with both answers | one entry under each part, with the matching answer | test_from_examples_splits_by_part_drops_extra_and_keeps_answerless_under_a | happy |
| no_answer | an example with neither answer | one entry under `a` with a null answer, none under `b` | test_from_examples_splits_by_part_drops_extra_and_keeps_answerless_under_a | edge |
| extra_dropped | an example with `extra` | `extra` is not stored | test_from_examples_splits_by_part_drops_extra_and_keeps_answerless_under_a | boundary |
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
| dependency_write_private_atomic_propagates | the write fails | the error propagates and the old file stays, with no temporary file | none | test_a_failed_write_leaves_the_old_file | error |
| dependency_ensure_private_tree_propagates | the folders cannot be made private | the `OSError` propagates and no file is written | none | test_a_folder_that_cannot_be_made_private_raises_and_writes_nothing | error |
| two_threads | two threads write one file | one valid file is left | file written | test_two_threads_writing_one_file_leave_one_valid_file | edge |
