# `src/aoc_framework/users/store.py`

## Re-exports and `__all__` `(constant)`

The shared building blocks of `store_core` are re-exported here so existing imports keep working (see `behavior/src/aoc_framework/users/store_core.md`).

Source: `src/aoc_framework/users/store.py:31-84`.

| case | expected | tests | note |
| ---- | -------- | ----- | ---- |
| names_importable | every name in `__all__` can be imported from this module | test_the_token_rules_are_unchanged, test_the_account_rules_are_unchanged | boundary |
| ACCOUNT_KEYS | `("provider", "account_name", "account_id", "wait_limit")`: the account fields of an entry, including the settings | test_recording_an_account_keeps_the_token_in_the_same_entry, test_it_sets_then_replaces_the_limit_keeping_everything_else | boundary |

## `_AccountsView` (shared by `TokenStore`, `AccountStore`)

The combined file and the shared lock; `__init__`, `__repr__`, `directory`, `path` and `locked`.

Source: `src/aoc_framework/users/store.py:90-119`.

| case | given | expected | tests | note |
| ---- | ----- | -------- | ----- | ---- |
| describe_only | a folder | nothing is read or created | test_a_missing_file_is_refused_and_not_created, test_check_available_on_a_missing_file_is_fine | happy |
| repr | any | `<Class>(path='<path>')`, never a token | test_repr_never_shows_a_token | edge |
| directory_and_path | any | the data folder and the combined file | test_both_views_use_the_combined_file | happy |
| locked | another holder keeps the lock | a write fails and changes nothing | test_a_held_lock_blocks_writes_in_the_same_process, test_a_held_lock_blocks_writes_from_another_process | error |

## `_without_account(entry)`, `_keeping_settings(new, old)`, `_with_account(entry, record)` (folded into `AccountStore`)

Account fields and the wait limit are cut off an entry; a replaced record keeps the old `wait_limit` unless it brings its own; an entry that does not exist gets an empty token.

Source: `src/aoc_framework/users/store.py:107-127`, `src/aoc_framework/users/store.py:196-259`.

| case | given | expected | tests | note |
| ---- | ----- | -------- | ----- | ---- |
| keeps_limit | an old record with a limit, a new one without | the limit is kept | test_set_keeps_the_wait_limit_of_the_record_it_replaces, test_recording_the_account_again_keeps_the_wait_limit | happy |
| own_limit | the new record brings a limit | the new one is used | test_a_record_that_brings_its_own_wait_limit_uses_it | edge |
| no_previous | no previous record | no field is added | test_a_new_account_without_a_previous_record_gets_no_field | boundary |
| any_json_type | the limit has any JSON type | stored as given | test_a_record_may_hold_a_wait_limit_of_any_json_type | edge |
| tokenless_entry | no entry yet | a new entry with an empty token | test_recording_an_account_for_an_unknown_name_creates_a_token_less_entry | edge |

## `TokenStore.read()`, `names()`

Names with their tokens (empty when none), and the sorted names. Every token read is registered with the redaction filter.

Source: `src/aoc_framework/users/store.py:130-224`.

| case | given | expected | tests | note |
| ---- | ----- | -------- | ----- | ---- |
| read_back | added users | each name with its token | test_add_and_read_back_tokens | happy |
| sorted_names | several users | sorted names | test_add_and_read_back_tokens | edge |
| redaction | a token is read | it is registered with `TOKEN_FILTER` | test_tokens_are_registered_with_the_redaction_filter_when_read | edge |
| token_only_entry | an entry with only a token | no recorded account | test_a_token_only_entry_has_no_recorded_account | edge |
| old_files | a folder with only the old files | the first read migrates them | test_the_first_read_migrates_a_folder_that_has_only_the_old_files | edge |
| damaged | a damaged file | every operation stops; the file is never rewritten | test_a_damaged_token_file_stops_every_operation_and_is_never_rewritten, test_a_damaged_file_is_left_exactly_as_it_was | error |

## `TokenStore.token_for(name)`

Returns a user's token.

Source: docstring of `TokenStore.token_for`, `src/aoc_framework/users/store.py:226-139`.

| case | given | expected | tests | note |
| ---- | ----- | -------- | ----- | ---- |
| known | a registered user | the token (empty when none) | test_a_user_can_be_registered_without_a_token | happy |
| unknown | not registered | raises `UnknownUserError` listing the known names | test_unknown_names_list_the_known_ones | error |

## `TokenStore.add(name, token)`

Registers a new user, optionally with a token.

Source: docstring of `TokenStore.add`, `src/aoc_framework/users/store.py:141-201`.

