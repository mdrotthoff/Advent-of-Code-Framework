# `src/aoc_framework/users/registry.py`

## `LOCK_SETTINGS` `(constant)`

The lock settings every store of the registry uses; tests replace it to get a short timeout.

Source: `src/aoc_framework/users/registry.py:58`.

| case | expected | tests | note |
| ---- | -------- | ----- | ---- |
| replaceable | a `LockSettings` that a test can replace by a short timeout | test_the_lock_seam_lets_tests_use_a_short_timeout | boundary |

## `UserSummary`

A registered user as shown by `list_users`; holds `name`, `account`, `needs_sign_in` and `matches_account`, never a token.

Source: docstring of `UserSummary`, `src/aoc_framework/users/registry.py:61-76`.

| case | given | expected | tests | note |
| ---- | ----- | -------- | ----- | ---- |
| verified | an entry with an account | `account` is set, `needs_sign_in` false | test_list_users_shows_details_or_not_yet_verified_and_never_a_token | happy |
| not_verified | an entry with only a token | `account` is `None`, `needs_sign_in` true | test_list_users_shows_details_or_not_yet_verified_and_never_a_token | edge |
| frozen | the summary is changed | the dataclass is frozen | test_a_user_summary_cannot_be_changed | boundary |

## `token_store()`, `account_book()`, `account_store()`

Open the token store, the account book and the account store in the configured data folder, with `LOCK_SETTINGS`.

Source: docstrings of the three functions, `src/aoc_framework/users/registry.py:79-91`. `paths.data_dir` is a dependency (see `behavior/src/aoc_framework/users/paths.md`).

| case | given | expected | tests | note |
| ---- | ----- | -------- | ----- | ---- |
| configured_folder | a data folder is configured | a store over that folder | test_each_user_gets_its_own_token | happy |
| dependency_data_dir_propagates | no data folder can be found | raises `DataFolderNotFoundError` (propagates from `paths.data_dir`) | test_the_openers_stop_when_no_data_folder_can_be_chosen | error |

## `get_user(name, owner_of)`

Returns the named user, ready to build puzzles; there is no default user.

Source: docstring of `get_user`, `src/aoc_framework/users/registry.py:94-116`.

| case | given | expected | tests | note |
| ---- | ----- | -------- | ----- | ---- |
| known_user | a registered user with a token | an `AocUser` that hides its token | test_get_user_returns_a_user_that_hides_its_token | happy |
| empty_name | `name` is empty | raises `UnknownUserError` with no name, listing the known names | test_omitting_the_user_is_an_error_even_with_an_ambient_session, test_a_missing_name_lists_the_known_users_and_asks_for_one | error |
| unknown_name | the name is not registered | raises `UnknownUserError` listing the known names | test_misnaming_the_user_is_an_error_and_never_uses_the_ambient_session | error |
| no_token | the entry has no token | raises `MissingTokenError` | test_a_user_without_a_token_must_be_refreshed | error |

## `guard_dead_token(user)`

Context manager that reports an expired token from aocd as the user's expired-token error.

Source: docstring of `guard_dead_token`, `src/aoc_framework/users/registry.py:119-135`.

| case | given | expected | tests | note |
| ---- | ----- | -------- | ----- | ---- |
| dead_token | the block raises `DeadTokenError` | raises `ExpiredTokenError` naming the user and the refresh step, without the original as context | test_guard_dead_token_names_the_user_and_the_refresh_step | error |
| other_error | the block raises another error | the error passes through unchanged | test_guard_dead_token_leaves_other_errors_and_success_alone | edge |
| success | the block succeeds | nothing happens | test_guard_dead_token_leaves_other_errors_and_success_alone | happy |

## `add_user(name, token)`

Internal: registers a user, optionally with a token; Advent of Code is not contacted.

Source: docstring of `add_user`, `src/aoc_framework/users/registry.py:138-153`; delegates to `TokenStore.add` (see `behavior/src/aoc_framework/users/store.md`).

