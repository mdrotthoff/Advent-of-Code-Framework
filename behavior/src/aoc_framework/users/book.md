# `src/aoc_framework/users/book.py`

## `ACCOUNT_KEYS (constant)`

The three account fields of an entry.

Source: `src/aoc_framework/users/book.py:53`.

| case | expected | tests | note |
| ---- | -------- | ----- | ---- |
| value | `("provider", "account_name", "account_id")` | test_refresh_replaces_the_token_and_records_the_account_in_one_write | boundary |

## `derived_name_of(entries, name)`

Returns the name `derive_name` gives to the verified entry `name`; the names of the other verified accounts count as taken.

Source: docstring of `derived_name_of`, `src/aoc_framework/users/book.py:67-85`. `derive_name` is a dependency (see `behavior/src/aoc_framework/users/naming.md`).

| case | entries | name | expected | tests | note |
| ---- | ------- | ---- | -------- | ----- | ---- |
| plain | a verified entry `legacy` for `github` / `octocat` | `legacy` | `github-octocat` | test_every_kind_of_entry_gets_its_two_fields | happy |
| suffixed_matches | the entry holds the suffixed name because another account holds the base name | that entry | its own suffixed name | test_a_suffixed_name_still_matches_while_the_base_name_belongs_to_another | edge |
| not_verified | an entry with only a token | that entry | raises `NeedsSignInError` for the name | test_every_kind_of_entry_gets_its_two_fields | error |
| unusable_provider | the entry's provider cannot be used | that entry | raises `NameNotDerivableError` (propagates from `derive_name`) | test_an_entry_whose_provider_cannot_be_used_gives_no_derived_name | error |

## `AccountBook.__init__(directory, lock)`

Describes the book; nothing is read or created yet.

Source: docstring of `AccountBook.__init__`, `src/aoc_framework/users/book.py:93-287`.

| case | directory | lock | expected | tests | note |
| ---- | --------- | ---- | -------- | ----- | ---- |
| describe_only | a folder | `None` | an `AccountsFile` over the folder; nothing is created | test_listing_writes_nothing | happy |

## `AccountBook.__repr__()`

Shows where the book lives, never what it holds.

Source: docstring of `AccountBook.__repr__`, `src/aoc_framework/users/book.py:289-139`.

| case | expected | tests | note |
| ---- | -------- | ----- | ---- |
| path_only | `AccountBook(path='<path>')` | test_the_result_and_the_book_never_show_the_token | happy |

## `AccountBook.locked()`

Holds the shared exclusive lock, for tests and for callers that combine operations.

Source: docstring of `AccountBook.locked`, `src/aoc_framework/users/book.py:141-131`; delegates to `AccountsFile.locked` (see `behavior/src/aoc_framework/users/accounts.md`).

| case | given | expected | tests | note |
| ---- | ----- | -------- | ----- | ---- |
| held_lock | another holder keeps the lock | a write raises `LockTimeoutError` and nothing changes | test_a_held_lock_gives_a_timeout_and_no_change | error |

## `AccountBook.entries()`

Returns a snapshot of every stored entry; nothing is written.

Source: docstring of `AccountBook.entries`, `src/aoc_framework/users/book.py:133-102`.

| case | given | expected | effects | tests | note |
| ---- | ----- | -------- | ------- | ----- | ---- |
| snapshot | stored entries | the entries | no write | test_entries_returns_a_snapshot_without_writing | happy |
| damaged_file | a damaged file | raises `DamagedTokenFileError` (propagates from `AccountsFile.read`) | none | test_a_damaged_file_stops_the_listing_and_is_left_alone | error |

## `AccountBook.align(name)`

Renames one entry to the name derived from its account, in one write.

Source: docstring of `AccountBook.align`, `src/aoc_framework/users/book.py:104-193`.

| case | entries | name | expected | effects | tests | note |
| ---- | ------- | ---- | -------- | ------- | ----- | ---- |
| renames | a verified entry with a different local name | that name | `AlignResult(old, new, changed=True)` | one write; the entry moves to the derived name | test_align_renames_in_one_write, test_the_two_existing_accounts_are_aligned_and_their_data_is_untouched | happy |
| already_matches | the name equals the derived name | that name | `AlignResult(old=name, new=name, changed=False)` | nothing is written | test_a_name_that_already_matches_writes_nothing | boundary |
| suffixed_name | a different account holds the base name | that name | the suffixed name | one write | test_a_different_account_holding_the_name_gives_the_suffixed_name | edge |
| name_in_use | an entry already has the derived name | that name | raises `NameInUseError` | nothing is written | test_a_refusal_writes_nothing | error |
| unknown_name | the name is not stored | `ghost` | raises `UnknownUserError` listing the sorted known names | nothing is written | test_an_unknown_name_lists_the_known_ones | error |
| needs_sign_in | an entry with only a token | that name | raises `NeedsSignInError` | nothing is written | test_every_kind_of_entry_gets_its_two_fields | error |
| two_threads | two threads align different entries | each | both succeed | the lock serialises the writes | test_two_threads_aligning_different_entries_both_succeed | edge |

## `AccountBook.register(details, token)`

Registers a verified account and its token in one write, as `plan_registration` decides.

