# `src/aoc_framework/users/errors.py`

The error classes own their messages: each message states the user (when known), the cause and the fix, and shows a token only in its masked form. Other behavior files refer to this one for the wording of an error.

## `MAX_SHOWN`, `SHOWN_FOLDER_LIMIT` `(constant)`

Source: `src/aoc_framework/users/errors.py:25-531`, `src/aoc_framework/users/errors.py:25-531`.

| case | expected | tests | note |
| ---- | -------- | ----- | ---- |
| MAX_SHOWN | `24` characters of a long value are shown | test_long_text_is_cut_at_24_characters_with_an_ellipsis | boundary |
| SHOWN_FOLDER_LIMIT | `200` characters of a folder value are shown | test_a_long_folder_is_cut_and_a_control_character_is_escaped | boundary |

## `REJECTION_REASONS (constant)`

The eight reasons a data folder is refused, in the order they are checked, each with its fix sentence. No text contains a tilde.

Source: `src/aoc_framework/users/errors.py:503-530`.

| case | expected | tests | note |
| ---- | -------- | ----- | ---- |
| eight_reasons | eight `(reason, fix)` pairs: not absolute, inside the package, cannot be examined, not a directory, not owned, not writable, not a data folder, different folder | test_each_rejection_states_source_folder_reason_and_fix | boundary |
| no_tilde | no text contains a tilde | test_no_rejection_text_contains_a_tilde | edge |

## `shorten(text)`

Cuts text to 24 characters followed by `...`.

Source: docstring of `shorten`, `src/aoc_framework/users/errors.py:28-39`.

| case | text | expected | tests | note |
| ---- | ---- | -------- | ----- | ---- |
| short | at most 24 characters | the text unchanged | test_short_text_is_kept_whole | boundary |
| long | more than 24 characters | the first 24 characters and `...` | test_long_text_is_cut_at_24_characters_with_an_ellipsis | boundary |

## `_refresh_hint(name)` and `_rebuild(error_type, details)` (folded into the classes)

The step that signs in again: `sign_in() or enter_token()` without a name, `refresh_token(name='<name>')` with one. `_rebuild` recreates an error from its keyword arguments when unpickling.

Source: `src/aoc_framework/users/errors.py:42-58`.

| case | given | expected | tests | note |
| ---- | ----- | -------- | ----- | ---- |
| named | a name | the message names `refresh_token(name=...)` | test_the_errors_for_a_named_user_still_name_the_refresh_step, test_missing_and_expired_token_errors_name_the_refresh_step | happy |
| unnamed | no name | the message names `sign_in()` and never `refresh_token` | test_the_errors_of_a_sign_in_without_a_name_never_mention_refresh_token | edge |
| unpickle | a pickled error | the same type and text | test_errors_survive_a_pickle_round_trip, test_errors_pickled_in_a_child_process_arrive_with_the_same_text | edge |

## `UserError`

The base class: `__init__(message, details)`, `details` (a copy) and `__reduce__`.

Source: docstrings of `UserError`, `src/aoc_framework/users/errors.py:61-88`.

| case | given | expected | tests | note |
| ---- | ----- | -------- | ----- | ---- |
| base | any subclass | derives from `UserError` and `Exception` | test_every_error_derives_from_user_error_and_is_an_exception, test_the_new_errors_derive_from_user_error | boundary |
| details_copy | `details` is read and changed | the error is unchanged | test_the_details_are_public_and_are_a_copy | edge |
| pickle | a round trip | arguments and text survive | test_the_errors_survive_pickling, test_both_errors_survive_pickling, test_the_new_errors_survive_a_pickle_round_trip_with_their_arguments | edge |
| arguments | keyword or positional arguments | both are accepted | test_every_error_accepts_keyword_and_positional_arguments | edge |
| public_names | any | the class names and exports are unchanged | test_the_class_names_the_base_and_the_exports_are_unchanged, test_the_contract_lists_every_error_class | boundary |
| no_token | any message, log or traceback | no full token appears | test_no_error_message_contains_the_full_token, test_logged_errors_and_tracebacks_contain_no_full_token | edge |
| required_content | every error | the message has the required content (user, cause, fix) | test_every_error_message_has_the_required_content | happy |

## Error classes (each message is the whole behavior of its class)

Source: `src/aoc_framework/users/errors.py:91-563`.

