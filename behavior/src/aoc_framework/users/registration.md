# `src/aoc_framework/users/registration.py`

## `plan_registration(entries, details, token)`

Decides how to register a verified account and its token: create, replace the token, adopt a never-verified entry, record the account on such an entry, or refuse. It is a pure function: the entries are never changed and no file is touched.

Source: docstring of `plan_registration`, feature 004, FR-005 to FR-011; `src/aoc_framework/users/registration.py:150-176`. The private `_holder_of_token`, `_holder_of_account` and `_plan_new_account` are folded into the rows: an empty token is held by no entry, an account is held by the entry whose recorded account id equals the verified one, and `derive_name` is called with the names of the verified entries as `taken` (see `behavior/src/aoc_framework/users/naming.md`). The plan and result classes have a section each below.

| case | entries | details | token | expected | effects | tests | note |
| ---- | ------- | ------- | ----- | -------- | ------- | ----- | ---- |
| new_account | none | `github` / `octocat` / `1001` | a new token | `Create(name="github-octocat")` | none | test_a_new_account_is_created_under_its_derived_name | happy |
| new_account_beside_others | one verified entry for another account | `github` / `octocat` / `1001` | a new token | `Create(name="github-octocat")` | none | test_a_new_account_next_to_other_accounts_is_created | happy |
| token_replaced_unheld | the account is registered under `legacy` | the same account | a token no entry holds | `ReplaceToken(name="legacy")` | none | test_a_registered_account_gets_its_token_replaced_under_its_own_name | happy |
| token_replaced_by_holder | the account is registered under `legacy` holding the token | the same account | the token `legacy` already holds | `ReplaceToken(name="legacy")` | none | test_a_registered_account_gets_its_token_replaced_under_its_own_name | edge |
| registered_account_token_held_elsewhere | the account is under `legacy`; another entry (verified or not) holds the token | the account | that token | `Refuse` with a `DuplicateTokenError` naming `legacy` and the holder | none | test_a_registered_account_whose_token_is_held_by_another_entry_is_refused | error |
| adopt_unverified_holder | an unverified entry `uat-a` holds the token | `github` / `octocat` / `1001` | that token | `Adopt(old_name="uat-a", new_name="github-octocat")` | none | test_an_unverified_entry_holding_the_token_is_adopted_and_renamed | edge |
| record_on_right_name | an unverified entry already named `github-octocat` holds the token | the same account | that token | `RecordAccount(name="github-octocat")` | none | test_an_unverified_entry_already_named_as_derived_only_records_the_account | edge |
| adopt_name_in_use | `uat-a` holds the token and another unverified entry is named `github-octocat` | the same account | `uat-a`'s token | `Refuse` with a `NameInUseError` | none | test_adoption_is_refused_when_another_unverified_entry_uses_the_derived_name | error |
| verified_holder_of_unregistered_account | a verified entry for another account holds the token | `github` / `octocat` / `1001` | that token | `Refuse` with a `DuplicateTokenError` | none | test_a_verified_entry_holding_the_token_of_an_unregistered_account_is_refused | error |
| derived_name_used_by_unverified | an unverified entry named `github-octocat` holds another token | `github` / `octocat` / `1001` | a new token | `Refuse` with a `NameInUseError` whose text names `github-octocat` (no suffix is tried) | none | test_a_derived_name_used_by_an_unverified_entry_is_refused_without_a_suffix | error |
| derived_name_used_by_other_account | a verified entry `github-octocat` for account `9999` | `github` / `octocat` / `1001` | a new token | `Create(name="github-octocat-1001")` | none | test_a_different_verified_account_holding_the_name_gives_the_suffixed_name | edge |
| dependency_derive_name_propagates | none | provider `unknown` or `mastodon` | any | `Refuse` with a `NameNotDerivableError` (checked first) | none | test_an_unusable_provider_is_refused | error |
| empty_token_is_never_held | two entries with empty tokens | `github` / `octocat` / `1001` | empty | `Create(name="github-octocat")` | none | test_an_empty_token_is_never_held_by_anyone | boundary |
| tokenless_entries_do_not_conflict | two entries with empty tokens | `github` / `octocat` / `1001` | a new token | `Create(name="github-octocat")` | none | test_two_entries_without_a_token_do_not_conflict_with_a_new_token | edge |
| input_is_not_changed | an unverified and a verified entry | `github` / `octocat` / `1001` | the unverified entry's token | the entries equal their deep copy afterwards | none | test_the_decision_never_changes_its_input | edge |
| never_acts_on_a_missing_entry | up to 4 unverified entries, any provider | `octocat` / `1001` | a new token or one held | `Create` names a free name; `Adopt` names an existing entry and a free or equal new name; `ReplaceToken` and `RecordAccount` name an existing entry; `Refuse` otherwise | none | test_a_plan_never_overwrites_an_unrelated_entry_or_acts_on_a_missing_one | edge |

