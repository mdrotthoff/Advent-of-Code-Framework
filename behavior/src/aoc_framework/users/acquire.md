# `src/aoc_framework/users/acquire.py`

## `LOGIN_URL` `(constant)`

Source: `src/aoc_framework/users/acquire.py:47`.

| case | expected | tests | note |
| ---- | -------- | ----- | ---- |
| value | `https://adventofcode.com/auth/login` | test_the_login_page_is_opened_and_the_token_is_stored | boundary |

## `SESSION_COOKIE` `(constant)`

Source: `src/aoc_framework/users/acquire.py:48`.

| case | expected | tests | note |
| ---- | -------- | ----- | ---- |
| value | `session`; only this cookie is ever read | test_only_the_session_cookie_is_ever_read | boundary |

## `DEFAULT_LOGIN_TIMEOUT` `(constant)`

Source: `src/aoc_framework/users/acquire.py:49`.

| case | expected | tests | note |
| ---- | -------- | ----- | ---- |
| value | `300.0` seconds | test_the_default_timeout_is_three_hundred_seconds | boundary |

## `DEFAULT_POLL_INTERVAL` `(constant)`

Source: `src/aoc_framework/users/acquire.py:50`.

| case | expected | tests | note |
| ---- | -------- | ----- | ---- |
| value | `1.0` second | test_the_wait_ends_when_the_cookie_appears_and_honours_the_interval | boundary |

## `DriverSession` and `DriverFactory`

A protocol of the three browser operations the login uses (`get`, `get_cookie`, `quit`) and the type of a function that starts one. No behavior of its own: the methods are empty protocol stubs.

Source: `src/aoc_framework/users/acquire.py:55-73`. `get_cookie` raises `BrowserGoneError` when the window is closed (see `behavior/src/aoc_framework/users/browser.md`).

| case | expected | tests | note |
| ---- | -------- | ----- | ---- |
| protocol_only | No behavior to document: structural types only; the fake drivers of the tests satisfy them | test_the_login_page_is_opened_and_the_token_is_stored | boundary |

## `require_terminal(operation)`

Refuses to run without an interactive terminal.

Source: docstring of `require_terminal`, `src/aoc_framework/users/acquire.py:76-87`.

| case | given | operation | expected | tests | note |
| ---- | ----- | --------- | -------- | ----- | ---- |
| terminal | standard input is a terminal | any | returns | test_the_login_page_is_opened_and_the_token_is_stored | happy |
| not_a_terminal | standard input is not a terminal | `sign_in` | raises `NotInteractiveError` naming the operation | test_no_terminal_names_the_operation_and_nothing_starts | error |
| no_stdin | `sys.stdin` is `None` | any | raises `NotInteractiveError` | test_without_an_interactive_terminal_nothing_starts | error |

## `collect_session(name, driver_factory, sleep, login_timeout, poll_interval)`

Opens the sign-in window, waits for the session cookie, closes the window and returns the token. The private `_wait_for_session`, `_opening_line` and `_close` are folded in.

Source: docstring of `collect_session`, `src/aoc_framework/users/acquire.py:163-201`; `TOKEN_FILTER` is a dependency (see `behavior/src/aoc_framework/users/redaction.md`).

