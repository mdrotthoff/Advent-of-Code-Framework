# `src/aoc_framework/users/redaction.py`

## `MASK_PREFIX` `(constant)`

The constants that define how a token is shown and which logger is covered.

; FR-007.

Source: `src/aoc_framework/users/redaction.py:25`.

| case | expected | tests | note |
| ---- | -------- | ----- | ---- |
| value | `"..."` | test_mask_token_shows_at_most_the_last_four_characters, test_attaching_twice_adds_the_filter_once_to_each_logger | boundary |

## `VISIBLE_CHARACTERS` `(constant)`

Source: `src/aoc_framework/users/redaction.py:26`.

| case | expected | tests | note |
| ---- | -------- | ----- | ---- |
| value | `4` | test_mask_token_shows_at_most_the_last_four_characters, test_attaching_twice_adds_the_filter_once_to_each_logger | boundary |

## `AOCD_LOGGER_NAME` `(constant)`

Source: `src/aoc_framework/users/redaction.py:27`.

| case | expected | tests | note |
| ---- | -------- | ----- | ---- |
| value | `"aocd"` | test_mask_token_shows_at_most_the_last_four_characters, test_attaching_twice_adds_the_filter_once_to_each_logger | boundary |

## `mask_token(token)`

Returns the safe, short form of a token: `...` and the last four characters, or only `...` for four characters or fewer.

Source: docstring of `mask_token`, FR-007; `src/aoc_framework/users/redaction.py:30-42`.

| case | token | expected | tests | note |
| ---- | ----- | -------- | ----- | ---- |
| long_token | `0123456789abcdef` | `...cdef` | test_mask_token_shows_at_most_the_last_four_characters | happy |
| five_characters | `abcde` | `...bcde` | test_mask_token_shows_at_most_the_last_four_characters | boundary |
| four_characters | `abcd` | `...` | test_mask_token_shows_at_most_the_last_four_characters | boundary |
| two_characters | `ab` | `...` | test_mask_token_shows_at_most_the_last_four_characters | edge |
| empty | empty | `...` | test_mask_token_shows_at_most_the_last_four_characters | edge |

## `mask_text(text, tokens)`

Replaces every occurrence of each token in the text with its masked form; longer tokens first, empty tokens ignored.

Source: docstring of `mask_text`; `src/aoc_framework/users/redaction.py:45-58`. `mask_token` is a dependency (see above).

| case | text | tokens | expected | tests | note |
| ---- | ---- | ------ | -------- | ----- | ---- |
| every_token | `first aaaa1111bbbb and second cccc2222dddd done` | both tokens | `first ...bbbb and second ...dddd done` | test_mask_text_masks_every_registered_token | happy |
| prefix_token | `x abcdef12345 y` | `abcdef12`, `abcdef12345` | `x ...2345 y` (the longer token is replaced first) | test_mask_text_handles_a_token_that_is_a_prefix_of_another | edge |
| empty_token | `hello` | `[""]` | `hello` | test_mask_text_ignores_empty_tokens | boundary |
| never_contains_a_token | any text with the tokens in it | 1 to 4 tokens of 5 to 40 characters | no token is in the result, and masking the result again changes nothing | test_masked_text_never_contains_a_token_and_masking_is_idempotent | edge |

## `TokenRedactionFilter.__init__()`

Creates a filter with no registered tokens.

Source: docstring of `TokenRedactionFilter.__init__`, `src/aoc_framework/users/redaction.py:69-73`.

| case | expected | tests | note |
| ---- | -------- | ----- | ---- |
| starts_empty | no token is masked until `register` is called | test_filter_with_no_registered_tokens_passes_records_through | happy |

## `TokenRedactionFilter.register(token)`

Starts masking the token in every record the filter sees.

Source: docstring of `TokenRedactionFilter.register`, `src/aoc_framework/users/redaction.py:101-108`.