Source: docstring of `AccountBook.register`, `src/aoc_framework/users/book.py:195-260`; `plan_registration` is a dependency (see `behavior/src/aoc_framework/users/registration.md`) and the private `_apply` and `_with_account` are folded into the rows (a plan is carried out as one change to the entries; the account fields are replaced and the entry's `wait_limit` is kept).

| case | given | expected | effects | tests | note |
| ---- | ----- | -------- | ------- | ----- | ---- |
| create | no entry for the account | `Registration(name, account, Outcome.CREATED)` | exactly one write | test_register_writes_exactly_once | happy |
| token_masked | any | the token is registered with the redaction filter before the lock is taken | `TOKEN_FILTER.register` | test_register_registers_the_token_for_redaction | edge |
| no_token_shown | any | neither the result nor the book shows the token | none | test_the_result_and_the_book_never_show_the_token | edge |
| refused | the plan is `Refuse` | raises the plan's error (`DuplicateTokenError`, `NameInUseError` or `NameNotDerivableError`) | nothing is written | test_a_refused_registration_writes_nothing | error |
| token_replaced | the account exists | `Outcome.TOKEN_REPLACED` under its own name; the stored `wait_limit` is kept | one write | test_replace_token_changes_only_the_token_and_the_account_details | edge |
| adopted | a never-verified entry holds the token | `Outcome.ADOPTED` under the new name | one write | test_adopt_renames_the_entry_and_records_the_account | edge |
| record_account | a never-verified entry has the right name | `Outcome.ADOPTED` under the same name | one write | test_record_account_keeps_the_name | edge |
| failed_write | the write fails | the error propagates | the file is as before; no temporary file | test_a_failed_write_leaves_the_file_and_no_temporary_file | error |
| file_private | after a write | the file is owner-only | none | test_the_file_stays_private | edge |
| two_accounts_at_once | two different accounts registered at once | both entries are kept | the lock serialises | test_two_different_accounts_registered_at_once_are_both_kept | edge |
| same_account_twice | one account registered twice at once | one entry is left | the lock serialises | test_the_same_account_registered_twice_at_once_leaves_one_entry | edge |
| lock_timeout | the lock is held | raises `LockTimeoutError` | no change | test_a_held_lock_gives_a_timeout_and_no_change | error |

## `AccountBook.refresh(name, details, token, allow_owner_change)`

Stores a refreshed token and its verified account for one user, in one write; the checks run in a fixed order.

Source: docstring of `AccountBook.refresh`, `src/aoc_framework/users/book.py:168-222`. `require_unused_token` and `require_free_account` are dependencies (see `behavior/src/aoc_framework/users/accounts.md`).

| case | given | expected | effects | tests | note |
| ---- | ----- | -------- | ------- | ----- | ---- |
| replaces_and_records | a stored entry | the entry holds the new token and the account, in one write | one write; the entry's `wait_limit` is kept | test_refresh_replaces_the_token_and_records_the_account_in_one_write | happy |
| never_verified_entry | an entry with only a token | the account is recorded under the same name | one write | test_refresh_of_a_never_verified_entry_records_the_account_under_its_name | edge |
| token_held_elsewhere | another entry holds the token | raises `DuplicateTokenError` (checked first) | nothing is written | test_refresh_refuses_a_token_held_by_another_entry_first | error |
| account_held_elsewhere | another name holds the account | raises `AccountAlreadyRegisteredError` | nothing is written | test_refresh_refuses_an_account_held_by_another_name | error |
| different_account | the recorded account id differs, `allow_owner_change` false | raises `AccountMismatchError` naming the recorded and the found account | nothing is written | test_refresh_refuses_a_different_account_unless_allowed | error |
| different_account_allowed | the recorded account id differs, `allow_owner_change` true | the entry holds the new account | one write | test_refresh_refuses_a_different_account_unless_allowed | edge |
| unknown_name | the name is not stored | raises `UnknownUserError` listing the known names | nothing is written | test_refresh_refuses_an_unknown_name | error |
| token_masked | any | the token is registered with the redaction filter | `TOKEN_FILTER.register` | test_refresh_registers_the_new_token_for_redaction | edge |

## `AccountBook.rename(name, new_name)`

Moves a whole entry (token, account, settings) to another local name.

Source: docstring of `AccountBook.rename`, `src/aoc_framework/users/book.py:269-293`; `validate_name` is a dependency (see `behavior/src/aoc_framework/users/store_core.md`).

| case | given | expected | effects | tests | note |
| ---- | ----- | -------- | ------- | ----- | ---- |
| moves_the_entry | a stored entry and a free valid name | the entry is under the new name with all its fields | one write | test_rename_moves_the_whole_entry_in_one_write | happy |
| unknown_name | the old name is not stored | raises `UnknownUserError` listing the known names | nothing is written | test_rename_refuses_an_unknown_name_listing_the_known_ones | error |
| name_used | an entry has the new name | raises `NameInUseError` | nothing is written | test_rename_refuses_a_name_that_is_used | error |
| invalid_name | the new name is not valid | raises `InvalidUserNameError` (checked before the file is read) | nothing is written | test_rename_refuses_an_invalid_name | error |

## `AccountBook.remove_entry(name)`

Deletes a whole entry: its token, account and settings go together.

Source: docstring of `AccountBook.remove_entry`, `src/aoc_framework/users/book.py:295-310`.

| case | given | expected | effects | tests | note |
| ---- | ----- | -------- | ------- | ----- | ---- |
| removes | a stored entry | the entry is gone with its token and account | one write | test_remove_entry_deletes_token_and_account_together | happy |
| unknown_name | the name is not stored | raises `UnknownUserError` listing the known names | nothing is written | test_remove_entry_refuses_an_unknown_name | error |
