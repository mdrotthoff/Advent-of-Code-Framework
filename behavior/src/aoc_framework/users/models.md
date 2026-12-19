# `src/aoc_framework/users/models.py`

## `UNKNOWN` `(constant)`

The values that stand for an unknown provider or name (`unknown`), an undetermined account id (`0`), the characters an account name may not hold, and the pattern that splits an owner string.

Source: `src/aoc_framework/users/models.py:40`.

| case | expected | tests | note |
| ---- | -------- | ----- | ---- |
| value | `"unknown"` | test_parse_splits_the_owner_string | boundary |

## `UNDETERMINED_ID` `(constant)`

Source: `src/aoc_framework/users/models.py:41`.

| case | expected | tests | note |
| ---- | -------- | ----- | ---- |
| value | `"0"` | test_parse_splits_the_owner_string | boundary |

## `FORBIDDEN_NAME_CHARACTERS` `(constant)`

Source: `src/aoc_framework/users/models.py:42`.

| case | expected | tests | note |
| ---- | -------- | ----- | ---- |
| value | `/`, `\` and NUL (U+0000) | test_parse_splits_the_owner_string | boundary |

## `OWNER_PARTS` `(constant)`

Source: `src/aoc_framework/users/models.py:43`.

| case | expected | tests | note |
| ---- | -------- | ----- | ---- |
| value | splits an owner string at the first and the last dot | test_parse_splits_the_owner_string | boundary |

## `AccountDetails.parse(owner)`

Parses aocd's `"<provider>.<account name>.<account id>"` owner string: the provider is everything before the first dot, the id everything after the last dot; whatever cannot be stored safely becomes `unknown` or `0`.

Source: docstring of `AccountDetails.parse`, `src/aoc_framework/users/models.py:82-111`.

| case | owner | expected | tests | note |
| ---- | ----- | -------- | ----- | ---- |
| github | `github.octocat.123456` | provider `github`, name `octocat`, id `123456` | test_parse_splits_the_owner_string | happy |
| google | `google.sam.42` | `google`, `sam`, `42` | test_parse_splits_the_owner_string | happy |
| dotted_name | `reddit.some.dotted.name.9` | `reddit`, `some.dotted.name`, `9` | test_parse_splits_the_owner_string | edge |
| twitter | `twitter.t.7` | `twitter`, `t`, `7` | test_parse_splits_the_owner_string | happy |
| unsupported_provider | `myspace.tom.5` | provider `unknown`, name `tom`, id `5` | test_parse_splits_the_owner_string | edge |
| empty_name | `github..5` | `github`, name `unknown`, `5` | test_parse_splits_the_owner_string | boundary |
| slash_in_name | `github.a/b.5` | `github`, name `unknown`, `5` | test_parse_splits_the_owner_string | edge |
| backslash_in_name | `github.a\b.5` | `github`, name `unknown`, `5` | test_parse_splits_the_owner_string | edge |
| nul_in_name | `github.a` + U+0000 + `b.5` | `github`, name `unknown`, `5` | test_parse_splits_the_owner_string | edge |
| non_numeric_id | `github.name.abc` | `github`, `name`, id `0` | test_parse_splits_the_owner_string | edge |
| non_ascii_digit_id | `github.name.` + U+0663 (an Arabic-Indic digit) | `github`, `name`, id `0` | test_parse_splits_the_owner_string | edge |
| empty_id | `github.name.` | `github`, `name`, id `0` | test_parse_splits_the_owner_string | boundary |
| already_unknown | `unknown.unknown.0` | `unknown`, `unknown`, `0` | test_parse_splits_the_owner_string | boundary |
| malformed | an empty string, `garbage`, `github.123` or `.` | `unknown`, `unknown`, `0` | test_parse_treats_malformed_input_as_undeterminable | error |
| never_fails | any text | no error; the provider is supported or `unknown`, the id is digits, the name holds no forbidden character | test_parse_never_fails_and_always_yields_storable_values | edge |

## `AccountDetails.from_record(record)`

Builds details from a validated stored record.

Source: docstring of `AccountDetails.from_record`, `src/aoc_framework/users/models.py:66-80`.

| case | record | expected | tests | note |
| ---- | ------ | -------- | ----- | ---- |
| round_trip | `to_record()` of `google.sam.42` | equal to the original details | test_records_round_trip | happy |

## `AccountDetails.to_record()`

Returns the record form the account store keeps.

Source: docstring of `AccountDetails.to_record`, `src/aoc_framework/users/models.py:113-119`.

| case | details | expected | tests | note |
| ---- | ------- | -------- | ----- | ---- |
| record_form | `google` / `sam` / `42` | `{"provider": "google", "account_name": "sam", "account_id": "42"}` | test_records_round_trip | happy |

## `AccountDetails.is_determinable (property)`

Whether a real account id is known, so a data folder can be named.

Source: docstring of `AccountDetails.is_determinable`, `src/aoc_framework/users/models.py:122-125`.

| case | details parsed from | expected | tests | note |
| ---- | ------------------- | -------- | ----- | ---- |
| real_id | `github.octocat.123456` | `True` | test_is_determinable_needs_a_real_account_id | happy |
| unsupported_provider_with_id | `myspace.tom.5` | `True` | test_is_determinable_needs_a_real_account_id | edge |
| id_zero | `unknown.unknown.0` | `False` | test_is_determinable_needs_a_real_account_id | boundary |
| bad_id | `github.name.abc` | `False` | test_is_determinable_needs_a_real_account_id | edge |
| malformed | `garbage` | `False` | test_is_determinable_needs_a_real_account_id | edge |

## `AccountDetails.describe()`

Returns a short description such as `github/octocat`; never a token.

Source: docstring of `AccountDetails.describe`, `src/aoc_framework/users/models.py:62-64`; `describe_record` of the store module is a dependency.

| case | details | expected | tests | note |
| ---- | ------- | -------- | ----- | ---- |
| provider_and_name | `github.octocat.123456` | `github/octocat` | test_describe_names_the_provider_and_account | happy |

## `AccountDetails (frozen dataclass)`

The fields cannot be changed after the object is built.

Source: `@dataclass(frozen=True)`, `src/aoc_framework/users/models.py:46-125`.

| case | action | expected | tests | note |
| ---- | ------ | -------- | ----- | ---- |
| immutable | assign `account_name` | raises `dataclasses.FrozenInstanceError` | test_account_details_are_immutable | error |

## `verify_token(name, token, owner_of)`

Asks Advent of Code who a token belongs to and turns its failures into the package's errors.

Source: docstring of `verify_token`, `src/aoc_framework/users/models.py:128-150`. The error messages belong to `behavior/src/aoc_framework/users/errors.md`.

| case | name | owner_of | expected | effects | tests | note |
| ---- | ---- | -------- | -------- | ------- | ----- | ---- |
| live_token | `alex` | returns `github.octocat.123456` | `AccountDetails.parse(owner="github.octocat.123456")` | the lookup is called once with the token | test_a_live_token_yields_parsed_account_details | happy |
| dependency_owner_of_dead_token_converted | `alex` | raises aocd's `DeadTokenError` | raises `ExpiredTokenError` naming `alex`, showing the token as `...cdef`, never the token, and the remedy `refresh_token(name='alex')` | the `DeadTokenError` is the cause | test_a_dead_token_becomes_an_expired_token_error | error |
| dependency_owner_of_network_error_converted | `alex` | raises `OSError` or urllib3's `ProtocolError` | raises `VerificationUnavailableError` naming `alex`, never the token | the original error is the cause | test_network_failures_become_verification_unavailable | error |
| dependency_owner_of_other_propagates | `alex` | raises `KeyError` | the `KeyError` propagates unchanged | none | test_other_failures_are_not_disguised | error |
| no_name | `None` | raises `DeadTokenError` | raises `ExpiredTokenError` that names `sign_in() or enter_token()`, never `refresh_token` | none | test_a_dead_token_without_a_name_names_the_sign_in_steps | edge |

## `AocUser.__init__(name, token, accounts, owner_of)`

Creates the user; the token is held privately.

Source: docstring of `AocUser.__init__`, `src/aoc_framework/users/models.py:177-195`.

| case | name | expected | effects | tests | note |
| ---- | ---- | -------- | ------- | ----- | ---- |
| created | `alex` | `name` is `alex`; nothing is verified or stored | no request is made | test_repr_shows_only_the_name | happy |

## `AocUser.__repr__()`

Shows only the name, never the token.

Source: docstring of `AocUser.__repr__`, FR-007; `src/aoc_framework/users/models.py:275-277`.

| case | expected | tests | note |
| ---- | -------- | ----- | ---- |
| name_only | `AocUser(name='alex')`; neither `repr` nor `str` contains the token | test_repr_shows_only_the_name | happy |

## `AocUser.account (property)`

The recorded account details, or `None` before the first verification.

Source: docstring of `AocUser.account`, `src/aoc_framework/users/models.py:238-242`.

| case | given | expected | tests | note |
| ---- | ----- | -------- | ----- | ---- |
| not_yet_verified | no record for the name | `None` | test_puzzle_records_the_account_once_and_builds_the_cache_path | boundary |
| dependency_account_store_get_propagates | a damaged accounts file | raises `DamagedTokenFileError` from the account store, also for `data_dir`; the file is left as it was | test_a_damaged_accounts_file_stops_the_account_and_the_data_folder | error |
| recorded | the record exists | `AccountDetails` of the record | test_puzzle_records_the_account_once_and_builds_the_cache_path | happy |

## `AocUser.data_dir (property)`

The folder that holds this user's cached puzzle data: the data folder and the account id.

Source: docstring of `AocUser.data_dir`, `src/aoc_framework/users/models.py:244-254`.

| case | given | expected | tests | note |
| ---- | ----- | -------- | ----- | ---- |
| no_account | the account is not recorded | raises `AccountNotRecordedError` for `alex` | test_data_dir_needs_a_recorded_account | error |
| recorded | the account `123456` is recorded | `<data folder>/123456` | test_data_dir_needs_a_recorded_account | happy |
| two_users | two recorded users `111` and `222` | each user's own folder | test_two_users_get_separate_cached_inputs_for_the_same_puzzle | edge |

## `AocUser.expired_error()`

Builds the error for this user's expired token; the token is masked.

Source: docstring of `AocUser.expired_error`, `src/aoc_framework/users/models.py:198-200`.

| case | given | expected | tests | note |
| ---- | ----- | -------- | ----- | ---- |
| masked | a user `alex` with a token ending in `cdef` | an `ExpiredTokenError` whose text names `alex` and `...cdef` and not the token | test_expired_error_names_the_user_and_masks_the_token | happy |

## `AocUser.puzzle(year, day)`

Builds a puzzle for exactly this user, cached by account and year; the first call verifies the token and records the account, later calls use the record.

Source: docstring of `AocUser.puzzle`, `src/aoc_framework/users/models.py:202-235`; the private `_ensure_account` and `_prime_user_memo` are folded into the rows; `verify_token` is a dependency (above) and its errors propagate.

| case | given | expected | effects | tests | note |
| ---- | ----- | -------- | ------- | ----- | ---- |
| first_call | the token is live, no record | a `CachedPuzzle` (an aocd `Puzzle`) whose input path is `<data folder>/123456/2025/2025_01_input.txt` | the account is recorded (`github` / `octocat` / `123456`); the owner lookup is called once | test_puzzle_records_the_account_once_and_builds_the_cache_path | happy |
| later_calls | the account is recorded | a puzzle for another day with its own input path | the owner lookup is not called again | test_puzzle_records_the_account_once_and_builds_the_cache_path | happy |
| aocd_never_looks_up | the token is live | `puzzle.user.id` is `123456` | aocd's `get_owner` is never called; no `token2id.json` file is written (the memo is primed) | test_puzzle_does_not_let_aocd_look_the_owner_up_or_write_its_memo_file | edge |
| own_token | `AOC_SESSION` is set in the environment | `puzzle.user.token` is this user's token | the environment variable is ignored | test_the_puzzle_carries_this_users_token_and_ignores_the_environment | edge |
| local_name | the token is live | `puzzle.user_name` is the user's name; the signature is `(self, year, day)`, all positional-or-keyword | none | test_the_puzzle_knows_its_users_local_name_and_the_signature_is_unchanged | boundary |
| no_default_user | aocd's `default_user` raises if called | a puzzle is built | `default_user` is never called | test_aocds_default_user_is_never_called | edge |
| dependency_verify_token_propagates | the site calls the token dead, or the lookup raises `OSError` | raises `ExpiredTokenError` or `VerificationUnavailableError` from `verify_token` unchanged | nothing is recorded; `accounts.json` is not created | test_a_dead_token_raises_an_expired_token_error, test_an_unreachable_site_records_nothing | error |
| dependency_record_verified_propagates | another local user holds the account | raises `AccountAlreadyRegisteredError` from `record_verified`; no puzzle is built | nothing is recorded | test_an_account_held_by_another_user_stops_the_puzzle_and_records_nothing | error |
| dependency_cached_puzzle_propagates | an invalid year or day | raises `InvalidPuzzleDateError` from `CachedPuzzle`; the account was recorded first and stays | the account is recorded | test_a_puzzle_of_an_invalid_date_raises_after_the_account_is_recorded | error |
| account_undeterminable | the owner is `unknown.unknown.0` | raises `AccountNotRecordedError` | nothing is recorded; `accounts.json` is not created | test_an_undeterminable_account_is_not_recorded | error |
| separate_users | two registered users | each puzzle caches under its own account folder | the inputs are separate files | test_two_users_get_separate_cached_inputs_for_the_same_puzzle | edge |
| own_request_token | two users | each request carries only its own token | the cookies on the requests are the two tokens in order, and neither request holds the other's token | test_each_request_carries_only_its_own_token | edge |
| cached_input | an input was fetched | asking again for the same input returns it without a request | one request in total | test_a_cached_input_is_not_fetched_again | edge |
| folder_contents | two users each fetched an input | the data folder holds exactly `.tokens.lock`, `111`, `222` and `accounts.json`; each account folder holds a year folder with one input file | no `token2id.json` | test_aocd_never_writes_the_token_to_id_memo_and_users_stay_apart | edge |
| expired_without_request | the stored token is dead | raises `ExpiredTokenError` showing `...0000`, naming `refresh_token(name='alex')` and never the token | no request reaches the site | test_an_expired_token_is_reported_without_a_request_or_a_browser | error |