| case | given | expected | effects | tests | note |
| ---- | ----- | -------- | ------- | ----- | ---- |
| cookie_appears | the cookie appears after some polls | returns the token; waiting time is counted from the intervals, with `poll_interval` between checks | the login page is opened; the window is closed | test_the_wait_ends_when_the_cookie_appears_and_honours_the_interval, test_the_browser_is_closed_on_success | happy |
| token_registered | the cookie appears | the token is registered for redaction before it is returned | `TOKEN_FILTER.register` | test_the_token_never_appears_in_output_logs_or_errors | edge |
| owner_told | any | standard error says what to do and that the window is not automated and any provider works, without any token | text on standard error | test_the_owner_is_told_what_to_do_without_any_token, test_the_window_is_described_as_not_automated_and_any_provider_works | edge |
| closing_told | the cookie appeared | standard error says the window is closing | text on standard error | test_the_owner_is_told_when_the_window_is_closing_itself | edge |
| name_or_new | `name` is `None` or a name | the opening line says "a new sign-in" or `user '<name>'` | text on standard error | test_the_owner_is_told_what_to_do_without_any_token | edge |
| timeout | no cookie within `login_timeout` | raises `LoginTimeoutError` with the name and seconds | the window is closed | test_a_short_timeout_raises_and_stores_nothing | error |
| empty_cookie | the cookie value is empty or not text | it counts as not set and polling goes on | none | test_an_empty_or_non_text_cookie_value_counts_as_not_set | edge |
| dependency_driver_get_cookie_converted | the driver raises `BrowserGoneError` | raises `BrowserClosedError` at once | the window is closed | test_a_browser_closed_by_the_owner_ends_the_refresh_at_once, test_a_closed_window_or_a_timeout_stores_nothing | error |
| dependency_driver_propagates | another error during the wait | the error propagates | the window is closed | test_the_browser_is_closed_on_an_unexpected_error | error |
| dependency_driver_quit_swallowed | `quit` fails, after success or after a real error | the token is still returned, or the real error is raised; the failure never hides the outcome | the failure is logged at debug level only | test_a_failure_while_closing_after_success_is_not_an_error, test_a_failure_while_closing_never_hides_the_real_error | edge |
| no_provider_advice | any failure | the failures carry no provider advice | none | test_the_failures_carry_no_provider_advice | edge |

## `sign_in(login_timeout, poll_interval, driver_factory, sleep, owner_of)`

Signs in through a browser window and registers the account under a derived name.

Source: docstring of `sign_in`, `src/aoc_framework/users/acquire.py:204-251`; `AccountBook.register` is a dependency (see `behavior/src/aoc_framework/users/book.md`).

| case | given | expected | effects | tests | note |
| ---- | ----- | -------- | ------- | ----- | ---- |
| new_account | a verified token of an unknown account | `Registration` with outcome created under `<provider>-<account name>` | one entry | test_a_verified_sign_in_creates_the_account_under_its_derived_name | happy |
| known_account | the account is registered | the token is replaced under the existing name, one entry stays | one write | test_the_same_account_again_replaces_the_token_and_keeps_one_entry, test_the_outcomes_are_adopted_and_then_token_replaced | edge |
| renamed_account | the same account after a rename | accepted and updated | one write | test_the_same_account_after_a_rename_is_accepted_and_updated | edge |
| three_providers | accounts at three providers | each gets its own name and entry | three entries | test_accounts_at_three_providers_get_their_own_names_and_entries | edge |
| same_account_name | two accounts with the same account name | the second gets an id suffix | two entries | test_two_accounts_with_the_same_name_get_an_id_suffix | edge |
| undeterminable | the account cannot be determined | raises `AccountNotRecordedError` | nothing is stored | test_an_account_that_cannot_be_determined_is_refused | error |
| dependency_verify_token_propagates | the token is dead, or Advent of Code cannot be reached | raises `ExpiredTokenError` or `VerificationUnavailableError` from `verify_token` unchanged | nothing is stored; the window is closed | test_a_dead_token_is_refused_naming_sign_in_and_stores_nothing, test_the_browser_is_closed_when_the_token_is_dead, test_an_unreachable_site_stores_nothing | error |
| dependency_account_book_register_propagates | the provider cannot be used, or another entry holds the token | raises `NameNotDerivableError` or `DuplicateTokenError` from `register` unchanged | nothing is stored or recorded | test_an_unusable_account_stores_nothing, test_a_token_already_held_by_another_user_records_no_account | error |
| default_browser | no factory given | the plain Firefox window factory is used | none | test_the_default_browser_is_the_plain_window | boundary |
| no_leak | any | the token is never shown in output, logs or errors | none | test_nothing_shows_the_token | edge |

## `refresh_token(name, allow_owner_change, login_timeout, poll_interval, driver_factory, sleep, owner_of)`

Signs in through a browser window and stores the new token of a named user, with the account, in one write.