| case | given | expected | effects | tests | note |
| ---- | ----- | -------- | ------- | ----- | ---- |
| with_token | a new valid name and a token | registered | one write; the token is registered for redaction | test_add_and_read_back_tokens, test_tokens_are_registered_with_the_redaction_filter_when_added | happy |
| without_token | an empty token | registered without a token | one write | test_a_user_can_be_registered_without_a_token | edge |
| empty_tokens_exempt | several users without a token | all registered | one write each | test_empty_tokens_are_exempt_from_the_uniqueness_rule | edge |
| valid_names | any valid name | accepted unchanged, also after a round trip | one write | test_valid_names_are_accepted_and_returned_unchanged, test_every_valid_name_round_trips_through_the_store | edge |
| invalid_name | a name that is not allowed | raises `InvalidUserNameError` with the allowed form; nothing is touched | none | test_invalid_names_are_rejected_with_the_allowed_form, test_every_invalid_name_is_rejected_without_touching_the_filesystem, test_an_invalid_name_touches_nothing, test_upper_case_names_are_never_converted | error |
| existing_name | the name exists | raises `UserExistsError` | nothing is written | test_adding_an_existing_name_is_refused | error |
| token_held | another user holds the token | raises `DuplicateTokenError` | nothing is written | test_a_token_already_registered_under_another_name_is_refused | error |
| concurrent | several processes add | no update is lost; modes stay owner-only | the lock serialises | test_concurrent_processes_lose_no_updates, test_modes_stay_owner_only_across_repeated_updates | edge |

## `TokenStore.replace(name, token)`

Changes a user's token, keeping its account and settings.

Source: docstring of `TokenStore.replace`, `src/aoc_framework/users/store.py:203-168`.

| case | given | expected | effects | tests | note |
| ---- | ----- | -------- | ------- | ----- | ---- |
| replaces | a registered user | only that token changes | one write | test_replace_changes_only_that_users_token | happy |
| keeps_account | a recorded account and wait limit | they stay | one write | test_replacing_the_token_keeps_the_account_and_the_wait_limit | edge |
| tokenless | a user without a token | gets the token | one write | test_replace_can_give_a_tokenless_user_a_token | edge |
| same_token | the same token for the same user | allowed | one write | test_replace_keeping_the_same_token_for_the_same_user_is_allowed | boundary |
| empty_token | an empty token | raises `ValueError` | none | test_replace_with_an_empty_token_is_a_programming_error | error |
| unknown | not registered | raises `UnknownUserError` | none | test_unknown_names_list_the_known_ones | error |
| held | another user holds the token | raises `DuplicateTokenError` | nothing changes | test_replace_refuses_a_token_held_by_another_user, test_a_token_held_by_another_user_is_refused_without_changing_anything | error |
| invalid_name | an invalid name | raises `InvalidUserNameError` | none | test_an_invalid_name_is_rejected_before_any_file_is_touched | error |

## `TokenStore.check_available(name, token)`

Checks that no other user holds the token, without changing anything.

Source: docstring of `TokenStore.check_available`, `src/aoc_framework/users/store.py:170-188`.

| case | given | expected | tests | note |
| ---- | ----- | -------- | ----- | ---- |
| available | own, empty or unused token | returns | test_own_empty_and_unused_tokens_are_available | happy |
| held | another user holds it | raises `DuplicateTokenError` | test_the_token_rules_are_unchanged | error |
| missing_file | no file yet | fine, and nothing is created | test_check_available_on_a_missing_file_is_fine | boundary |

## `TokenStore.remove(name)`

Unregisters a user: token, account and settings go together.

Source: docstring of `TokenStore.remove`, `src/aoc_framework/users/store.py:190-247`.

| case | given | expected | effects | tests | note |
| ---- | ----- | -------- | ------- | ----- | ---- |
| removes | a registered user | the whole entry is gone | one write | test_removing_an_entry_removes_token_and_account_together, test_remove_deletes_only_that_user | happy |
| unknown | not registered | raises `UnknownUserError` | none | test_unknown_names_list_the_known_ones | error |

## `AccountStore.read()`, `names()`, `get(name)`

Recorded accounts of the entries that have one; the sorted names; one record or `None`.

Source: `src/aoc_framework/users/store.py:262-374`.

| case | given | expected | tests | note |
| ---- | ----- | -------- | ----- | ---- |
| records | recorded accounts | name to record | test_set_get_and_names | happy |
| token_only_skipped | entries without an account | not seen | test_a_token_only_entry_has_no_recorded_account | edge |
| get_missing | no account recorded | `None` | test_set_get_and_names | boundary |
| old_files_read | files without the new field | read exactly as before | test_files_without_the_field_read_exactly_as_before | edge |
| damaged | a damaged file | every operation stops; the file is untouched | test_a_damaged_account_file_stops_every_operation_and_is_never_rewritten, test_a_file_with_invalid_entries_is_damaged_and_untouched, test_a_file_with_invalid_keys_or_values_is_damaged | error |

## `AccountStore.set(name, record)`

Records or replaces a user's account details; a missing entry is created without a token.

Source: docstring of `AccountStore.set`, `src/aoc_framework/users/store.py:376-409`.