| case | given | expected | effects | tests | note |
| ---- | ----- | -------- | ------- | ----- | ---- |
| with_token | a new name and a token | the user is registered with the token | one write | test_add_user_with_a_token | happy |
| without_token | a new name, no token | the name is registered with an empty token | one write | test_add_user_without_a_token_registers_the_name_only | edge |
| dependency_token_store_add_propagates | the name exists, the token is held by another user, the name is not allowed, or the lock is held | raises `UserExistsError`, `DuplicateTokenError`, `InvalidUserNameError` or `LockTimeoutError` from `TokenStore.add` unchanged | nothing is written | test_adding_an_existing_name_is_refused, test_a_token_registered_under_another_name_is_refused, test_an_invalid_name_writes_nothing, test_a_lock_held_by_another_process_makes_writes_fail_and_change_nothing | error |
| no_network | any | Advent of Code is never contacted | none | test_add_user_never_contacts_advent_of_code | edge |

## `replace_token(name, token)`

Internal: replaces a user's token and keeps the recorded account; no network.

Source: docstring of `replace_token`, `src/aoc_framework/users/registry.py:156-171`.

| case | given | expected | tests | note |
| ---- | ----- | -------- | ----- | ---- |
| replaces | a registered user | only that user's token changes | test_replace_token_changes_only_that_users_token | happy |
| keeps_account | the user has a recorded account | the account stays | test_replace_token_keeps_the_recorded_account | edge |
| tokenless_user | the user has no token | the user gets the token | test_replace_token_can_give_a_tokenless_user_a_token | edge |
| dependency_token_store_replace_propagates | the token is empty, the user is not registered, or another user holds the token | raises `ValueError`, `UnknownUserError` or `DuplicateTokenError` from `TokenStore.replace` unchanged | test_replace_token_needs_an_existing_user_and_a_real_token, test_replace_token_refuses_a_token_held_by_another_user | error |

## `remove_user(name, purge_data)`

Unregisters a user; other users and, by default, cached data are untouched. The private `_purge_account_folder` is folded in: it deletes one account's folder only when it is a real directory directly inside the data folder.

Source: docstring of `remove_user`, `src/aoc_framework/users/registry.py:174-207`.

| case | given | expected | effects | tests | note |
| ---- | ----- | -------- | ------- | ----- | ---- |
| removes_entries | a registered user | token and account entries are gone, the data folder stays | other entries are byte for byte unchanged | test_remove_deletes_only_that_users_entries_and_keeps_the_data, test_removing_one_user_keeps_the_other_users_entries_byte_for_byte | happy |
| dependency_token_store_remove_propagates | the user is not registered | raises `UnknownUserError` from `TokenStore.remove`; the account is not looked up | nothing is deleted | test_removing_an_unknown_user_deletes_nothing | error |
| purge | `purge_data` true and an account is recorded | the account's folder is deleted, no other | the folder is removed | test_purge_data_deletes_only_that_users_folder | edge |
| purge_no_account | `purge_data` true, no recorded account | nothing is deleted | none | test_purge_data_without_a_recorded_account_deletes_nothing | edge |
| purge_folder_missing | `purge_data` true and the account folder does not exist | the user is removed, no error | nothing is deleted | test_purge_data_skips_an_account_folder_that_is_missing_or_not_a_directory | edge |
| purge_not_a_directory | `purge_data` true and the account folder is a plain file | the user is removed, the file stays | nothing is deleted | test_purge_data_skips_an_account_folder_that_is_missing_or_not_a_directory | edge |
| purge_link | the account folder is a link | the link is not followed | nothing is deleted | test_purge_data_never_follows_a_link_to_another_folder_in_the_data_directory | error |
| purge_escape | the folder would leave the data folder | it is refused | nothing is deleted | test_purge_data_refuses_a_folder_that_escapes_the_data_directory | error |

## `list_users()`

Lists the registered users, sorted by name, with account and name status; the read may migrate old files once.