Source: docstring of `refresh_token`, `src/aoc_framework/users/acquire.py:254-315`; `AccountBook.refresh` is a dependency (see `behavior/src/aoc_framework/users/book.md`).

| case | given | expected | effects | tests | note |
| ---- | ----- | -------- | ------- | ----- | ---- |
| refreshes | a registered user and a verified token | returns the `AccountDetails`; the token is stored privately and used for that user only | one write | test_refresh_token_stores_the_token_and_the_account_in_one_write, test_a_refreshed_token_is_stored_privately_and_used_for_that_user_only | happy |
| only_that_entry | an existing account | only its entry changes | one write | test_refresh_of_an_existing_account_changes_only_its_entry | edge |
| first_refresh | a tokenless user | the account is recorded | one write | test_the_first_refresh_of_a_tokenless_user_records_the_account | edge |
| never_verified | a never-verified entry | the account is recorded without a rename | one write | test_refresh_of_a_never_verified_entry_records_the_account_without_a_rename | edge |
| first_verified_token | the first verified token | stored and the account recorded | one write | test_the_first_verified_token_is_stored_and_its_account_recorded | edge |
| dependency_validate_name_propagates | an invalid user name | `InvalidUserNameError` from `validate_name`, before any browser starts | none | test_an_unknown_or_invalid_user_never_starts_a_browser | error |
| dependency_token_for_propagates | an unknown user | `UnknownUserError` from `token_for`, before any browser starts | none | test_an_unknown_or_invalid_user_never_starts_a_browser | error |
| no_terminal_or_display | no terminal or no display | raises the matching error naming `refresh_token` before the name is checked | none | test_no_terminal_names_the_operation_and_nothing_starts, test_no_display_names_the_operation_and_nothing_starts | error |
| undeterminable | the account cannot be determined | raises `AccountNotRecordedError` | nothing is stored | test_an_account_that_cannot_be_determined_is_refused | error |
| dependency_account_book_refresh_propagates | the account differs, or another user holds the account | raises `AccountMismatchError` or `AccountAlreadyRegisteredError` from `refresh` unchanged | nothing is stored; the window is closed | test_a_different_account_is_refused_naming_both_and_stores_nothing, test_the_browser_is_closed_when_the_account_does_not_match, test_an_account_held_by_another_local_user_is_refused | error |
| owner_change_allowed | `allow_owner_change` true | the token is stored and the new account recorded | one write | test_allow_owner_change_stores_the_token_and_records_the_new_account | edge |
| dependency_verify_token_propagates | the token is dead, or Advent of Code cannot be reached | raises `ExpiredTokenError` or `VerificationUnavailableError` from `verify_token` unchanged | nothing is stored | test_a_dead_token_is_refused_and_stores_nothing, test_an_unreachable_site_stores_nothing | error |

## Shared helpers (private)

### `_require_display`

Refuses to run without `DISPLAY` or `WAYLAND_DISPLAY`.

Source: `_require_display`, `src/aoc_framework/users/acquire.py:90-100`.

| case | given | expected | tests | note |
| ---- | ----- | -------- | ----- | ---- |
| x_display | `DISPLAY` is set | continues | test_the_login_page_is_opened_and_the_token_is_stored | happy |
| wayland_display | only `WAYLAND_DISPLAY` is set | continues | test_a_wayland_display_is_enough | edge |
| none | neither is set (or both empty) | raises `NoDisplayError` naming the operation, before any browser starts | test_no_display_names_the_operation_and_nothing_starts, test_without_a_display_nothing_starts, test_no_display_is_refused_before_a_browser_starts | error |

### `_preconditions`

Checks the terminal first and then the display.

Source: `_preconditions`, `src/aoc_framework/users/acquire.py:153-160`.

| case | given | expected | tests | note |
| ---- | ----- | -------- | ----- | ---- |
| order | neither terminal nor display | the terminal error comes first | test_the_terminal_is_checked_before_the_display | edge |
| no_terminal | no terminal | nothing starts | test_no_terminal_is_refused_before_a_browser_starts | error |
