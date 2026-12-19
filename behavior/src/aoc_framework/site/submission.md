# `src/aoc_framework/site/submission.py`

The parts of submitting an answer that need no network, no file and no clock: the result types, the checks on the part and the value, the classification of the site's reply, the parsing of a "too soon" wait, and the rules that decide from the local result memory whether a request is needed. The flow that uses them is `CachedPuzzle.submit_answer` (see `behavior/src/aoc_framework/cache/puzzle.md`). Nothing here prints or logs, and no message built here contains the submitted value.

## `TOO_SOON` `(constant)`

Source: `src/aoc_framework/site/submission.py:31`.

| case | expected | tests | note |
| ---- | -------- | ----- | ---- |
| value | `"too_soon"`, a reply that is a wait and not a result | test_each_reply_is_exactly_one_outcome | boundary |

## `WAIT_MARGIN` `(constant)`

Source: `src/aoc_framework/site/submission.py:47`.

| case | expected | tests | note |
| ---- | -------- | ----- | ---- |
| value | one second added to a wait the site asks for | test_a_wait_is_planned_with_a_margin_and_only_within_the_limit | boundary |

## `JUDGED` `(constant)`

Source: `src/aoc_framework/site/submission.py:66-74`.

| case | expected | tests | note |
| ---- | -------- | ----- | ---- |
| value | correct, the three wrong kinds and already-solved are the only kinds written to the memory | test_only_the_judged_kinds_are_recorded | boundary |

## `SubmitKind`

What a submission came to: `correct`, `wrong_too_high`, `wrong_too_low`, `wrong`, `already_solved`, `known_right`, `known_wrong`, `not_open`, `unrecognised`.

Source: docstring of `SubmitKind`, `src/aoc_framework/site/submission.py:51-62`.

| case | given | expected | tests | note |
| ---- | ----- | -------- | ----- | ---- |
| values | each member | its text value as listed | test_each_reply_is_exactly_one_outcome | boundary |

## `SubmitResult(kind, part, message, previous=None, second_star=None, stars_missing=None)`

The outcome of one submission; a frozen value.

Source: docstring of `SubmitResult`, `src/aoc_framework/site/submission.py:77-95`.

| case | given | expected | tests | note |
| ---- | ----- | -------- | ----- | ---- |
| frozen_fields | a result | frozen, with the documented fields | test_a_result_is_frozen_and_has_the_documented_fields | happy |

## `normalise_part(part)`

Turns `a`, `b`, `A`, `B`, `"1"`, `"2"`, `1` or `2` into `"a"` or `"b"`; anything else (a bool included) raises `SubmissionRejectedError`, with a long value shortened in the reason.

Source: docstring of `normalise_part`, `src/aoc_framework/site/submission.py:98-118`.

| case | given | expected | tests | note |
| ---- | ----- | -------- | ----- | ---- |
| accepted_forms | the forms above | `"a"` or `"b"` | test_the_part_forms_that_are_accepted | happy |
| refused | any other part | `SubmissionRejectedError` without repeating a long value | test_every_other_part_is_refused_without_repeating_a_long_value | error |

## `normalise_value(value)`

Turns the answer into the text that is posted, as aocd does, without logging; a non-answer or a value that cannot be turned into text raises `SubmissionRejectedError` and the reason never quotes the value.

Source: docstring of `normalise_value`, `src/aoc_framework/site/submission.py:121-141`.

| case | given | expected | tests | note |
| ---- | ----- | -------- | ----- | ---- |
| converted | numbers and bytes | the text that is posted | test_values_are_turned_into_the_text_that_is_posted | happy |
| refused | empty, `None`, `"None"`, an uncoercible value | `SubmissionRejectedError` | test_non_answers_and_uncoercible_values_are_refused | error |
| dependency_coerce_converted | a value aocd cannot turn into text | `SubmissionRejectedError`, naming the type and not the value | test_non_answers_and_uncoercible_values_are_refused | error |
| no_log | any value | nothing is logged | test_coercing_a_value_logs_nothing_so_the_answer_never_reaches_a_log | boundary |

## `refuse_part_one_repeat(part, value, part_one_answer)`

Refuses a part-two answer equal to the known part-one answer.

Source: docstring of `refuse_part_one_repeat`, `src/aoc_framework/site/submission.py:144-157`.

| case | given | expected | tests | note |
| ---- | ----- | -------- | ----- | ---- |
| repeat | part `b`, value equal to the known part-one answer | `SubmissionRejectedError` | test_a_part_two_value_equal_to_the_part_one_answer_is_refused | error |
| other | any other combination | not refused | test_other_combinations_are_not_refused | happy |

## `classify_reply(message, part, part_one_known)`

Reads the site's reply in the order aocd tests it: right or finished is `correct`; "already complete" is `already_solved` for part `a`, and for part `b` only when part one is known, else `not_open`; "not the right answer" is too high, too low or plain wrong by its hint; "too recently" is `TOO_SOON`; anything else is `unrecognised`.

Source: docstring of `classify_reply` and `_wrong_kind`, `src/aoc_framework/site/submission.py:160-193`.