| case | token | expected | tests | note |
| ---- | ----- | -------- | ----- | ---- |
| registered | `0123456789abcdef` | later records have it masked as `...cdef` | test_filter_masks_positional_arguments, test_register_unregister_and_clear_take_effect_immediately | happy |
| thread_safe | tokens registered from several threads | all are registered (a lock guards the set) | test_tokens_registered_from_several_threads_are_all_masked, test_every_change_and_every_read_of_the_token_set_takes_the_lock | edge |

## `TokenRedactionFilter.unregister(token)`

Stops masking the token; an unknown token is ignored.

Source: docstring of `TokenRedactionFilter.unregister`, `src/aoc_framework/users/redaction.py:110-117`.

| case | token | expected | tests | note |
| ---- | ----- | -------- | ----- | ---- |
| known_token | a registered token | later records show it in full | test_register_unregister_and_clear_take_effect_immediately | happy |
| unknown_token | a token never registered | no error, nothing changes | test_unregistering_a_token_that_was_never_registered_changes_nothing | edge |

## `TokenRedactionFilter.clear()`

Stops masking every token.

Source: docstring of `TokenRedactionFilter.clear`, `src/aoc_framework/users/redaction.py:76-79`.

| case | expected | tests | note |
| ---- | -------- | ----- | ---- |
| clears_all | later records show every token in full | test_register_unregister_and_clear_take_effect_immediately | happy |

## `TokenRedactionFilter.filter(record)`

Masks registered tokens in the record and lets it through; never drops a record.

Source: docstring of `TokenRedactionFilter.filter`, `src/aoc_framework/users/redaction.py:81-99`.

| case | record | registered | expected | effects | tests | note |
| ---- | ------ | ---------- | -------- | ------- | ----- | ---- |
| positional_arguments | message `session %s is dead - status_code=%s`, arguments `(token, 302)` | the token | returns `True` | `getMessage()` is `session ...cdef is dead - status_code=302` and `args` is `()` | test_filter_masks_positional_arguments | happy |
| mapping_arguments | message `token=%(token)s`, arguments `{"token": <token>}` | the token | returns `True` | `getMessage()` is `token=...cdef` | test_filter_masks_mapping_arguments | happy |
| unrelated_record | message `nothing secret %s`, arguments `("here",)` | the token | returns `True` | `msg` and `args` are unchanged | test_filter_leaves_unrelated_records_untouched | edge |
| no_tokens_registered | message `plain` | none | returns `True` | the record is untouched | test_filter_with_no_registered_tokens_passes_records_through | boundary |
| never_drops | a record holding the token | the token | returns `True` | none | test_filter_never_drops_a_record | edge |
| every_level | an aocd log line at debug, info or warning | the token | passes | the captured text has `...cdef` and not the token | test_aocd_utils_log_line_is_masked_at_every_level | edge |

## `attach_to_aocd_loggers()`

Attaches the shared filter to the `aocd` logger and to each `aocd.*` logger that exists; attaching again is harmless.

Source: docstring of `attach_to_aocd_loggers`, `src/aoc_framework/users/redaction.py:123-140`.

| case | given | expected | effects | tests | note |
| ---- | ----- | -------- | ------- | ----- | ---- |
| child_loggers | `aocd`, `aocd.models`, `aocd.cookies`, `aocd.runner` | each logger masks the token in its own records | the filter is on each logger | test_records_from_other_aocd_loggers_are_masked_too | happy |
| idempotent | called twice | the filter is on each logger once | `filters.count(TOKEN_FILTER)` is 1 | test_attaching_twice_adds_the_filter_once_to_each_logger | edge |
| later_logger | a logger created after the call | it is not covered until the call is repeated; then it is | the filter is added by the second call | test_loggers_created_later_are_covered_only_after_attaching_again | edge |

## `TOKEN_FILTER` `(constant)`

The one shared filter instance.

Source: `src/aoc_framework/users/redaction.py:120`.

| case | expected | tests | note |
| ---- | -------- | ----- | ---- |
| value | a `TokenRedactionFilter` that the rest of the package registers tokens with | test_aocd_utils_log_line_is_masked_at_every_level | happy |