| case | given | expected message | tests | note |
| ---- | ----- | ---------------- | ----- | ---- |
| InvalidUserNameError(name, reason) | a rejected name | says the name, the reason and the allowed form (1 to 32 characters, lower-case start, pattern `^[a-z][a-z0-9_-]{0,31}$`) | test_every_error_message_has_the_required_content | happy |
| UserExistsError(name) | an existing name | points to `sign_in()` to change the token, not to `replace_token` | test_user_exists_error_points_to_sign_in_not_to_replace_token | happy |
| UnknownUserError(name, known) | a name and the known names | lists the known users | test_every_error_message_has_the_required_content | happy |
| UnknownUserError_no_users | no users registered | says "No users are registered." | test_unknown_user_error_with_no_registered_users_says_so | edge |
| UnknownUserError_no_name | no name given | says a user name is required | test_unknown_user_error_without_a_name_says_a_name_is_required | edge |
| DuplicateTokenError(name, other) | two names, one token | names both and says two names cannot share one account | test_every_error_message_has_the_required_content | happy |
| MissingTokenError(name) | a user without a token | names the refresh step | test_missing_and_expired_token_errors_name_the_refresh_step | happy |
| ExpiredTokenError(name, token) | an expired token | shows only the masked token and names the step (sign-in wording when unnamed) | test_expired_token_error_shows_only_the_masked_token, test_the_errors_of_a_sign_in_without_a_name_never_mention_refresh_token | happy |
| AccountNotRecordedError(name) | a user, or none | named: says to run `check_token` or fetch a puzzle; unnamed: says nothing was stored and to sign in again | test_the_errors_for_a_named_user_still_name_the_refresh_step | happy |
| AccountMismatchError(name, recorded, found) | two accounts | names both and says `allow_owner_change=True` switches accounts | test_every_error_message_has_the_required_content | happy |
| DamagedTokenFileError(path) | a damaged file | names the file, says it was left unchanged, never shows its contents | test_every_error_message_has_the_required_content | happy |
| LockTimeoutError(path, seconds) | a lock that was not free | says how long was waited and that nothing changed | test_every_error_message_has_the_required_content | happy |
| NotInteractiveError(operation) | no terminal | names the operation and that a here-document or a pipe replaces standard input | test_the_terminal_error_names_the_operation_and_the_replaced_input | happy |
| NoDisplayError(operation) | no display | names the operation and `DISPLAY` or `WAYLAND_DISPLAY` | test_the_display_error_names_the_operation | happy |
| LoginTimeoutError(name, seconds) | no sign-in in time | says how long, that nothing was stored, and the step; carries no provider advice | test_the_refresh_errors_carry_no_provider_advice_and_still_pickle | happy |
| BrowserStartError(detail) | the browser did not start | says the detail and names only the plain factory for choosing a browser | test_the_start_error_names_the_plain_factory_only | happy |
| BrowserClosedError(name) | the window was closed | says nothing was stored and the step | test_the_refresh_errors_carry_no_provider_advice_and_still_pickle | happy |
| VerificationUnavailableError(name) | the site was not reached | says nothing was stored or recorded | test_every_error_message_has_the_required_content | happy |
| AccountAlreadyRegisteredError(name, existing) | an account held elsewhere | names the holder and says nothing was stored | test_every_error_message_has_the_required_content | happy |
| NameNotDerivableError(provider) | an unsupported provider | shows the provider shortened and lists the supported providers | test_name_not_derivable_error_shortens_a_long_provider | happy |
| NeedsSignInError(name) | no verified account | names the user and the sign-in step | test_needs_sign_in_error_names_the_user_and_the_sign_in_step | happy |
| NameInUseError(name) | a derived name that an unverified entry uses | names the entry and the fix (`remove_user` or sign in) | test_name_in_use_error_names_the_entry_and_the_fix | happy |
| NoTokenEnteredError() | an empty prompt | says no token was entered and shows no value; takes no arguments | test_no_token_entered_error_takes_no_arguments_and_shows_no_value | happy |
| DataFolderNotFoundError() | no folder chosen | says to call `configure_aocd(data_dir=...)` or set `AOC_FRAMEWORK_DATA_DIR` | test_not_found_says_how_to_choose_a_folder | happy |

## `_fix_for(reason)` and `DataFolderRejectedError(source, folder, reason)`

A refused folder: the message names the source, the folder as given (cut at 200 characters, control characters escaped) and the reason, then the fix of the matching rejection reason.

Source: `src/aoc_framework/users/errors.py:534-563`.

| case | given | expected | tests | note |
| ---- | ----- | -------- | ----- | ---- |
| each_reason | each rejection reason | source, folder, reason and fix are stated | test_each_rejection_states_source_folder_reason_and_fix | happy |
| long_folder | a long folder value with a control character | cut and escaped | test_a_long_folder_is_cut_and_a_control_character_is_escaped | edge |
| examination_failure | a reason with a detail suffix | the detail and the fix of the base reason are kept | test_an_examination_failure_keeps_its_detail_and_its_fix | edge |
| unknown_reason | a reason matching none | the fix is "Choose another folder." | test_a_reason_that_matches_no_rejection_gets_the_general_fix | edge |
