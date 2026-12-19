# `src/aoc_framework/users/naming.py`

## `SUPPORTED_PROVIDERS` `(constant)`

The providers a local name can be derived for: the known providers without `unknown`.

Source: `src/aoc_framework/users/naming.py:20`.

| case | expected | tests | note |
| ---- | -------- | ----- | ---- |
| value | `PROVIDERS - {"unknown"}`: `github`, `google`, `twitter`, `reddit` | test_an_unsupported_provider_raises_name_not_derivable | boundary |

## `GENERIC_SLUG` `(constant)`

The name part used when the account name folds to nothing.

Source: `src/aoc_framework/users/naming.py:21`.

| case | expected | tests | note |
| ---- | -------- | ----- | ---- |
| value | `"account"` (the name then always takes the digit suffix) | test_an_empty_slug_becomes_account_and_always_takes_a_suffix | boundary |

## `FIRST_SUFFIX_DIGITS` `(constant)`

How many trailing digits of the account id the first suffix has.

Source: `src/aoc_framework/users/naming.py:22`.

| case | expected | tests | note |
| ---- | -------- | ----- | ---- |
| value | `4` | test_a_taken_name_gets_the_last_four_digits_of_the_account_id | boundary |

## `NON_NAME_RUN` `(constant)`

The runs of characters that become one hyphen when an account name is folded.

Source: `src/aoc_framework/users/naming.py:23`.

| case | expected | tests | note |
| ---- | -------- | ----- | ---- |
| value | a run of anything but `a-z` and `0-9` | test_derive_name_folds_the_account_name | boundary |

## `derive_name(details, taken)`

Returns the local name for a verified account: the provider, a hyphen and the folded account name, made unique with account-id digits when needed.

Source: docstring of `derive_name`; feature 004, FR-002 to FR-006; `src/aoc_framework/users/naming.py:40-82`. The private `_slug` is folded into the rows (account names fold to lower-case ASCII words joined by single hyphens; characters without an ASCII form are dropped; the recorded name `unknown` counts as empty).

| case | provider | account_name | account_id | taken | expected | tests | note |
| ---- | -------- | ------------ | ---------- | ----- | -------- | ----- | ---- |
| plain_name | `github` | `octocat` | any | none | `github-octocat` | test_derive_name_folds_the_account_name | happy |
| spaces_become_hyphens | `google` | `Jane Doe` | any | none | `google-jane-doe` | test_derive_name_folds_the_account_name | happy |
| punctuation_runs_collapse | `twitter` | `O'Brien_99` | any | none | `twitter-o-brien-99` | test_derive_name_folds_the_account_name | edge |
| accents_are_folded | `github` | `José Núñez` | any | none | `github-jose-nunez` | test_derive_name_folds_the_account_name | edge |
| ligature_is_folded | `github` | `ﬁne` | any | none | `github-fine` | test_derive_name_folds_the_account_name | edge |
| edge_hyphens_are_stripped | `github` | `--a--b--` | any | none | `github-a-b` | test_derive_name_folds_the_account_name | boundary |
| non_ascii_letter_is_dropped | `github` | `Bjørn` | any | none | `github-bjrn` | test_derive_name_folds_the_account_name | edge |
| long_name_is_cut | `github` | 40 times `a` | any | none | `github-` followed by 25 times `a` (32 characters) | test_derive_name_folds_the_account_name | boundary |
| cut_on_a_hyphen_drops_it | `reddit` | 24 times `a`, a space, `b` | any | none | `reddit-` followed by 24 times `a` (31 characters, no trailing hyphen) | test_derive_name_folds_the_account_name, test_a_cut_that_lands_on_a_hyphen_drops_it | boundary |
| empty_slug | `github` | `!!!`, empty, `unknown`, `李雷` or `---` | `123456` | none | `github-account-3456` (the generic name always takes the suffix) | test_an_empty_slug_becomes_account_and_always_takes_the_suffix | edge |
| taken_gets_four_digits | `github` | `octocat` | `987654` | `{"github-octocat"}` | `github-octocat-7654` | test_a_taken_name_gets_the_last_four_digits_of_the_account_id | happy |
| taken_is_any_collection | `github` | `octocat` | `987654` | a set, list, tuple or frozenset holding `github-octocat` | `github-octocat-7654` | test_taken_may_be_any_collection_of_names | boundary |
| suffix_grows_by_one_digit | `github` | `octocat` | `987654` | the base and `github-octocat-7654` | `github-octocat-87654` | test_the_suffix_grows_one_digit_at_a_time_until_the_name_is_free | edge |
| short_id_uses_all_digits | `github` | `octocat` | `12` | `["github-octocat"]` | `github-octocat-12` | test_a_short_account_id_uses_all_of_its_digits | boundary |
| suffix_shortens_the_base | `github` | 40 times `a` | `987654` | the 32-character base | `github-` + 20 times `a` + `-7654` (32 characters) | test_the_suffix_makes_the_base_shorter_so_the_whole_name_fits | boundary |
| unsupported_provider | `unknown`, `mastodon` or empty | `octocat` | any | none | raises `NameNotDerivableError` for the provider (message: see `errors.md`) | test_an_unsupported_provider_raises_name_not_derivable | error |
| every_candidate_taken | `github` | `octocat` | `12` | the base and `github-octocat-12` | raises `ValueError`: "no unique local name fits in 32 characters for this account" | test_exhausting_every_digit_raises_value_error | error |
| room_runs_out | `github` | `octocat` | a 40-digit id | each name returned so far | names stay unique and at most 32 characters, then `ValueError` "no unique local name fits in 32 characters for this account" | test_repeated_derivation_stays_unique_and_ends_in_value_error | boundary |
| result_is_always_valid | a supported provider | any text up to 60 characters | any number | up to 5 names | a valid local name of at most 32 characters, not ending in a hyphen, starting with `<provider>-`, not in `taken`, and the same on a second call | test_every_derived_name_is_valid_short_free_and_stable, test_every_derived_name_round_trips_through_the_real_stores | edge |
| same_name_two_accounts | a supported provider | the same text | two different ids | the first account's name | the second name differs from the first | test_two_accounts_with_the_same_name_never_get_the_same_local_name | edge |