| case | given | expected | effects | tests | note |
| ---- | ----- | -------- | ------- | ----- | ---- |
| first_record | a new name | stored | one write | test_the_first_record_for_a_user_is_stored | happy |
| replaces | an existing record | replaced | one write | test_set_replaces_an_existing_record | edge |
| no_token_stored | any | the record stores no token | none | test_recording_an_account_stores_no_token | edge |
| held_elsewhere | another name holds the account | raises `AccountAlreadyRegisteredError` | nothing is written | test_setting_an_account_that_another_name_holds_is_refused | error |
| invalid_record | a malformed record | raises `ValueError` | nothing is written | test_setting_an_invalid_record_is_a_programming_error, test_the_strict_rules_for_the_account_fields_still_apply | error |
| invalid_name | an invalid name | raises `InvalidUserNameError` | nothing is touched | test_an_invalid_record_or_name_changes_nothing | error |

## `AccountStore.set_wait_limit(name, seconds)`

Sets, replaces or clears one account's wait limit; every other field stays.

Source: docstring of `AccountStore.set_wait_limit`, `src/aoc_framework/users/store.py:411-312`.

| case | given | expected | effects | tests | note |
| ---- | ----- | -------- | ------- | ----- | ---- |
| sets_and_replaces | a recorded account | the limit is set then replaced, everything else kept | one write each | test_it_sets_then_replaces_the_limit_keeping_everything_else | happy |
| clear | `seconds` is `None` | the field is removed; clearing an unset limit is harmless | one write | test_none_clears_the_limit_and_clearing_an_unset_limit_is_harmless | edge |
| no_account | no recorded account | raises `AccountNotRecordedError` | nothing is written | test_a_wait_limit_needs_a_recorded_account, test_an_account_without_a_record_is_refused_and_nothing_is_written | error |

## `AccountStore.record_verified(name, record, allow_owner_change)`

Records the account a verified token belongs to under one lock, applying the account rules.

Source: docstring of `AccountStore.record_verified`, `src/aoc_framework/users/store.py:314-368`.

| case | given | expected | effects | tests | note |
| ---- | ----- | -------- | ------- | ----- | ---- |
| first_record | a new user | recorded; the entry has no token | one write | test_recording_an_account_for_an_unknown_name_creates_a_token_less_entry | happy |
| same_token_entry | an entry with a token | the account is recorded in the same entry | one write | test_recording_an_account_keeps_the_token_in_the_same_entry | edge |
| same_account_again | the same account | the details are updated, also under a new account name | one write | test_a_user_can_record_its_own_account_again, test_the_same_account_under_a_new_name_updates_the_details | edge |
| keeps_limit | the same account, or a change that is allowed | the wait limit is kept | one write | test_record_verified_keeps_the_wait_limit_for_the_same_account, test_record_verified_keeps_the_wait_limit_when_the_account_may_change | edge |
| different_account | a different account, change not allowed | raises `AccountMismatchError` naming both | nothing is written | test_a_different_account_for_the_same_user_is_refused_and_names_both | error |
| owner_change | `allow_owner_change` true | the account is switched | one write | test_allow_owner_change_switches_the_account | edge |
| held_by_other | another user holds the account | raises `AccountAlreadyRegisteredError` naming the holder, also with `allow_owner_change` | nothing is written | test_an_account_held_by_another_user_is_refused_naming_the_holder, test_the_holder_check_applies_even_with_allow_owner_change | error |
| concurrent | many processes claim one account | exactly one wins | the lock serialises | test_only_one_of_many_concurrent_processes_wins_an_account | edge |
| invalid_record_or_name | a malformed record or invalid name | raises `ValueError` or `InvalidUserNameError` | nothing is written | test_an_invalid_record_or_name_changes_nothing | error |
| no_token_stored | any | no token is stored by the call | none | test_recording_an_account_stores_no_token | edge |

## `AccountStore.remove(name)`

Forgets a user's account details; the token stays; does nothing when none are recorded.

Source: docstring of `AccountStore.remove`, `src/aoc_framework/users/store.py:370-290`.

| case | given | expected | effects | tests | note |
| ---- | ----- | -------- | ------- | ----- | ---- |
| removes_account | a recorded account | the account fields go, the token stays | one write | test_removing_the_account_keeps_the_token | happy |
| none_recorded | no account | nothing happens | nothing is written | test_removing_a_missing_account_does_nothing, test_removing_from_an_empty_store_writes_nothing | boundary |
| idempotent | removed twice | other records unchanged | none | test_remove_is_idempotent_and_leaves_other_records | edge |

## `AccountStore.name_for_account(account_id)`

Finds which user holds an account.

Source: docstring of `AccountStore.name_for_account`, `src/aoc_framework/users/store.py:417-430`.

| case | given | expected | tests | note |
| ---- | ----- | -------- | ----- | ---- |
| found | an account held by a user | its name | test_name_for_account_finds_the_holder_by_account_id | happy |
| not_found | no holder | `None` | test_name_for_account_finds_the_holder_by_account_id | boundary |
