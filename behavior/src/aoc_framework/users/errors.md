# `src/aoc_framework/users/errors.py`

The error classes own their messages: each message states the user (when known), the cause and the fix, and shows a token only in its masked form. Other behavior files refer to this one for the wording of an error.

## `MAX_SHOWN` `(constant)`

How many characters of a long value an error message shows.

Source: `src/aoc_framework/users/errors.py:27`.

| case | expected | tests | note |
| ---- | -------- | ----- | ---- |
| value | `24` characters of a long value are shown | test_long_text_is_cut_at_24_characters_with_an_ellipsis | boundary |

## `SHOWN_FOLDER_LIMIT` `(constant)`

How many characters of a refused folder an error message shows.

Source: `src/aoc_framework/users/errors.py:533`.

| case | expected | tests | note |
| ---- | -------- | ----- | ---- |
| value | `200` characters of a folder value are shown | test_a_long_folder_is_cut_and_a_control_character_is_escaped | boundary |

## `REJECTION_REASONS` `(constant)`

The eight reasons a data folder is refused, in the order they are checked, each with its fix sentence. No text contains a tilde.

Source: `src/aoc_framework/users/errors.py:505-532`.

| case | expected | tests | note |
| ---- | -------- | ----- | ---- |
| eight_reasons | eight `(reason, fix)` pairs: not absolute, inside the package, cannot be examined, not a directory, not owned, not writable, not a data folder, different folder | test_each_rejection_states_source_folder_reason_and_fix | boundary |
| no_tilde | no text contains a tilde | test_no_rejection_text_contains_a_tilde | edge |

## `shorten(text)`

Cuts text to 24 characters followed by `...`.

Source: docstring of `shorten`, `src/aoc_framework/users/errors.py:30-41`.

| case | text | expected | tests | note |
| ---- | ---- | -------- | ----- | ---- |
| short | at most 24 characters | the text unchanged | test_short_text_is_kept_whole | boundary |
| long | more than 24 characters | the first 24 characters and `...` | test_long_text_is_cut_at_24_characters_with_an_ellipsis | boundary |

## `UserError.__init__(message, details)`

The base class: `__init__(message, details)`, `details` (a copy) and `__reduce__`.

Source: docstrings of `UserError`, `src/aoc_framework/users/errors.py:63-90`.

| case | given | expected | tests | note |
| ---- | ----- | -------- | ----- | ---- |
| base | any subclass | derives from `UserError` and `Exception` | test_every_error_derives_from_user_error_and_is_an_exception, test_the_new_errors_derive_from_user_error | boundary |
| details_copy | `details` is read and changed | the error is unchanged | test_the_details_are_public_and_are_a_copy | edge |
| pickle | a round trip | arguments and text survive | test_the_errors_survive_pickling, test_both_errors_survive_pickling, test_the_new_errors_survive_a_pickle_round_trip_with_their_arguments | edge |
| arguments | keyword or positional arguments | both are accepted | test_every_error_accepts_keyword_and_positional_arguments | edge |

## `InvalidUserNameError.__init__(name, reason)`

A user name was rejected.

Source: `src/aoc_framework/users/errors.py:93-109`.

| case | given | expected message | tests | note |
| ---- | ----- | ---------------- | ----- | ---- |
| message | a rejected name and the reason | "Invalid user name `<name>`: `<reason>`. Allowed form: 1 to 32 characters, starting with a lower-case letter, then lower-case letters, digits, hyphen, or underscore (pattern `^[a-z][a-z0-9_-]{0,31}$`)." | test_every_error_message_has_the_required_content | happy |

## `UserExistsError.__init__(name)`

A user name is already registered.

Source: `src/aoc_framework/users/errors.py:112-126`.

| case | given | expected message | tests | note |
| ---- | ----- | ---------------- | ----- | ---- |
| message | an existing name | "User `<name>` already exists; sign in with that account again (sign_in()) to change its token." It points to `sign_in()`, never to `replace_token`. | test_user_exists_error_points_to_sign_in_not_to_replace_token | happy |

## `UnknownUserError.__init__(name, known)`

A user name is not registered (or none was given).