Source: docstring of `list_users` and `_matches`, `src/aoc_framework/users/registry.py:210-228`. `_matches` is folded in: it is true when the derived name equals the entry's name, and false for an entry that needs a sign-in or whose provider cannot be used.

| case | given | expected | tests | note |
| ---- | ----- | -------- | ----- | ---- |
| empty | no users | an empty list | test_list_users_on_an_empty_workspace_is_empty | boundary |
| details | verified and unverified entries | sorted summaries with account details or "not yet verified" and never a token | test_list_users_shows_details_or_not_yet_verified_and_never_a_token | happy |
| matches_account | name equals the derived name | `matches_account` true | test_the_two_existing_accounts_are_aligned_and_their_data_is_untouched | edge |
| suffixed_matches | the name is the suffixed derived name | `matches_account` true | test_a_suffixed_name_still_matches_while_the_base_name_belongs_to_another | edge |
| not_matching_other_name | a verified entry whose name differs from the derived name | `matches_account` false | test_every_kind_of_entry_gets_its_two_fields | edge |
| dependency_derived_name_of_needs_sign_in_swallowed | an entry with no recorded account | `needs_sign_in` true and `matches_account` false | test_every_kind_of_entry_gets_its_two_fields | edge |
| dependency_derived_name_of_not_derivable_swallowed | an entry whose provider cannot give a name | `matches_account` false, no error | test_every_kind_of_entry_gets_its_two_fields | edge |
| no_write | any | nothing is written | test_listing_writes_nothing | edge |

## `align_user_name(name)`

Renames a user to the name derived from its account, in one atomic write.

Source: docstring of `align_user_name`, `src/aoc_framework/users/registry.py:239-263`.

| case | given | expected | effects | tests | note |
| ---- | ----- | -------- | ------- | ----- | ---- |
| renames | a verified entry with another name | `AlignResult` with `changed` true | one write | test_align_renames_in_one_write | happy |
| already_matches | the name already matches | `changed` false | nothing is written | test_a_name_that_already_matches_writes_nothing | boundary |
| empty_name | `name` is empty | raises `UnknownUserError` listing the known names | none | test_a_missing_name_lists_the_known_users_and_asks_for_one | error |
| unknown_name | the name is not registered | raises `UnknownUserError` | none | test_an_unknown_name_lists_the_known_ones | error |
| name_in_use | the derived name belongs to another entry | raises `NameInUseError` | nothing is written | test_a_refusal_writes_nothing | error |

## `check_token(name, owner_of, allow_owner_change)`

Verifies a user's token with Advent of Code (one request) and records the account.

Source: docstring of `check_token`, `src/aoc_framework/users/registry.py:266-298`.

| case | given | expected | effects | tests | note |
| ---- | ----- | -------- | ------- | ----- | ---- |
| first_success | a token and no recorded account | returns the `AccountDetails` | the account is recorded | test_check_token_records_the_account_on_first_success | happy |
| same_account_new_name | the same account with a new account name | returns the details | the recorded name is updated | test_check_token_updates_the_name_of_the_same_account | edge |
| undeterminable | the account cannot be determined | returns the details | nothing is recorded | test_check_token_returns_but_does_not_record_an_undeterminable_account | edge |
| dependency_token_for_propagates | an unknown user | raises `UnknownUserError` | none | test_check_token_needs_a_known_user_with_a_token | error |
| no_token | a known user with no token | raises `MissingTokenError` | none | test_check_token_needs_a_known_user_with_a_token | error |
| dependency_verify_token_propagates | the token is dead, or Advent of Code cannot be reached | raises `ExpiredTokenError` or `VerificationUnavailableError`; nothing is recorded | none | test_check_token_reports_an_expired_token, test_check_token_reports_an_unreachable_site_and_records_nothing | error |
| dependency_record_verified_propagates | the account differs from the recorded one, or another user holds it | raises `AccountMismatchError` (unless `allow_owner_change`) or `AccountAlreadyRegisteredError` | none | test_check_token_refuses_a_different_account_unless_allowed, test_check_token_refuses_an_account_held_by_another_user | error |
