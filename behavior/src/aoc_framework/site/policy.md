# `src/aoc_framework/site/policy.py`

The request policy: every request is identified and spaced. `install` puts it on aocd's one process-wide HTTP client. aocd builds a request's headers before it calls its limiter, so the client's header mapping is replaced by one that refreshes the `User-Agent` whenever the headers are merged for a request, and the limiter refreshes it as well. The refresh reads the current settings, so a changed contact or a reload shows on the next request.

## `USER_AGENT` `(constant)`

Source: `src/aoc_framework/site/policy.py:36`.

| case | expected | tests | note |
| ---- | -------- | ----- | ---- |
| value | `"User-Agent"`, the header the policy keeps current | test_the_limiter_sets_the_identification_and_waits_on_the_gate | boundary |

## `CONNECT_TIMEOUT` `(constant)`

Seconds allowed to open the connection (10.0).

Source: `src/aoc_framework/site/policy.py:37`.

| case | expected | tests | note |
| ---- | -------- | ----- | ---- |
| value | positive and no more than `READ_TIMEOUT`; the pool of the client uses it | test_install_gives_the_pool_a_bounded_connect_and_read_timeout | boundary |

## `READ_TIMEOUT` `(constant)`

Seconds allowed to wait for the site's answer (30.0).

Source: `src/aoc_framework/site/policy.py:38`.

| case | expected | tests | note |
| ---- | -------- | ----- | ---- |
| value | no more than 120; the pool of the client uses it | test_install_gives_the_pool_a_bounded_connect_and_read_timeout | boundary |

## `IdentifiedHeaders.__init__(entries, refresh)`

Copies `entries` and keeps `refresh`, which brings the `User-Agent` up to date.

Source: `src/aoc_framework/site/policy.py:68-80`.

| case | given | expected | tests | note |
| ---- | ----- | -------- | ----- | ---- |
| keeps_entries | existing entries | the mapping holds a copy of them, nothing else is added | test_the_headers_keep_the_entries_they_already_had | happy |

## `IdentifiedHeaders.__or__(other)`

Merging with `|` first calls `refresh` on the mapping itself, then returns a plain merged dictionary.

Source: `src/aoc_framework/site/policy.py:83-88`.

| case | given | expected | effects | tests | note |
| ---- | ----- | -------- | ------- | ----- | ---- |
| merge_refreshes | a merge for one request | `refresh` runs first, then a plain `dict` of the entries and `other` is returned | the `User-Agent` of the mapping is made current | test_merging_the_headers_for_a_request_refreshes_the_identification_first | happy |
| merge_leaves_self | a merge with another mapping | the entries of `other` do not reach the mapping | none | test_merging_the_headers_for_a_request_refreshes_the_identification_first | edge |

## `install(client, gate=None, settings_source=None)`

Puts the policy on a client and returns the gate. Installing again with neither argument keeps the installation and its gate; a new `gate` or `settings_source` replaces it. Without a `gate`, one is built that reads its gap from the settings; without a `settings_source`, the settings files of the data folder are used.

Source: docstring of `install`, `src/aoc_framework/site/policy.py:91-144`.

| case | given | params | expected | effects | tests | note |
| ---- | ----- | ------ | -------- | ------- | ----- | ---- |
| returns_gate | a client | none | returns the gate and changes nothing a request has not asked for | headers and limiter replaced | test_install_returns_the_gate_and_changes_nothing_a_request_has_not_asked_for | happy |
| limiter | a request | none | the limiter sets the identification and waits on the gate | sleeps | test_the_limiter_sets_the_identification_and_waits_on_the_gate | happy |
| contact_change | a changed or empty contact | none | applies on the next request | none | test_a_contact_change_or_an_empty_contact_applies_on_the_next_request | edge |
| install_again | a second install, no arguments | none | the gate and the header mapping are kept | none | test_installing_again_without_arguments_keeps_the_gate_and_the_header_mapping | edge |
| replace | a new gate or source | gate or source | the installation is replaced | none | test_installing_with_a_new_gate_or_source_replaces_the_installation | edge |
| dependency_user_agent_propagates | an unusable contact or an unreadable project identity | none | the error from `user_agent` propagates and the request stops before the gate | none | test_an_unusable_contact_stops_the_request_before_the_gate, test_an_unreadable_project_file_stops_the_request | error |
| dependency_current_settings_propagates | a damaged settings file (the default source) | none | `SettingsFileDamagedError` propagates and the request stops | none | test_a_damaged_settings_file_stops_the_request | error |
| default_source | no source | none | the settings files decide the gap | none | test_the_default_source_is_the_settings_files_and_the_gap_comes_from_them | happy |
| follows_setters | no source, a setter used | none | the next request follows the setter | none | test_the_default_source_follows_the_setters_on_the_next_request | edge |
| every_request | every kind of request, two accounts | none | the same identification | none | test_every_kind_of_request_for_two_accounts_carries_the_same_identification | happy |
| first_not_delayed | the first request | none | not delayed | none | test_the_first_request_is_not_delayed | happy |
| alternating_burst | an alternating burst | none | spaced by at least the gap at the server | none | test_an_alternating_burst_is_spaced_by_at_least_the_gap_at_the_server | edge |
| concurrent | concurrent requests | none | slots spaced by at least the gap | none | test_concurrent_requests_get_slots_spaced_by_at_least_the_gap | edge |
| changed_gap_or_contact | a changed gap or contact | none | affects the next request | none | test_a_changed_gap_or_contact_affects_the_next_request | edge |
| settings_file_header | a header in the settings file | none | used from the very first request | none | test_the_header_in_the_settings_file_is_used_from_the_very_first_request | edge |
| bounded_timeout | any client | none | the pool gets a connect and a read timeout | none | test_install_gives_the_pool_a_bounded_connect_and_read_timeout | edge |
| late_answer_times_out | a site that answers after the read timeout | none | the request ends with a timeout instead of waiting on | none | test_a_site_that_answers_too_late_ends_the_request_with_a_timeout | error |
