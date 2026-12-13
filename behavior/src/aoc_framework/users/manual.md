# `src/aoc_framework/users/manual.py`

## `PROMPT (constant)`

The text shown at the hidden token prompt.

Source: `src/aoc_framework/users/manual.py:20`.

| case | expected | tests | note |
| ---- | -------- | ----- | ---- |
| value | `"Advent of Code session token (hidden): "` | test_the_prompt_text_never_contains_a_token | happy |

## `enter_token(prompt, owner_of)`

Reads a session token from a hidden prompt, verifies it with Advent of Code and registers its account; returns what was done, never the token.

Source: docstring of `enter_token`, feature 004; `src/aoc_framework/users/manual.py:23-63`. Error messages belong to the error classes (see `behavior/src/aoc_framework/users/errors.md`).

| case | given | prompt returns | expected | effects | tests | note |
| ---- | ----- | -------------- | -------- | ------- | ----- | ---- |
| live_token_creates_account | no accounts | a live token | returns the registration: local name `github-octocat` derived from the account, the account, and the outcome `created` | `accounts.json` holds the entry with the token; the owner lookup is called once with the token | test_a_live_token_creates_the_account_under_its_derived_name | happy |
| whitespace_is_stripped | no accounts | the token with leading and trailing whitespace | the same registration | the stored token and the token given to the owner lookup have no whitespace | test_whitespace_around_the_token_is_never_stored | boundary |
| no_terminal | no interactive terminal | any | raises `NotInteractiveError` naming the operation `enter_token` | the prompt is never called (`dependency_`: `require_terminal` propagates) | test_no_terminal_names_the_operation_and_nothing_is_asked, test_the_terminal_is_checked_before_the_prompt_is_used | error |
| no_display_is_fine | no display, terminal present | a live token | registers as usual | no browser is started | test_no_display_is_not_an_error_because_no_browser_opens | edge |
| empty_entry | any | empty or whitespace only | raises `NoTokenEnteredError` | nothing verified, nothing stored | test_an_empty_entry_stores_nothing_and_verifies_nothing | error |
| end_of_input | any | the prompt raises `EOFError` | raises `NoTokenEnteredError` (the `EOFError` is converted) | nothing verified, nothing stored | test_the_end_of_input_counts_as_no_token | error |
| token_masked_first | any | a live token | registers as usual | the token is registered with `TOKEN_FILTER` before the owner lookup runs | test_the_token_is_masked_before_it_is_verified | edge |
| dead_token | the site calls the token dead | a dead token | raises `ExpiredTokenError` (`dependency_`: `verify_token` propagates) | nothing stored; the token is not shown in the message | test_a_dead_token_is_refused_without_showing_it | error |
| site_unreachable | the site cannot be reached | any token | raises `VerificationUnavailableError` (propagates) | nothing stored | test_an_unreachable_site_stores_nothing | error |
| account_not_determinable | the owner is `github.octocat.not-a-number` | any token | raises `AccountNotRecordedError` | `accounts.json` is not created | test_an_unusable_account_stores_nothing | error |
| provider_unsupported | the owner is `mastodon.someone.5` | any token | raises `NameNotDerivableError` (`dependency_`: `account_book().register` propagates) | `accounts.json` is not created | test_an_unusable_account_stores_nothing | error |
| adopts_a_tokenonly_entry | an entry `uat-a` that holds only this token | the same token (its owner is a GitHub account) | registration with outcome `ADOPTED` | the entry gains the account details and is renamed to the name derived from the account | test_the_outcomes_are_adopted_and_then_token_replaced | edge |
| replaces_the_token_of_a_known_account | the account is registered | a second live token of the same account | registration with name `github-octocat` and outcome `TOKEN_REPLACED` | the entry keeps the new token | test_the_outcomes_are_adopted_and_then_token_replaced | edge |
| token_held_by_another_entry | another entry holds this token | that token | raises `DuplicateTokenError` | nothing changes | test_a_token_held_by_another_entry_is_refused, test_two_accounts_are_created_and_a_refused_duplicate_changes_nothing | error |
| shared_with_sign_in | an account created by `enter_token`, then `sign_in` with a new token of the same account | a live token | `enter_token` returns outcome `CREATED`; `sign_in` returns the same name with outcome `TOKEN_REPLACED` | `accounts.json` holds exactly one entry, with the new token | test_token_entry_and_sign_in_meet_in_one_entry | edge |
| no_token_parameter | the signature | none | no parameter can carry a token (only `prompt` and `owner_of`) | none | test_no_parameter_can_carry_a_token | boundary |
| nothing_printed_or_logged | any | a live token | registers as usual | nothing is printed and no log record contains the token | test_nothing_is_printed_or_logged | edge |