## `Create`

Source: `src/aoc_framework/users/registration.py:35-39`.

The plan for a new account: `Create(name)` holds the name the entry gets.

| case | given | expected | tests | note |
| ---- | ----- | -------- | ----- | ---- |
| create_plan | a new account | `Create(name)` holds the derived name | test_a_new_account_is_created_under_its_derived_name | happy |


## `ReplaceToken`

Source: `src/aoc_framework/users/registration.py:42-46`.

The plan for a registered account: `ReplaceToken(name)` holds the entry's own name.

| case | given | expected | tests | note |
| ---- | ----- | -------- | ----- | ---- |
| replace_token_plan | a registered account | `ReplaceToken(name)` holds the entry's own name | test_a_registered_account_gets_its_token_replaced_under_its_own_name | happy |


## `Adopt`

Source: `src/aoc_framework/users/registration.py:49-54`.

The plan for an unverified entry that holds the token: `Adopt(old_name, new_name)`.

| case | given | expected | tests | note |
| ---- | ----- | -------- | ----- | ---- |
| adopt_plan | an unverified entry holds the token | `Adopt(old_name, new_name)` holds both names | test_an_unverified_entry_holding_the_token_is_adopted_and_renamed | happy |


## `RecordAccount`

Source: `src/aoc_framework/users/registration.py:57-61`.

The plan for an unverified entry that already has the right name: `RecordAccount(name)`.

| case | given | expected | tests | note |
| ---- | ----- | -------- | ----- | ---- |
| record_account_plan | an unverified entry has the right name | `RecordAccount(name)` holds that name | test_an_unverified_entry_already_named_as_derived_only_records_the_account | happy |


## `Refuse`

Source: `src/aoc_framework/users/registration.py:64-68`.

The plan for a conflict: `Refuse(error)` holds the error to raise.

| case | given | expected | tests | note |
| ---- | ----- | -------- | ----- | ---- |
| refuse_plan | a conflict | `Refuse(error)` holds the error to raise | test_a_registered_account_whose_token_is_held_by_another_entry_is_refused | error |


## `Plan`

Source: `src/aoc_framework/users/registration.py:71`.

The union of `Create`, `ReplaceToken`, `Adopt`, `RecordAccount` and `Refuse`, which `plan_registration` returns; a type alias with no behavior of its own.

## `Outcome`

Source: `src/aoc_framework/users/registration.py:74-79`.

An enum naming what a registration did.

| case | given | expected | tests | note |
| ---- | ----- | -------- | ----- | ---- |
| outcome_values | the `Outcome` enum | its members are `CREATED`, `TOKEN_REPLACED` and `ADOPTED` | test_outcomes_have_the_documented_values | boundary |


## `Registration`

Source: `src/aoc_framework/users/registration.py:82-94`.

The result of `sign_in` and `enter_token`: `Registration(name, account, outcome)`.

| case | given | expected | tests | note |
| ---- | ----- | -------- | ----- | ---- |
| registration_result | a registered account | has no token field and no token in its text | test_the_result_and_the_book_never_show_the_token | boundary |


## `AlignResult`

Source: `src/aoc_framework/users/registration.py:97-109`.

The result of `align_user_name`: `AlignResult(old, new, changed)`.

| case | given | expected | tests | note |
| ---- | ----- | -------- | ----- | ---- |
| align_result_renamed | an entry renamed | `changed` is true | test_align_renames_in_one_write | edge |
| align_result_unchanged | a name that already matches | `changed` is false and nothing is written | test_a_name_that_already_matches_writes_nothing | edge |