| case | given | expected | tests | note |
| ---- | ----- | -------- | ----- | ---- |
| correct_right | `That's the right answer`, any part | `correct` | test_each_reply_is_exactly_one_outcome | happy |
| correct_finished | `You've finished every puzzle `, part `b` | `correct` | test_each_reply_is_exactly_one_outcome | edge |
| already_solved_part_a | `Did you already complete it`, part `a`, part one known or not | `already_solved` | test_each_reply_is_exactly_one_outcome | edge |
| already_solved_part_b | the same wording, part `b`, part one known | `already_solved` | test_each_reply_is_exactly_one_outcome | edge |
| not_open_part_b | the same wording, part `b`, part one not known | `not_open` | test_each_reply_is_exactly_one_outcome | boundary |
| wrong_too_high | `That's not the right answer` with `your answer is too high` | `wrong_too_high` | test_each_reply_is_exactly_one_outcome | happy |
| wrong_too_low | `That's not the right answer` with `your answer is too low` | `wrong_too_low` | test_each_reply_is_exactly_one_outcome | happy |
| wrong_plain | `That's not the right answer` with no hint | `wrong` | test_each_reply_is_exactly_one_outcome | happy |
| too_soon | `You gave an answer too recently`, with or without a wait | `TOO_SOON` (a wait, not a result) | test_each_reply_is_exactly_one_outcome | edge |
| from_site_text | every reply body of the fake site | classified from the response text | test_every_reply_body_of_the_fake_site_is_classified_from_the_response_text | happy |
| no_key_phrase | text without a key phrase | `unrecognised` | test_text_without_a_key_phrase_is_unrecognised | edge |

## `parse_wait(message)`

Reads the seconds a "too soon" reply asks for: `Ns` or `Mm Ns`; `None` unless the text holds exactly one wait.

Source: docstring of `parse_wait`, `src/aoc_framework/site/submission.py:196-209`.

| case | given | expected | tests | note |
| ---- | ----- | -------- | ----- | ---- |
| seconds | a wait in seconds and minutes | the total seconds | test_the_wait_is_read_in_seconds | happy |
| round_trip | any wait | round-trips | test_any_wait_round_trips | edge |
| none_or_many | no wait or several | `None` | test_the_wait_is_read_in_seconds | edge |

## `plan_wait(wait, waited, limit)`

Decides whether a call may wait out a "too soon" reply: one second of margin is added and the whole counts against the limit; returns the seconds to sleep, or `None` when waiting would pass the limit (a total exactly equal to the limit is allowed).

Source: docstring of `plan_wait`, `src/aoc_framework/site/submission.py:212-228`.

| case | given | expected | tests | note |
| ---- | ----- | -------- | ----- | ---- |
| within_limit | a wait that fits | wait plus the margin | test_a_wait_is_planned_with_a_margin_and_only_within_the_limit | happy |
| never_past | any inputs | a planned total never passes the limit | test_a_planned_total_never_passes_the_limit | boundary |
| exact_limit | a total equal to the limit | allowed | test_a_wait_is_planned_with_a_margin_and_only_within_the_limit | boundary |
| just_over_limit | wait 59 after 61 already waited, limit 120 | `None` | test_a_wait_is_planned_with_a_margin_and_only_within_the_limit | boundary |

## `decide_from_memory(part, value, results, known_answer)`

Decides from the local memory whether the site need not be asked: an answer file for the part decides first (`known_right` or `known_wrong`, previous `correct`); then each earlier record of the part in order: an earlier right answer makes any other value known-wrong; a too-high or too-low hint makes a higher, lower or non-numeric value known-wrong; an identical earlier value is known right or wrong with the earlier outcome in `previous`; records of too-soon or wrong-level replies, of other parts and damaged records are skipped. `None` means the site has to be asked.

Source: docstring of `decide_from_memory` and the helpers `_usable`, `_wrong_by_hint`, `_as_int`, `src/aoc_framework/site/submission.py:231-325`.

| case | given | expected | tests | note |
| ---- | ----- | -------- | ----- | ---- |
| empty_memory | no records, no answer file | `None` | test_an_empty_memory_asks_the_site | happy |
| earlier_right | an earlier right answer, another value | known wrong | test_an_earlier_right_answer_makes_any_other_value_certainly_wrong | edge |
| same_right | the identical earlier right value | known right with the earlier reply | test_the_identical_earlier_right_value_is_known_right_with_the_earlier_reply | edge |
| after_too_high | a too-high record, a higher or non-numeric value | known wrong; nothing higher is sent | test_after_too_high_nothing_higher_or_non_numeric_is_sent | edge |
| after_too_low | a too-low record, a lower or non-numeric value | known wrong; nothing lower is sent | test_after_too_low_nothing_lower_or_non_numeric_is_sent | edge |
| same_value | the identical earlier value | `known_right` if the earlier reply was right, else `known_wrong`; `previous` is the earlier reply's kind (`correct`, `wrong_too_high`, `wrong_too_low`, `wrong` or `unrecognised`); the message is the earlier message | test_the_identical_earlier_value_reports_the_kind_of_the_earlier_reply | edge |
| skipped_records | too-soon and wrong-level records | skipped | test_too_soon_and_wrong_level_records_are_skipped | edge |
| other_parts | records of the other part | do not count | test_other_parts_do_not_count | edge |
| answer_file_first | an answer file and records | `known_right` if the value equals the file, else `known_wrong`; `previous` is `correct`; the message is "The answer for this part is already recorded locally." and holds no value; the records are not read | test_a_known_answer_file_decides_before_any_record | edge |
| damaged_records | damaged records | skipped, not fatal | test_damaged_records_are_skipped_not_fatal | error |
| non_numeric_stored | a non-numeric stored value with a hint | does not raise | test_a_non_numeric_stored_value_with_a_hint_does_not_raise | edge |
| written_differently | a value equal to the bound as a number but written differently | the site is asked | test_a_value_equal_to_the_bound_as_a_number_but_written_differently_is_asked | edge |
| real_post_json | a real `post.json` | the memory rules apply | test_the_memory_rules_apply_to_a_real_post_json | happy |