Source: `src/aoc_framework/users/errors.py:129-150`.

| case | given | expected message | tests | note |
| ---- | ----- | ---------------- | ----- | ---- |
| known_users | a name and the known names | "Unknown user `<name>`. Known users: `<names joined by ', '>`." | test_every_error_message_has_the_required_content | happy |
| no_users | no users registered | "Unknown user `<name>`. No users are registered." | test_unknown_user_error_with_no_registered_users_says_so | edge |
| no_name | no name given | "A user name is required; none was given. `<listing>`", where the listing is as above | test_unknown_user_error_without_a_name_says_a_name_is_required | edge |

## `DuplicateTokenError.__init__(name, other)`

A token already belongs to another user.

Source: `src/aoc_framework/users/errors.py:153-168`.

| case | given | expected message | tests | note |
| ---- | ----- | ---------------- | ----- | ---- |
| message | two names, one token | "The token for `<name>` is already registered under `<other>`; two names cannot share one account." | test_every_error_message_has_the_required_content | happy |

## `MissingTokenError.__init__(name)`

A user has no token.

Source: `src/aoc_framework/users/errors.py:171-185`.

| case | given | expected message | tests | note |
| ---- | ----- | ---------------- | ----- | ---- |
| message | a user without a token | "User `<name>` has no token. Run `<refresh step>` (`refresh_token(name='<name>')` with a name, `sign_in() or enter_token()` without) to sign in and store one." | test_missing_and_expired_token_errors_name_the_refresh_step | happy |

## `ExpiredTokenError.__init__(name, token)`

The site did not accept a token.

Source: `src/aoc_framework/users/errors.py:188-211`.

| case | given | expected message | tests | note |
| ---- | ----- | ---------------- | ----- | ---- |
| named | a user whose token expired | "The token `<masked token>` for user `<name>` has expired. Run `<refresh step>` (`refresh_token(name='<name>')` with a name, `sign_in() or enter_token()` without) to sign in again." Only the masked token is shown. | test_expired_token_error_shows_only_the_masked_token, test_missing_and_expired_token_errors_name_the_refresh_step | happy |
| unnamed | no name (a sign-in) | "Advent of Code did not accept the token `<masked token>` (it is expired or invalid); nothing was stored. Run `<refresh step>` (`refresh_token(name='<name>')` with a name, `sign_in() or enter_token()` without) again." | test_the_errors_of_a_sign_in_without_a_name_never_mention_refresh_token | edge |

## `AccountNotRecordedError.__init__(name)`

The account of a user is not known yet.

Source: `src/aoc_framework/users/errors.py:214-235`.

| case | given | expected message | tests | note |
| ---- | ----- | ---------------- | ----- | ---- |
| named | a user | "The account for user `<name>` has not been recorded yet; run check_token(name=`<name>`) or fetch a puzzle first." | test_the_errors_for_a_named_user_still_name_the_refresh_step | happy |
| unnamed | no name | "The account behind this sign-in could not be determined; nothing was stored. Run `<refresh step>` (`refresh_token(name='<name>')` with a name, `sign_in() or enter_token()` without) again later." | test_the_errors_for_a_named_user_still_name_the_refresh_step | edge |

## `AccountMismatchError.__init__(name, recorded, found)`

A token belongs to another account than the recorded one.

Source: `src/aoc_framework/users/errors.py:238-255`.

| case | given | expected message | tests | note |
| ---- | ----- | ---------------- | ----- | ---- |
| message | two accounts | "The new token belongs to `<found>` but user `<name>` is recorded as `<recorded>`; nothing was stored. Pass allow_owner_change=True to switch accounts." | test_every_error_message_has_the_required_content | happy |

## `DamagedTokenFileError.__init__(path)`

A token file cannot be read.

Source: `src/aoc_framework/users/errors.py:258-272`.

| case | given | expected message | tests | note |
| ---- | ----- | ---------------- | ----- | ---- |
| message | a damaged file | "`<path>` is empty, unreadable, or malformed and was left unchanged; inspect, repair, or remove it yourself." Its contents are never shown. | test_every_error_message_has_the_required_content | happy |

## `LockTimeoutError.__init__(path, seconds)`

A lock was not free in time.

Source: `src/aoc_framework/users/errors.py:275-290`.

| case | given | expected message | tests | note |
| ---- | ----- | ---------------- | ----- | ---- |
| message | a lock that was not free | "Could not lock `<path>` within `<seconds>` seconds; another process may be changing it. Nothing was changed; try again." (`<seconds>` written with `:g`) | test_every_error_message_has_the_required_content | happy |

## `NotInteractiveError.__init__(operation)`

An interactive step has no terminal.

Source: `src/aoc_framework/users/errors.py:293-309`.

| case | given | expected message | tests | note |
| ---- | ----- | ---------------- | ----- | ---- |
| message | no terminal | "`<operation>` needs an interactive terminal. A here-document or a pipe replaces standard input, so run it from a terminal session where you can type." | test_the_terminal_error_names_the_operation_and_the_replaced_input | happy |

## `NoDisplayError.__init__(operation)`

A step that opens a browser has no display.

Source: `src/aoc_framework/users/errors.py:312-327`.

| case | given | expected message | tests | note |
| ---- | ----- | ---------------- | ----- | ---- |
| message | no display | "`<operation>` needs a display (DISPLAY or WAYLAND_DISPLAY is not set); run it from a desktop session." | test_the_display_error_names_the_operation | happy |

## `LoginTimeoutError.__init__(name, seconds)`

No sign-in finished in time.

Source: `src/aoc_framework/users/errors.py:330-346`.

| case | given | expected message | tests | note |
| ---- | ----- | ---------------- | ----- | ---- |
| message | no sign-in in time | "No sign-in`<for name>` within `<seconds>` seconds; nothing was stored. Run `<refresh step>` (`refresh_token(name='<name>')` with a name, `sign_in() or enter_token()` without) again." `<for name>` is " for `<name>`" when a name is given and empty otherwise; no provider advice is given. | test_the_refresh_errors_carry_no_provider_advice_and_still_pickle | happy |

## `BrowserStartError.__init__(detail)`

The browser could not be started.

Source: `src/aoc_framework/users/errors.py:349-365`.

| case | given | expected message | tests | note |
| ---- | ----- | ---------------- | ----- | ---- |
| message | the browser did not start | "The browser could not be started: `<detail>`. Check that Firefox is installed and a display is available; nothing was stored. To choose the browser yourself, pass driver_factory=functools.partial(plain_firefox_factory, firefox=...)." Only the plain factory is named. | test_the_start_error_names_the_plain_factory_only | happy |

## `BrowserClosedError.__init__(name)`

The browser window was closed before the sign-in finished.

Source: `src/aoc_framework/users/errors.py:368-383`.

| case | given | expected message | tests | note |
| ---- | ----- | ---------------- | ----- | ---- |
| message | the window was closed | "The browser was closed before sign-in finished`<for name>`; nothing was stored. Run `<refresh step>` (`refresh_token(name='<name>')` with a name, `sign_in() or enter_token()` without) again." | test_the_refresh_errors_carry_no_provider_advice_and_still_pickle | happy |

## `VerificationUnavailableError.__init__(name)`

Advent of Code could not be reached to verify a token.

Source: `src/aoc_framework/users/errors.py:386-402`.

| case | given | expected message | tests | note |
| ---- | ----- | ---------------- | ----- | ---- |
| message | the site was not reached | "Advent of Code could not be reached while verifying the token`<for name>`; nothing was stored or recorded. Check the connection and try again." | test_every_error_message_has_the_required_content | happy |

## `AccountAlreadyRegisteredError.__init__(name, existing)`

An account is registered under another user.

Source: `src/aoc_framework/users/errors.py:405-420`.

| case | given | expected message | tests | note |
| ---- | ----- | ---------------- | ----- | ---- |
| message | an account held elsewhere | "That account is already registered as user `<existing>`; nothing was stored for `<name>`." | test_every_error_message_has_the_required_content | happy |

## `NameNotDerivableError.__init__(provider)`

No local name can be derived for a provider.

Source: `src/aoc_framework/users/errors.py:423-438`.

| case | given | expected message | tests | note |
| ---- | ----- | ---------------- | ----- | ---- |
| message | an unsupported provider | "The sign-in provider `<provider, shortened>` is not supported, so no local name can be derived; nothing was stored. Sign in with github, google, twitter or reddit." | test_name_not_derivable_error_shortens_a_long_provider | happy |

## `NeedsSignInError.__init__(name)`

A user has no verified account.

Source: `src/aoc_framework/users/errors.py:441-455`.

| case | given | expected message | tests | note |
| ---- | ----- | ---------------- | ----- | ---- |
| message | no verified account | "User `<name>` has no verified account yet; sign in with sign_in() (or fetch a puzzle once) first." | test_needs_sign_in_error_names_the_user_and_the_sign_in_step | happy |

## `NameInUseError.__init__(name)`

A derived name is used by an unverified entry.

Source: `src/aoc_framework/users/errors.py:458-473`.

| case | given | expected message | tests | note |
| ---- | ----- | ---------------- | ----- | ---- |
| message | a derived name that an unverified entry uses | "The local name `<name>` is already used by an entry that has no verified account; nothing was stored. Remove it with remove_user(name=`<name>`) or sign in to it, then try again." | test_name_in_use_error_names_the_entry_and_the_fix | happy |

## `NoTokenEnteredError.__init__()`

The prompt for a token was left empty.

Source: `src/aoc_framework/users/errors.py:476-485`.

| case | given | expected message | tests | note |
| ---- | ----- | ---------------- | ----- | ---- |
| message | an empty prompt | "No token was entered; nothing was stored." The error takes no arguments and shows no value. | test_no_token_entered_error_takes_no_arguments_and_shows_no_value | happy |

## `DataFolderNotFoundError.__init__()`

No data folder was chosen.

Source: `src/aoc_framework/users/errors.py:488-499`.

| case | given | expected message | tests | note |
| ---- | ----- | ---------------- | ----- | ---- |
| message | no folder chosen | "No data folder could be chosen. Call configure_aocd(data_dir=...) or set the environment variable AOC_FRAMEWORK_DATA_DIR to an absolute folder path." | test_not_found_says_how_to_choose_a_folder | happy |

## `DataFolderRejectedError.__init__(source, folder, reason)`

A refused folder: the message names the source, the folder as given (cut at 200 characters, control characters escaped) and the reason, then the fix of the matching rejection reason.

Source: `src/aoc_framework/users/errors.py:536-565` (`_fix_for` at 536-541 is folded in).

| case | given | expected | tests | note |
| ---- | ----- | -------- | ----- | ---- |
| each_reason | each rejection reason | source, folder, reason and fix are stated | test_each_rejection_states_source_folder_reason_and_fix | happy |
| long_folder | a long folder value with a control character | cut and escaped | test_a_long_folder_is_cut_and_a_control_character_is_escaped | edge |
| examination_failure | a reason with a detail suffix | the detail and the fix of the base reason are kept | test_an_examination_failure_keeps_its_detail_and_its_fix | edge |
| unknown_reason | a reason matching none | the fix is "Choose another folder." | test_a_reason_that_matches_no_rejection_gets_the_general_fix | edge |

## Shared helpers (private)

### `_refresh_hint(name)` and `_rebuild(error_type, details)`

The step that signs in again: `sign_in() or enter_token()` without a name, `refresh_token(name='<name>')` with one. `_rebuild` recreates an error from its keyword arguments when unpickling.

Source: `src/aoc_framework/users/errors.py:44-60`.

| case | given | expected | tests | note |
| ---- | ----- | -------- | ----- | ---- |
| named | a name | the message names `refresh_token(name=...)` | test_the_errors_for_a_named_user_still_name_the_refresh_step, test_missing_and_expired_token_errors_name_the_refresh_step | happy |
| unnamed | no name | the message names `sign_in()` and never `refresh_token` | test_the_errors_of_a_sign_in_without_a_name_never_mention_refresh_token | edge |
| unpickle | a pickled error | the same type and text | test_errors_survive_a_pickle_round_trip, test_errors_pickled_in_a_child_process_arrive_with_the_same_text | edge |
